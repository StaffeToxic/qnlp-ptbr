"""Unit tests for the Brazilian Portuguese pregroup lexicon, parser, and diagram builder."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

import pytest
import yaml
from lambeq import AtomicType

from qnlp_ptbr.grammar import (
    Lexicon,
    ParseRejection,
    ParseResult,
    load_lexicon,
    parse_pregroup_type,
    parse_sentence,
    to_diagram,
)

CORE_CONSTRUCTIONS = ("svo", "sv", "negacao", "adjetivo", "locativo")
REJECTION_CODES = ("lexico", "concordancia", "ambigua", "fora-da-gramatica")


@pytest.fixture(scope="module")
def lexicon(repo_root: Path) -> Lexicon:
    """Load the versioned repository lexicon."""
    return load_lexicon(repo_root / "data" / "lexicon.yaml")


@pytest.fixture(scope="module")
def gold_data(repo_root: Path) -> dict[str, Any]:
    """Load tests/fixtures/gold.yaml."""
    path = repo_root / "tests" / "fixtures" / "gold.yaml"
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def assert_gold_valid_item(item: dict[str, Any], lex: Lexicon) -> None:
    """Verify a single gold valid item against parse_sentence and to_diagram."""
    sentence = item["sentence"]
    result = parse_sentence(sentence, lex)
    assert isinstance(result, ParseResult), (
        f"Expected valid parse for {sentence!r}, got rejection: {result}"
    )
    assert result.construction == item["construction"], (
        f"Sentence {sentence!r}: expected construction {item['construction']!r}, "
        f"got {result.construction!r}"
    )

    actual_tokens = [
        {"word": tok.surface, "role": tok.role, "type": tok.pregroup_type}
        for tok in result.tokens
    ]
    assert actual_tokens == item["expected_tokens"], (
        f"Sentence {sentence!r}: token/type mismatch.\n"
        f"Expected: {item['expected_tokens']}\n"
        f"Actual:   {actual_tokens}"
    )

    diagram = to_diagram(result, lex)
    assert diagram.cod == AtomicType.SENTENCE, (
        f"Sentence {sentence!r}: diagram codomain {diagram.cod} != {AtomicType.SENTENCE}"
    )


def test_gold_fixture_coverage(gold_data: dict[str, Any]) -> None:
    """Gold fixture must have >= 3 valid sentences per core construction and >= 10 invalid cases."""
    valid_counts = Counter(item["construction"] for item in gold_data["valid"])
    for construction in CORE_CONSTRUCTIONS:
        assert valid_counts[construction] >= 3, (
            f"Expected >= 3 gold valid sentences for {construction!r}, "
            f"found {valid_counts[construction]}."
        )

    invalid_items = gold_data["invalid"]
    assert len(invalid_items) >= 10, (
        f"Expected >= 10 gold invalid sentences, found {len(invalid_items)}."
    )
    invalid_codes = {item["expected_code"] for item in invalid_items}
    assert set(REJECTION_CODES).issubset(invalid_codes), (
        f"Missing rejection codes in gold invalid set: "
        f"{set(REJECTION_CODES) - invalid_codes}"
    )


def test_gold_valid_sentences(
    gold_data: dict[str, Any], lexicon: Lexicon
) -> None:
    """100% of gold valid sentences must parse to expected types and valid lambeq diagrams."""
    for item in gold_data["valid"]:
        assert_gold_valid_item(item, lexicon)


def test_gold_invalid_sentences(
    gold_data: dict[str, Any], lexicon: Lexicon
) -> None:
    """100% of gold invalid sentences must be rejected with the exact expected code and reason."""
    for item in gold_data["invalid"]:
        sentence = item["sentence"]
        expected_code = item["expected_code"]
        result = parse_sentence(sentence, lexicon)
        assert isinstance(result, ParseRejection), (
            f"Expected rejection ({expected_code}) for {sentence!r}, got valid parse: {result}"
        )
        assert result.code == expected_code, (
            f"Sentence {sentence!r}: expected rejection code {expected_code!r}, "
            f"got {result.code!r} (reason: {result.reason})"
        )
        assert result.reason.strip(), (
            f"Sentence {sentence!r}: rejection reason must be non-empty."
        )


def test_sabotaged_transitive_verb_type_fails_gold(
    gold_data: dict[str, Any], lexicon: Lexicon
) -> None:
    """Sabotaging transitive_verb pregroup type in lexicon must break the gold gate."""
    sabotaged_types = dict(lexicon.category_types)
    sabotaged_types["transitive_verb"] = "n.r @ s"  # wrong: missing object adjoint n.l
    sabotaged_lexicon = Lexicon(
        version=lexicon.version,
        language=lexicon.language,
        category_types=sabotaged_types,
        entries=list(lexicon.entries),
    )

    svo_item = next(
        item for item in gold_data["valid"] if item["construction"] == "svo"
    )
    with pytest.raises(AssertionError, match="token/type mismatch"):
        assert_gold_valid_item(svo_item, sabotaged_lexicon)


def test_parse_pregroup_type_validation() -> None:
    """parse_pregroup_type parses valid types and rejects unknown atoms or adjoints."""
    n = AtomicType.NOUN
    s = AtomicType.SENTENCE
    assert parse_pregroup_type("n.r @ s @ n.l") == (n.r @ s @ n.l)
    assert parse_pregroup_type("n.r @ s @ s.l @ n") == (n.r @ s @ s.l @ n)

    with pytest.raises(ValueError, match="Unknown atomic type"):
        parse_pregroup_type("p @ n.l")

    with pytest.raises(ValueError, match="Invalid adjoint"):
        parse_pregroup_type("n.x @ s")
