"""Lexicon loader and morphosyntactic feature definitions."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from lambeq.backend.grammar import Ty
from qnlp_ptbr.grammar.types import DEFAULT_CATEGORY_TYPES, parse_pregroup_type


VALID_CATEGORIES = frozenset(DEFAULT_CATEGORY_TYPES)
VALID_GENDERS = frozenset({"m", "f", "n"})
VALID_NUMBERS = frozenset({"sg", "pl", "n"})


@dataclass(frozen=True)
class LexicalEntry:
    """Single lexical entry with grammatical category and agreement features."""

    word: str
    category: str
    gender: str = "n"
    number: str = "n"
    locative: bool = False


class Lexicon:
    """Versioned Brazilian Portuguese lexicon with category pregroup types."""

    def __init__(
        self,
        *,
        version: str,
        language: str,
        category_types: dict[str, str],
        entries: list[LexicalEntry],
    ) -> None:
        self.version = version
        self.language = language
        self.category_types: dict[str, str] = dict(category_types)
        self._compiled_types: dict[str, Ty] = {
            cat: parse_pregroup_type(spec)
            for cat, spec in self.category_types.items()
        }
        self._entries: tuple[LexicalEntry, ...] = tuple(entries)
        self._by_word: dict[str, list[LexicalEntry]] = {}
        for entry in self._entries:
            self._by_word.setdefault(entry.word, []).append(entry)

    @property
    def entries(self) -> tuple[LexicalEntry, ...]:
        """Return all lexical entries."""
        return self._entries

    def lookup(self, word: str) -> tuple[LexicalEntry, ...]:
        """Return all lexical entries matching the exact word (or lowercase fallback)."""
        if word in self._by_word:
            return tuple(self._by_word[word])
        lowered = word.lower()
        if lowered in self._by_word:
            return tuple(self._by_word[lowered])
        return ()

    def type_spec_for(self, category: str) -> str:
        """Return the canonical pregroup type string for a category."""
        if category not in self.category_types:
            raise KeyError(f"Category {category!r} missing from lexicon category_types.")
        return self.category_types[category]

    def type_for(self, category: str) -> Ty:
        """Return the lambeq Ty for a category."""
        if category not in self._compiled_types:
            raise KeyError(f"Category {category!r} missing from lexicon category_types.")
        return self._compiled_types[category]


def default_lexicon_path() -> Path:
    """Return the default path to data/lexicon.yaml in the repository."""
    return Path(__file__).resolve().parents[3] / "data" / "lexicon.yaml"


def load_lexicon(path: Path | str | None = None) -> Lexicon:
    """Load and validate a lexicon YAML file."""
    lexicon_path = Path(path) if path is not None else default_lexicon_path()
    raw: dict[str, Any] = yaml.safe_load(lexicon_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"Invalid lexicon format in {lexicon_path}.")

    category_types = raw.get("category_types")
    if not isinstance(category_types, dict):
        raise ValueError("Lexicon must define 'category_types' mapping.")
    missing_cats = VALID_CATEGORIES - set(category_types)
    if missing_cats:
        raise ValueError(f"Lexicon missing category_types for: {sorted(missing_cats)}")

    raw_entries = raw.get("entries")
    if not isinstance(raw_entries, list) or not raw_entries:
        raise ValueError("Lexicon must define a non-empty 'entries' list.")

    entries: list[LexicalEntry] = []
    for item in raw_entries:
        word = str(item["word"]).strip()
        category = str(item["category"]).strip()
        gender = str(item.get("gender", "n")).strip()
        number = str(item.get("number", "n")).strip()
        locative = bool(item.get("locative", False))
        if category not in VALID_CATEGORIES:
            raise ValueError(f"Invalid category {category!r} for word {word!r}.")
        if gender not in VALID_GENDERS:
            raise ValueError(f"Invalid gender {gender!r} for word {word!r}.")
        if number not in VALID_NUMBERS:
            raise ValueError(f"Invalid number {number!r} for word {word!r}.")
        entries.append(
            LexicalEntry(
                word=word,
                category=category,
                gender=gender,
                number=number,
                locative=locative,
            )
        )

    return Lexicon(
        version=str(raw.get("version", "0.0.0")),
        language=str(raw.get("language", "pt-BR")),
        category_types={str(k): str(v) for k, v in category_types.items()},
        entries=entries,
    )
