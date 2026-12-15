"""Unit tests for microworld dataset generation, anti-shortcut gates, and splits (Q003)."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from qnlp_ptbr.dataset import (
    DatasetItem,
    family_holdout_split,
    generate_dataset,
    lexical_holdout_split,
    load_dataset,
    run_dataset_checks,
    split_report,
    standard_split,
)
from qnlp_ptbr.grammar import ParseResult, load_lexicon, parse_sentence


@pytest.fixture(scope="module")
def dataset_items(repo_root: Path) -> list[DatasetItem]:
    """Load the versioned data/dataset.jsonl."""
    return load_dataset(repo_root / "data" / "dataset.jsonl")


def test_dataset_matches_generator_and_parser(
    repo_root: Path, dataset_items: list[DatasetItem]
) -> None:
    """data/dataset.jsonl must be deterministically reproducible and 100% parser-valid."""
    lexicon = load_lexicon(repo_root / "data" / "lexicon.yaml")
    regenerated = generate_dataset(
        world_path=repo_root / "data" / "world.yaml",
        lexicon=lexicon,
    )
    assert dataset_items == regenerated
    assert len(dataset_items) >= 120
    assert len({item.familia for item in dataset_items}) >= 4

    for item in dataset_items:
        parsed = parse_sentence(item.frase, lexicon)
        assert isinstance(parsed, ParseResult), (
            f"Dataset sentence {item.frase!r} rejected: {parsed}"
        )
        assert item.familia == parsed.construction
        assert item.palavras == [tok.surface for tok in parsed.tokens]


def test_dataset_anti_shortcut_gate(dataset_items: list[DatasetItem]) -> None:
    """Versioned dataset must pass every D4 anti-shortcut and SC-002 integrity check."""
    violations = run_dataset_checks(dataset_items)
    assert not violations, f"Dataset anti-shortcut gate failed: {violations}"


def test_sabotaged_negation_shortcut_fails_gate(
    dataset_items: list[DatasetItem],
) -> None:
    """A sabotaged corpus where 'não' only appears in class 0 must fail the gate."""
    sabotaged = [
        replace(item, rotulo=0) if "não" in item.palavras else item
        for item in dataset_items
    ]
    violations = run_dataset_checks(sabotaged)
    failed_checks = {v.check for v in violations}
    assert "negation_balance" in failed_checks, (
        f"Expected 'negation_balance' violation, got: {violations}"
    )


def test_three_splits_preserve_pairs_and_report_counts(
    dataset_items: list[DatasetItem],
) -> None:
    """All 3 D5 splits must never split minimal pairs and must produce accurate count reports."""
    # 1. Standard 60/20/20 stratified split
    std = standard_split(dataset_items, seed=42)
    assert std == standard_split(dataset_items, seed=42)
    std_rep = split_report(std)
    assert std_rep["total_items"] == len(dataset_items)
    assert std_rep["pair_leakage_count"] == 0
    assert std_rep["partitions"]["train"]["n_items"] == 144
    assert std_rep["partitions"]["val"]["n_items"] == 48
    assert std_rep["partitions"]["test"]["n_items"] == 48

    # 2. Family holdout split
    fam = family_holdout_split(dataset_items, seed=42)
    fam_rep = split_report(fam)
    assert fam_rep["total_items"] == len(dataset_items)
    assert fam_rep["pair_leakage_count"] == 0
    train_val_fams = {item.familia for item in (*fam.train, *fam.val)}
    test_fams = {item.familia for item in fam.test}
    assert not (train_val_fams & test_fams)
    assert test_fams == {"adjetivo+negacao", "locativo+negacao"}

    # 3. Lexical holdout split
    held_out = {"engenheiro", "engenheira", "robô"}
    lex = lexical_holdout_split(dataset_items, held_out_words=held_out, seed=42)
    lex_rep = split_report(lex)
    assert lex_rep["total_items"] == len(dataset_items)
    assert lex_rep["pair_leakage_count"] == 0
    train_val_vocab = {tok for item in (*lex.train, *lex.val) for tok in item.palavras}
    assert not (train_val_vocab & held_out)
    assert lex_rep["metadata"]["oov_item_rate"] == 1.0
    assert lex_rep["metadata"]["oov_token_rate"] > 0.0
