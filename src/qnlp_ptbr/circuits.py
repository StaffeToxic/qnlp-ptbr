"""Sentence-to-circuit pipeline (pregroup diagram -> RemoveCups -> IQPAnsatz)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from lambeq import AtomicType, IQPAnsatz, RemoveCupsRewriter
from lambeq.backend.grammar import Diagram as GrammarDiagram
from lambeq.backend.quantum import Bra
from lambeq.backend.quantum import Diagram as QuantumDiagram

from qnlp_ptbr.grammar import (
    Lexicon,
    ParseRejection,
    ParseResult,
    parse_sentence,
    to_diagram,
)


DEFAULT_MAX_QUBITS = 5


@dataclass(frozen=True)
class CircuitConfig:
    """Configuration for diagram rewriting, IQPAnsatz, and qubit budget."""

    n_qubits_n: int = 1
    n_qubits_s: int = 1
    n_layers: int = 1
    n_single_qubit_params: int = 3
    max_qubits: int | None = None

    def __post_init__(self) -> None:
        for field_name, val in (
            ("n_qubits_n", self.n_qubits_n),
            ("n_qubits_s", self.n_qubits_s),
            ("n_layers", self.n_layers),
            ("n_single_qubit_params", self.n_single_qubit_params),
        ):
            if type(val) is not int or val < 1:
                raise ValueError(f"{field_name} must be a positive integer, got {val!r}")
        if self.max_qubits is not None and (
            type(self.max_qubits) is not int or self.max_qubits < 1
        ):
            raise ValueError(
                f"max_qubits must be a positive integer or None, got {self.max_qubits!r}"
            )


@dataclass(frozen=True)
class CircuitMetrics:
    """Measured resource and parameter summary for a compiled quantum circuit."""

    n_qubits: int
    n_gates: int
    depth: int
    n_postselections: int
    symbols: tuple[str, ...]
    symbol_positions: tuple[tuple[str, int], ...]


@dataclass(frozen=True)
class CircuitRecord:
    """Compiled quantum circuit with its grammatical provenance and measured metrics."""

    sentence: str
    parse: ParseResult
    diagram: GrammarDiagram
    rewritten_diagram: GrammarDiagram
    circuit: QuantumDiagram
    metrics: CircuitMetrics

    @property
    def construction(self) -> str:
        return self.parse.construction

    @property
    def n_qubits(self) -> int:
        return self.metrics.n_qubits

    @property
    def symbols(self) -> tuple[str, ...]:
        return self.metrics.symbols

    @property
    def symbol_positions(self) -> tuple[tuple[str, int], ...]:
        return self.metrics.symbol_positions


@dataclass(frozen=True)
class CircuitExclusion:
    """Explicit exclusion record when a sentence cannot be compiled within budget."""

    sentence: str
    code: str
    reason: str
    construction: str | None = None
    n_qubits: int | None = None
    max_qubits: int | None = None


@dataclass(frozen=True)
class CompilationBatch:
    """Result of compiling a batch of sentences, including measured qubits by construction."""

    accepted: tuple[CircuitRecord, ...]
    excluded: tuple[CircuitExclusion, ...]
    qubits_by_construction: dict[str, dict[str, int]]

    def report_dict(self) -> dict[str, Any]:
        return {
            "accepted": len(self.accepted),
            "excluded": len(self.excluded),
            "qubits_by_construction": {
                k: dict(v) for k, v in sorted(self.qubits_by_construction.items())
            },
            "exclusions": [
                {
                    "sentence": ex.sentence,
                    "construction": ex.construction,
                    "code": ex.code,
                    "n_qubits": ex.n_qubits,
                    "max_qubits": ex.max_qubits,
                    "reason": ex.reason,
                }
                for ex in self.excluded
            ],
        }


def build_ansatz(config: CircuitConfig | None = None) -> IQPAnsatz:
    """Instantiate the lambeq IQPAnsatz for the configured atomic type qubit counts."""
    cfg = config or CircuitConfig()
    return IQPAnsatz(
        {
            AtomicType.NOUN: cfg.n_qubits_n,
            AtomicType.SENTENCE: cfg.n_qubits_s,
        },
        n_layers=cfg.n_layers,
        n_single_qubit_params=cfg.n_single_qubit_params,
    )


def diagram_to_circuit(
    diagram: GrammarDiagram,
    config: CircuitConfig | None = None,
) -> tuple[GrammarDiagram, QuantumDiagram]:
    """Rewrite a pregroup diagram with RemoveCupsRewriter and map it via IQPAnsatz."""
    cfg = config or CircuitConfig()
    rewriter = RemoveCupsRewriter()
    rewritten = rewriter(diagram)
    ansatz = build_ansatz(cfg)
    circuit = ansatz(rewritten)
    return rewritten, circuit


def measure_circuit(circuit: QuantumDiagram) -> CircuitMetrics:
    """Measure qubits, gates, depth, post-selections, and parameterized gate positions."""
    tk_circuit = circuit.to_tk()
    n_postselections = sum(
        len(box.dom) for box in circuit.boxes if isinstance(box, Bra)
    )
    symbols = tuple(sorted(str(sym) for sym in circuit.free_symbols))
    symbol_positions = tuple(
        (str(box), int(offset))
        for box, offset in zip(circuit.boxes, circuit.offsets, strict=True)
        if box.free_symbols
    )
    return CircuitMetrics(
        n_qubits=int(tk_circuit.n_qubits),
        n_gates=int(tk_circuit.n_gates),
        depth=int(tk_circuit.depth()),
        n_postselections=int(n_postselections),
        symbols=symbols,
        symbol_positions=symbol_positions,
    )


def parse_to_circuit(
    parse: ParseResult,
    lexicon: Lexicon,
    config: CircuitConfig | None = None,
) -> CircuitRecord | CircuitExclusion:
    """Convert an accepted ParseResult into a CircuitRecord or a budget CircuitExclusion."""
    cfg = config or CircuitConfig()
    diagram = to_diagram(parse, lexicon)
    rewritten, circuit = diagram_to_circuit(diagram, cfg)
    metrics = measure_circuit(circuit)

    if cfg.max_qubits is not None and metrics.n_qubits > cfg.max_qubits:
        return CircuitExclusion(
            sentence=parse.sentence,
            construction=parse.construction,
            code="orcamento-qubits",
            n_qubits=metrics.n_qubits,
            max_qubits=cfg.max_qubits,
            reason=(
                f"Circuito da construção '{parse.construction}' usa {metrics.n_qubits} qubits, "
                f"acima do orçamento máximo configurado ({cfg.max_qubits} qubits)."
            ),
        )

    return CircuitRecord(
        sentence=parse.sentence,
        parse=parse,
        diagram=diagram,
        rewritten_diagram=rewritten,
        circuit=circuit,
        metrics=metrics,
    )


def sentence_to_circuit(
    sentence: str,
    lexicon: Lexicon,
    config: CircuitConfig | None = None,
) -> CircuitRecord | CircuitExclusion:
    """Parse a Brazilian Portuguese sentence and compile it into a parameterized IQP circuit."""
    cfg = config or CircuitConfig()
    parsed = parse_sentence(sentence, lexicon)
    if isinstance(parsed, ParseRejection):
        return CircuitExclusion(
            sentence=sentence,
            construction=None,
            code=f"gramatica:{parsed.code}",
            n_qubits=None,
            max_qubits=cfg.max_qubits,
            reason=parsed.reason,
        )
    return parse_to_circuit(parsed, lexicon, cfg)


def compile_sentences(
    sentences: Sequence[str],
    lexicon: Lexicon,
    config: CircuitConfig | None = None,
) -> CompilationBatch:
    """Compile a batch of sentences and record measured qubit counts per construction."""
    cfg = config or CircuitConfig()
    accepted: list[CircuitRecord] = []
    excluded: list[CircuitExclusion] = []
    by_construction: dict[str, list[int]] = {}

    for sentence in sentences:
        outcome = sentence_to_circuit(sentence, lexicon, cfg)
        if isinstance(outcome, CircuitRecord):
            accepted.append(outcome)
            by_construction.setdefault(outcome.construction, []).append(outcome.n_qubits)
        else:
            excluded.append(outcome)
            if outcome.construction is not None and outcome.n_qubits is not None:
                by_construction.setdefault(outcome.construction, []).append(
                    outcome.n_qubits
                )

    qubits_summary: dict[str, dict[str, int]] = {}
    for construction, counts in sorted(by_construction.items()):
        qubits_summary[construction] = {
            "min_qubits": min(counts),
            "max_qubits": max(counts),
            "count": len(counts),
        }

    return CompilationBatch(
        accepted=tuple(accepted),
        excluded=tuple(excluded),
        qubits_by_construction=qubits_summary,
    )
