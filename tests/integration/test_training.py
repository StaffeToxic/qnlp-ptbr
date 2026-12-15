"""Integration tests for quantum training, classical baselines, reproducibility, and CLI (Q006)."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest
import yaml

from qnlp_ptbr.cli import main as cli_main
from qnlp_ptbr.dataset import load_dataset, standard_split
from qnlp_ptbr.evaluate import balanced_accuracy
from qnlp_ptbr.grammar import load_lexicon
from qnlp_ptbr.models import (
    BASELINE_NAMES,
    QuantumTrainConfig,
    build_result_payload,
    evaluate_quantum_exact,
    evaluate_quantum_shots,
    run_baseline,
    train_quantum_model,
)
from qnlp_ptbr.results import read_result, result_path, write_result

REPO_ROOT = Path(__file__).resolve().parents[2]
BASE_CONFIG_PATH = REPO_ROOT / "configs" / "base.yaml"


@pytest.fixture(scope="module")
def lexicon():
    return load_lexicon(REPO_ROOT / "data" / "lexicon.yaml")


@pytest.fixture(scope="module")
def short_split():
    """Controlled balanced subset (svo + adjetivo, 80 items) split by par_id via standard_split."""
    all_items = load_dataset(REPO_ROOT / "data" / "dataset.jsonl")
    subset = [item for item in all_items if item.familia in {"svo", "adjetivo"}]
    return standard_split(subset, train_ratio=0.6, val_ratio=0.2, seed=42)


def test_base_config_has_explicit_max_qubits_10_and_all_models() -> None:
    cfg = yaml.safe_load(BASE_CONFIG_PATH.read_text(encoding="utf-8"))
    assert cfg["circuit"]["max_qubits"] == 10
    assert cfg["split"]["kind"] == "standard"
    expected_models = {
        "quantum_exact",
        "quantum_shots",
        "bow_unigram",
        "ngram_12",
        "discocat_tensor",
        "bigru",
    }
    assert expected_models.issubset(set(cfg["models"]))


def test_quantum_exact_and_shots_short_training_beats_chance(
    lexicon, short_split, tmp_path: Path
) -> None:
    cfg = QuantumTrainConfig(
        n_layers=1,
        max_qubits=10,
        epochs=25,
        lr=0.15,
        batch_size=16,
        seed=42,
    )
    trained = train_quantum_model(
        short_split.train,
        short_split.val,
        lexicon,
        cfg,
        extra_items_for_symbols=short_split.test,
    )
    assert trained.excluded_train == 0
    assert trained.n_params > 0

    # Exact simulator evaluation
    ev_exact = evaluate_quantum_exact(trained, short_split.test, lexicon)
    bacc_exact = balanced_accuracy(ev_exact.y_true, ev_exact.y_pred)
    assert bacc_exact > 0.5, f"Expected quantum_exact to beat chance, got bacc={bacc_exact:.3f}"
    assert 0.0 < ev_exact.post_selection_rate <= 1.0
    assert set(ev_exact.post_selection_by_family.keys()) == {"svo", "adjetivo"}

    payload_exact = build_result_payload(
        ev_exact,
        experiment="short-test",
        modelo="quantum_exact",
        split_name=short_split.name,
        seed=42,
        bootstrap_resamples=300,
    )
    out_exact = result_path(tmp_path, "short-test", "quantum_exact", short_split.name, 42)
    write_result(payload_exact, out_exact)
    reloaded_exact = read_result(out_exact)
    assert reloaded_exact["origem"] == "exato"
    assert reloaded_exact["shots"] is None
    assert set(reloaded_exact["metadata"]["taxa_pos_selecao_por_familia"].keys()) == {
        "svo",
        "adjetivo",
    }

    # Shot-based AerSimulator evaluation
    ev_shots = evaluate_quantum_shots(trained, short_split.test, lexicon, shots=512, seed=42)
    assert ev_shots.origem == "shots"
    assert ev_shots.shots == 512
    assert 0.0 <= ev_shots.post_selection_rate <= 1.0
    assert set(ev_shots.post_selection_by_family.keys()) == {"svo", "adjetivo"}

    payload_shots = build_result_payload(
        ev_shots,
        experiment="short-test",
        modelo="quantum_shots",
        split_name=short_split.name,
        seed=42,
        bootstrap_resamples=300,
    )
    out_shots = result_path(tmp_path, "short-test", "quantum_shots", short_split.name, 42)
    write_result(payload_shots, out_shots)
    reloaded_shots = read_result(out_shots)
    assert reloaded_shots["origem"] == "shots"
    assert reloaded_shots["shots"] == 512
    assert set(reloaded_shots["metadata"]["taxa_pos_selecao_por_familia"].keys()) == {
        "svo",
        "adjetivo",
    }


def test_quantum_training_is_reproducible_with_same_seed(lexicon, short_split) -> None:
    svo_train = [item for item in short_split.train if item.familia == "svo"]
    svo_val = [item for item in short_split.val if item.familia == "svo"]
    svo_test = [item for item in short_split.test if item.familia == "svo"]

    cfg = QuantumTrainConfig(max_qubits=10, epochs=10, lr=0.1, batch_size=8, seed=7)
    t1 = train_quantum_model(svo_train, svo_val, lexicon, cfg, extra_items_for_symbols=svo_test)
    t2 = train_quantum_model(svo_train, svo_val, lexicon, cfg, extra_items_for_symbols=svo_test)

    e1 = evaluate_quantum_exact(t1, svo_test, lexicon)
    e2 = evaluate_quantum_exact(t2, svo_test, lexicon)

    assert e1.y_pred == e2.y_pred
    assert e1.y_prob == pytest.approx(e2.y_prob, abs=1e-12)
    assert e1.post_selection_rate == pytest.approx(e2.post_selection_rate, abs=1e-12)


def test_all_classical_baselines_run_on_same_split(
    lexicon, short_split, tmp_path: Path
) -> None:
    scores: dict[str, float] = {}
    for name in BASELINE_NAMES:
        ev = run_baseline(
            name,
            short_split.train,
            short_split.val,
            short_split.test,
            lexicon=lexicon,
            seed=42,
            epochs=35,
            lr=0.05,
        )
        bacc = balanced_accuracy(ev.y_true, ev.y_pred)
        scores[name] = bacc

        payload = build_result_payload(
            ev,
            experiment="short-test",
            modelo=name,
            split_name=short_split.name,
            seed=42,
            bootstrap_resamples=200,
            extra_metadata={"n_params": ev.n_params},
        )
        out = result_path(tmp_path, "short-test", name, short_split.name, 42)
        write_result(payload, out)
        reloaded = read_result(out)
        assert reloaded["origem"] == "exato"
        assert reloaded["n"] == len(short_split.test)

        if name == "bigru":
            assert ev.n_params <= 600, f"Small BiGRU should stay compact (D6), got {ev.n_params}"

    # Order-sensitive baselines must beat chance on minimal contrastive pairs
    assert scores["discocat_tensor"] > 0.5, f"discocat_tensor failed to beat chance: {scores}"
    assert scores["bigru"] > 0.5, f"bigru failed to beat chance: {scores}"


def test_sabotaged_qubit_budget_and_inverted_labels_fail_gates(lexicon, short_split) -> None:
    svo_train = [item for item in short_split.train if item.familia == "svo"]
    svo_val = [item for item in short_split.val if item.familia == "svo"]

    # Sabotage 1: max_qubits=2 excludes all 3-qubit SVO circuits
    with pytest.raises(ValueError, match="max_qubits=2"):
        train_quantum_model(
            svo_train,
            svo_val,
            lexicon,
            QuantumTrainConfig(max_qubits=2, epochs=5, seed=42),
        )

    # Sabotage 2: inverting training labels on the same split where clean training beats chance
    # causes accuracy on true test labels to fall below chance (< 0.5)
    inverted_train = [replace(item, rotulo=1 - item.rotulo) for item in short_split.train]
    inverted_val = [replace(item, rotulo=1 - item.rotulo) for item in short_split.val]
    cfg = QuantumTrainConfig(max_qubits=10, epochs=25, lr=0.15, batch_size=16, seed=42)
    trained_sabotaged = train_quantum_model(
        inverted_train, inverted_val, lexicon, cfg, extra_items_for_symbols=short_split.test
    )
    ev_sabotaged = evaluate_quantum_exact(trained_sabotaged, short_split.test, lexicon)
    assert balanced_accuracy(ev_sabotaged.y_true, ev_sabotaged.y_pred) < 0.5


def test_cli_train_and_evaluate_write_validated_results(tmp_path: Path) -> None:
    cfg_path = tmp_path / "mini.yaml"
    cfg_data = {
        "schema_version": 1,
        "experiment": "cli-mini",
        "dataset": str(REPO_ROOT / "data" / "dataset.jsonl"),
        "lexicon": str(REPO_ROOT / "data" / "lexicon.yaml"),
        "results_dir": str(tmp_path / "results"),
        "split": {"kind": "standard", "seed": 42, "train_ratio": 0.6, "val_ratio": 0.2},
        "circuit": {"n_qubits_n": 1, "n_qubits_s": 1, "n_layers": 1, "max_qubits": 10},
        "training": {"epochs": 5, "lr": 0.1, "baseline_lr": 0.05, "batch_size": 32, "shots": 128},
        "bootstrap": {"n_resamples": 100, "confidence": 0.95},
        "seeds": [42],
        "models": ["bow_unigram", "ngram_12"],
    }
    cfg_path.write_text(yaml.safe_dump(cfg_data, sort_keys=False), encoding="utf-8")

    rc = cli_main(["train", "--config", str(cfg_path)])
    assert rc == 0

    for model_name in ("bow_unigram", "ngram_12"):
        p = result_path(tmp_path / "results", "cli-mini", model_name, "standard", 42)
        assert p.is_file()
        loaded = read_result(p)
        assert loaded["modelo"] == model_name
        assert loaded["n"] == 48
