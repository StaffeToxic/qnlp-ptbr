"""Integration tests for sentence -> diagram -> RemoveCups -> IQPAnsatz circuits (Q004)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
import yaml

from qnlp_ptbr.circuits import (
    DEFAULT_MAX_QUBITS,
    CircuitConfig,
    CircuitExclusion,
    CircuitRecord,
    compile_sentences,
    sentence_to_circuit,
)
from qnlp_ptbr.grammar import load_lexicon


REPO_ROOT = Path(__file__).resolve().parents[2]
LEXICON_PATH = REPO_ROOT / "data" / "lexicon.yaml"
GOLD_PATH = REPO_ROOT / "tests" / "fixtures" / "gold.yaml"


@pytest.fixture(scope="module")
def lexicon():
    return load_lexicon(LEXICON_PATH)


@pytest.fixture(scope="module")
def gold_valid_sentences() -> list[str]:
    data = yaml.safe_load(GOLD_PATH.read_text(encoding="utf-8"))
    return [item["sentence"] for item in data["valid"]]


def test_role_swap_uses_same_parameter_symbols_in_different_positions(lexicon):
    rec_ab = sentence_to_circuit("Ana ajuda Bia", lexicon)
    rec_ba = sentence_to_circuit("Bia ajuda Ana", lexicon)

    assert isinstance(rec_ab, CircuitRecord)
    assert isinstance(rec_ba, CircuitRecord)

    assert rec_ab.n_qubits == rec_ba.n_qubits == 3
    assert rec_ab.symbols == rec_ba.symbols
    assert len(rec_ab.symbols) == 8

    # Same symbols, different wire offsets
    assert rec_ab.symbol_positions != rec_ba.symbol_positions
    ana_offsets_ab = {off for box, off in rec_ab.symbol_positions if "Ana__n_" in box}
    bia_offsets_ab = {off for box, off in rec_ab.symbol_positions if "Bia__n_" in box}
    ana_offsets_ba = {off for box, off in rec_ba.symbol_positions if "Ana__n_" in box}
    bia_offsets_ba = {off for box, off in rec_ba.symbol_positions if "Bia__n_" in box}

    assert ana_offsets_ab == {0} and bia_offsets_ab == {1}
    assert bia_offsets_ba == {0} and ana_offsets_ba == {1}

    # Evaluating both circuits with identical asymmetric parameters yields distinct states
    sorted_syms = sorted(rec_ab.circuit.free_symbols, key=str)
    values = [0.13 * (i + 1) for i in range(len(sorted_syms))]
    state_ab = np.asarray(rec_ab.circuit.lambdify(*sorted_syms)(*values).eval(), dtype=complex)
    state_ba = np.asarray(rec_ba.circuit.lambdify(*sorted_syms)(*values).eval(), dtype=complex)
    assert not np.allclose(state_ab, state_ba, atol=1e-4)


def test_measured_qubits_by_construction_across_gold_corpus(lexicon, gold_valid_sentences):
    batch = compile_sentences(gold_valid_sentences, lexicon, CircuitConfig(max_qubits=None))

    assert len(batch.excluded) == 0
    assert len(batch.accepted) == len(gold_valid_sentences)

    # Measured qubit ranges per construction (replacing UNVERIFIED R5b estimates, A2)
    expected_ranges = {
        "sv": (2, 2),
        "svo": (3, 3),
        "adjetivo": (3, 4),
        "locativo": (4, 5),
        "negacao": (4, 7),
        "adjetivo+negacao": (8, 8),
        "locativo+negacao": (9, 9),
    }
    for construction, (exp_min, exp_max) in expected_ranges.items():
        stats = batch.qubits_by_construction[construction]
        assert (stats["min_qubits"], stats["max_qubits"]) == (exp_min, exp_max), (
            f"construction={construction}: got {stats}"
        )

    for rec in batch.accepted:
        assert rec.metrics.n_gates > 0
        assert rec.metrics.depth > 0
        assert rec.metrics.n_postselections == rec.n_qubits - 1


def test_qubit_budget_excludes_oversized_circuits_with_explicit_reason(
    lexicon, gold_valid_sentences
):
    cfg = CircuitConfig(max_qubits=DEFAULT_MAX_QUBITS)  # 5 qubits
    batch = compile_sentences(gold_valid_sentences, lexicon, cfg)

    assert all(rec.n_qubits <= DEFAULT_MAX_QUBITS for rec in batch.accepted)
    assert len(batch.excluded) > 0

    for ex in batch.excluded:
        assert isinstance(ex, CircuitExclusion)
        assert ex.code == "orcamento-qubits"
        assert ex.n_qubits is not None and ex.n_qubits > DEFAULT_MAX_QUBITS
        assert ex.max_qubits == DEFAULT_MAX_QUBITS
        assert str(ex.n_qubits) in ex.reason
        assert str(DEFAULT_MAX_QUBITS) in ex.reason

    report = batch.report_dict()
    assert report["accepted"] == len(batch.accepted)
    assert report["excluded"] == len(batch.excluded)
    assert "negacao" in report["qubits_by_construction"]


def test_hardware_budget_three_qubits_keeps_shallow_constructions(lexicon, gold_valid_sentences):
    batch = compile_sentences(gold_valid_sentences, lexicon, CircuitConfig(max_qubits=3))

    accepted_constructions = {rec.construction for rec in batch.accepted}
    assert {"sv", "svo"}.issubset(accepted_constructions)
    assert all(rec.n_qubits <= 3 for rec in batch.accepted)
    assert all(ex.code == "orcamento-qubits" and ex.n_qubits > 3 for ex in batch.excluded)


def test_ungrammatical_sentence_returns_grammar_exclusion(lexicon):
    out = sentence_to_circuit("astronauta ajuda Bia", lexicon, CircuitConfig(max_qubits=5))
    assert isinstance(out, CircuitExclusion)
    assert out.code == "gramatica:lexico"
    assert out.n_qubits is None
    assert "astronauta" in out.reason


def test_two_layer_ansatz_increases_parameters_without_changing_qubits(lexicon):
    rec_1 = sentence_to_circuit("Ana ajuda Bia", lexicon, CircuitConfig(n_layers=1))
    rec_2 = sentence_to_circuit("Ana ajuda Bia", lexicon, CircuitConfig(n_layers=2))

    assert isinstance(rec_1, CircuitRecord) and isinstance(rec_2, CircuitRecord)
    assert rec_1.n_qubits == rec_2.n_qubits == 3
    assert len(rec_2.symbols) > len(rec_1.symbols)


def test_invalid_circuit_config_raises():
    with pytest.raises(ValueError, match="max_qubits"):
        CircuitConfig(max_qubits=0)
    with pytest.raises(ValueError, match="n_layers"):
        CircuitConfig(n_layers=0)
