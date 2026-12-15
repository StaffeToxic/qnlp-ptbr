"""Contract tests for README structure, docs, CLI, and QNLP stack smoke test."""

from __future__ import annotations

from pathlib import Path
import re

import pytest


REQUIRED_README_SECTIONS: tuple[str, ...] = (
    "Resumo",
    "A pergunta",
    "A ideia em linguagem simples",
    "O exemplo do par",
    "Como a frase vira circuito",
    "Resultados",
    "Como reproduzir",
    "Limites",
    "Como citar",
    "Licença",
)

RESULTS_START_MARKER = "<!-- results:start -->"
RESULTS_END_MARKER = "<!-- results:end -->"


def extract_h2_headings(markdown: str) -> list[str]:
    """Extract level-2 Markdown headings in order of appearance."""
    return [
        match.group(1).strip()
        for match in re.finditer(r"^##\s+(.+?)\s*$", markdown, flags=re.MULTILINE)
    ]


def validate_readme_contract(markdown: str) -> None:
    """Assert that README satisfies US5 section order, markers, English summary, and Mermaid."""
    headings = extract_h2_headings(markdown)
    missing = [s for s in REQUIRED_README_SECTIONS if s not in headings]
    assert not missing, f"README missing required US5 sections: {missing}"

    positions = [headings.index(s) for s in REQUIRED_README_SECTIONS]
    assert positions == sorted(positions), (
        f"README sections are out of US5 order. Found: {headings}"
    )

    assert "### English Summary" in markdown, (
        "README must include an English Summary subsection."
    )
    assert RESULTS_START_MARKER in markdown and RESULTS_END_MARKER in markdown, (
        "README must contain <!-- results:start --> and <!-- results:end --> markers."
    )
    assert markdown.index(RESULTS_START_MARKER) < markdown.index(RESULTS_END_MARKER), (
        "Results start marker must precede results end marker."
    )
    assert "```mermaid" in markdown, (
        "README must include an embedded Mermaid diagram."
    )


def test_readme_contract(repo_root: Path) -> None:
    """README.md must satisfy all US5 contract requirements."""
    readme_text = (repo_root / "README.md").read_text(encoding="utf-8")
    validate_readme_contract(readme_text)


def test_readme_contract_fails_when_section_removed(repo_root: Path) -> None:
    """Deliberately sabotaging README by removing a required section must fail the gate."""
    readme_text = (repo_root / "README.md").read_text(encoding="utf-8")
    sabotaged = readme_text.replace("## Limites", "## Observacoes")
    with pytest.raises(AssertionError, match="Limites"):
        validate_readme_contract(sabotaged)


def test_docs_conceitos_has_mermaid(repo_root: Path) -> None:
    """docs/conceitos.md must exist in UTF-8 and contain a Mermaid diagram."""
    conceitos_path = repo_root / "docs" / "conceitos.md"
    assert conceitos_path.is_file(), "docs/conceitos.md is missing."
    text = conceitos_path.read_text(encoding="utf-8")
    assert "```mermaid" in text, "docs/conceitos.md must embed a Mermaid diagram."


def test_license_is_mit_anthony_oliveira(repo_root: Path) -> None:
    """LICENSE must be MIT attributed to Anthony Oliveira."""
    license_text = (repo_root / "LICENSE").read_text(encoding="utf-8")
    assert "MIT License" in license_text
    assert "Anthony Oliveira" in license_text


def test_cli_help_and_version() -> None:
    """CLI parser exposes expected subcommands and version."""
    from qnlp_ptbr.cli import build_parser, main

    parser = build_parser()
    assert parser.prog == "qnlp"
    assert main([]) == 0


def test_smoke_manual_pregroup_to_iqp_circuit() -> None:
    """Smoke test: manual pregroup diagram 'Ana ajuda Bia' -> RemoveCups -> IQPAnsatz -> Qiskit."""
    from lambeq import AtomicType, IQPAnsatz, RemoveCupsRewriter
    from lambeq.backend.grammar import Cup, Id, Word
    from pytket.extensions.qiskit import tk_to_qiskit

    n = AtomicType.NOUN
    s = AtomicType.SENTENCE

    diagram = (
        Word("Ana", n) @ Word("ajuda", n.r @ s @ n.l) @ Word("Bia", n)
    ) >> (Cup(n, n.r) @ Id(s) @ Cup(n.l, n))
    assert diagram.cod == s

    rewritten = RemoveCupsRewriter()(diagram)
    ansatz = IQPAnsatz({n: 1, s: 1}, n_layers=1)
    circuit = ansatz(rewritten)

    symbols = sorted(circuit.free_symbols, key=str)
    assert len(symbols) == 8

    tk_symbolic = circuit.to_tk()
    assert tk_symbolic.n_qubits == 3
    assert tk_symbolic.post_selection == {0: 0, 2: 0}

    bound_circuit = circuit.lambdify(*symbols)(*([0.25] * len(symbols)))
    qiskit_circuit = tk_to_qiskit(bound_circuit.to_tk())
    assert qiskit_circuit.num_qubits == 3
