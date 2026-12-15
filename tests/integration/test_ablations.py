"""Integration tests for structural ablations, holdout splits, OOV reporting, and paired bootstrap (Q008)."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from lambeq import PytorchQuantumModel
import pytest
import torch
import yaml

from qnlp_ptbr.circuits import CircuitConfig, CircuitRecord, sentence_to_circuit
from qnlp_ptbr.dataset import (
    DatasetSplit,
    family_holdout_split,
    lexical_holdout_split,
    load_dataset,
)
from qnlp_ptbr.grammar import load_lexicon
from qnlp_ptbr.models.ablations import (
    compare_model_vs_ablation,
    compile_ablated_sentence,
    run_ablation_suite,
)
from qnlp_ptbr.models.quantum import QuantumEvaluation, QuantumTrainConfig


def test_scrambled_structure_preserves_symbols_but_changes_circuit(
    repo_root: Path,
) -> None:
    """Scrambled structure must keep identical words/parameters while changing circuit wiring."""
    lexicon = load_lexicon(repo_root / "data" / "lexicon.yaml")
    cfg = CircuitConfig(max_qubits=10)

    for sentence in ("Ana ajuda Bia", "médica calma trata paciente"):
        orig = sentence_to_circuit(sentence, lexicon, cfg)
        scram = compile_ablated_sentence(
            sentence,
            lexicon,
            ablation="scrambled_structure",
            config=cfg,
            seed=42,
            force_different=True,
        )
        assert isinstance(orig, CircuitRecord)
        assert isinstance(scram, CircuitRecord)

        # Identical words and parameter symbols
        assert scram.symbols == orig.symbols
        assert scram.n_qubits == orig.n_qubits
        # Wiring genuinely changed
        assert scram.symbol_positions != orig.symbol_positions
        assert scram.circuit != orig.circuit


def test_order_ignored_is_strictly_invariant_to_role_inversion(
    repo_root: Path,
) -> None:
    """Order-ignored commutative Spider circuit must yield identical probabilities for 'Ana ajuda Bia' and 'Bia ajuda Ana'."""
    lexicon = load_lexicon(repo_root / "data" / "lexicon.yaml")
    cfg = CircuitConfig(max_qubits=10)

    c1 = compile_ablated_sentence(
        "Ana ajuda Bia", lexicon, ablation="order_ignored", config=cfg
    )
    c2 = compile_ablated_sentence(
        "Bia ajuda Ana", lexicon, ablation="order_ignored", config=cfg
    )
    assert isinstance(c1, CircuitRecord)
    assert isinstance(c2, CircuitRecord)
    assert c1.symbols == c2.symbols

    torch.manual_seed(42)
    model = PytorchQuantumModel.from_diagrams([c1.circuit, c2.circuit])
    model.initialise_weights()
    with torch.no_grad():
        probs = model([c1.circuit, c2.circuit]).detach().cpu().numpy()

    assert abs(float(probs[0][1]) - float(probs[1][1])) < 1e-6


def test_ablations_config_yaml(repo_root: Path) -> None:
    """configs/ablations.yaml must declare all 3 splits and both ablations."""
    cfg_path = repo_root / "configs" / "ablations.yaml"
    raw = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
    split_names = [s["name"] for s in raw["splits"]]
    assert split_names == ["standard", "family_holdout", "lexical_holdout"]
    assert "ablation_scrambled_structure" in raw["models"]
    assert "ablation_order_ignored" in raw["models"]
    assert "quantum_exact" in raw["models"]


def test_ablation_suite_family_and_lexical_holdout_with_paired_bootstrap(
    repo_root: Path,
) -> None:
    """End-to-end US3 check on compact family_holdout and lexical_holdout splits with OOV and paired bootstrap."""
    lexicon = load_lexicon(repo_root / "data" / "lexicon.yaml")
    items = load_dataset(repo_root / "data" / "dataset.jsonl")

    # Compact fast subsets keeping minimal pairs intact (first 16 train, 8 val, 8 test)
    fam_full = family_holdout_split(items, seed=42)
    fam_small = DatasetSplit(
        name=fam_full.name,
        train=fam_full.train[:12],
        val=fam_full.val[:4],
        test=fam_full.test[:8],
        metadata=fam_full.metadata,
    )

    lex_full = lexical_holdout_split(items, seed=42)
    lex_small = DatasetSplit(
        name=lex_full.name,
        train=lex_full.train[:12],
        val=lex_full.val[:4],
        test=lex_full.test[:8],
        metadata=lex_full.metadata,
    )

    train_cfg = QuantumTrainConfig(
        epochs=3,
        lr=0.1,
        batch_size=6,
        max_qubits=10,
        seed=42,
    )

    # 1. Family holdout
    fam_out = run_ablation_suite(
        fam_small,
        lexicon,
        experiment="ablations_test",
        config=train_cfg,
        bootstrap_resamples=200,
    )
    assert set(fam_out.results) == {
        "quantum_exact",
        "ablation_scrambled_structure",
        "ablation_order_ignored",
    }
    for name, res in fam_out.results.items():
        assert res["split"] == "family_holdout"
        assert res["origem"] == "exato"
        assert set(res["metricas_por_familia"]).issubset(
            {"adjetivo+negacao", "locativo+negacao"}
        ), f"{name} evaluated outside held-out families"

    for ab_name in ("ablation_scrambled_structure", "ablation_order_ignored"):
        diff = fam_out.paired_diffs[ab_name]["balanced_accuracy_diff"]
        assert diff["lower"] <= diff["estimate"] <= diff["upper"]
        pair_diff = fam_out.paired_diffs[ab_name]["pair_accuracy_diff"]
        assert pair_diff["lower"] <= pair_diff["estimate"] <= pair_diff["upper"]

    # 2. Lexical holdout with OOV rate reported
    lex_out = run_ablation_suite(
        lex_small,
        lexicon,
        experiment="ablations_test",
        config=train_cfg,
        bootstrap_resamples=200,
    )
    for res in lex_out.results.values():
        assert res["split"] == "lexical_holdout"
        assert res["metadata"]["oov_item_rate"] == 1.0
        assert res["metadata"]["oov_token_rate"] > 0.0
        assert res["metadata"]["oov_strategy"] == "untrained_initial_weights"


def test_paired_comparison_rejects_mismatched_order() -> None:
    """Paired bootstrap comparison must reject evaluations whose par_ids are misaligned."""
    eval_a = QuantumEvaluation(
        y_true=[1, 0, 1, 0],
        y_pred=[1, 0, 1, 0],
        y_prob=[0.9, 0.1, 0.8, 0.2],
        par_ids=["P1", "P1", "P2", "P2"],
        families=["svo", "svo", "svo", "svo"],
        origem="exato",
        backend="test",
        shots=None,
        post_selection_rate=1.0,
        post_selection_by_family={"svo": 1.0},
        inconclusive_count=0,
        excluded_count=0,
    )
    eval_b = replace(eval_a, par_ids=["P2", "P2", "P1", "P1"])
    with pytest.raises(ValueError, match="identical y_true and par_ids"):
        compare_model_vs_ablation(
            eval_a, eval_b, ablation_name="ablation_scrambled_structure", n_resamples=50
        )
