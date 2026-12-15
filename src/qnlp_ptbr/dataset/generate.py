"""Rule-based generator for minimal contrastive pairs validated by parse_sentence."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path
from typing import Any

import yaml

from qnlp_ptbr.grammar import Lexicon, ParseResult, load_lexicon, parse_sentence


@dataclass(frozen=True)
class WorldFact:
    """Single ground-truth fact in the controlled microworld."""

    id: str
    subject: str
    verb: str
    object: str
    adjective: str
    prep: str
    location: str


@dataclass(frozen=True)
class DatasetItem:
    """Single labeled dataset item following plan decision 3."""

    id: str
    frase: str
    par_id: str
    tipo_contraste: str
    familia: str
    rotulo: int
    regra_id: str
    palavras: list[str]

    def to_dict(self) -> dict[str, Any]:
        """Serialize item to a JSON-compatible dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> DatasetItem:
        """Deserialize item from a dictionary."""
        return cls(
            id=str(data["id"]),
            frase=str(data["frase"]),
            par_id=str(data["par_id"]),
            tipo_contraste=str(data["tipo_contraste"]),
            familia=str(data["familia"]),
            rotulo=int(data["rotulo"]),
            regra_id=str(data["regra_id"]),
            palavras=[str(w) for w in data["palavras"]],
        )


def default_world_path() -> Path:
    """Return the default path to data/world.yaml."""
    return Path(__file__).resolve().parents[3] / "data" / "world.yaml"


def default_dataset_path() -> Path:
    """Return the default path to data/dataset.jsonl."""
    return Path(__file__).resolve().parents[3] / "data" / "dataset.jsonl"


def load_world(path: Path | str | None = None) -> tuple[list[WorldFact], dict[str, str]]:
    """Load microworld facts and rule descriptions from YAML."""
    world_path = Path(path) if path is not None else default_world_path()
    raw: dict[str, Any] = yaml.safe_load(world_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"Invalid world YAML in {world_path}.")

    rules = {str(k): str(v) for k, v in raw.get("rules", {}).items()}
    raw_facts = raw.get("facts")
    if not isinstance(raw_facts, list) or not raw_facts:
        raise ValueError(f"World file {world_path} must define a non-empty 'facts' list.")

    facts = [
        WorldFact(
            id=str(entry["id"]),
            subject=str(entry["subject"]),
            verb=str(entry["verb"]),
            object=str(entry["object"]),
            adjective=str(entry["adjective"]),
            prep=str(entry["prep"]),
            location=str(entry["location"]),
        )
        for entry in raw_facts
    ]
    return facts, rules


def generate_dataset(
    world_path: Path | str | None = None,
    lexicon: Lexicon | None = None,
) -> list[DatasetItem]:
    """Generate rule-labeled minimal pairs from world.yaml, validating each via parse_sentence."""
    facts, rules = load_world(world_path)
    lex = lexicon if lexicon is not None else load_lexicon()

    items: list[DatasetItem] = []
    item_counter = 0

    def add_pair(
        *,
        par_id: str,
        tipo_contraste: str,
        pos_sentence: str,
        pos_rule: str,
        neg_sentence: str,
        neg_rule: str,
    ) -> None:
        nonlocal item_counter
        for sentence, label, rule_id in (
            (pos_sentence, 1, pos_rule),
            (neg_sentence, 0, neg_rule),
        ):
            if rules and rule_id not in rules:
                raise ValueError(f"Undocumented rule_id {rule_id!r} not in world.yaml rules.")
            parsed = parse_sentence(sentence, lex)
            if not isinstance(parsed, ParseResult):
                raise ValueError(
                    f"Generated sentence {sentence!r} rejected by parser: "
                    f"[{parsed.code}] {parsed.reason}"
                )
            item_counter += 1
            items.append(
                DatasetItem(
                    id=f"item-{item_counter:04d}",
                    frase=sentence,
                    par_id=par_id,
                    tipo_contraste=tipo_contraste,
                    familia=parsed.construction,
                    rotulo=label,
                    regra_id=rule_id,
                    palavras=[tok.surface for tok in parsed.tokens],
                )
            )

    for fact in facts:
        s, v, o = fact.subject, fact.verb, fact.object
        adj, prep, loc = fact.adjective, fact.prep, fact.location

        # 1. SVO transitive (role inversion)
        add_pair(
            par_id=f"{fact.id}-svo",
            tipo_contraste="inversao_papeis",
            pos_sentence=f"{s} {v} {o}",
            pos_rule="R_SVO_POS",
            neg_sentence=f"{o} {v} {s}",
            neg_rule="R_SVO_INV",
        )

        # 2. Pre-verbal negation (negated false -> 1 vs negated true -> 0)
        add_pair(
            par_id=f"{fact.id}-negacao",
            tipo_contraste="negacao",
            pos_sentence=f"{o} não {v} {s}",
            pos_rule="R_NEG_FALSE_TO_TRUE",
            neg_sentence=f"{s} não {v} {o}",
            neg_rule="R_NEG_TRUE_TO_FALSE",
        )

        # 3. Post-nominal adjective on subject (role inversion with identical lexicon)
        add_pair(
            par_id=f"{fact.id}-adjetivo",
            tipo_contraste="adjetivo",
            pos_sentence=f"{s} {adj} {v} {o}",
            pos_rule="R_ADJ_POS",
            neg_sentence=f"{o} {adj} {v} {s}",
            neg_rule="R_ADJ_INV",
        )

        # 4. Post-verbal locative (role inversion with identical lexicon)
        add_pair(
            par_id=f"{fact.id}-locativo",
            tipo_contraste="locativo",
            pos_sentence=f"{s} {v} {o} {prep} {loc}",
            pos_rule="R_LOC_POS",
            neg_sentence=f"{o} {v} {s} {prep} {loc}",
            neg_rule="R_LOC_INV",
        )

        # 5. Composition: adjective + negation (for family holdout generalization)
        add_pair(
            par_id=f"{fact.id}-adj-neg",
            tipo_contraste="negacao",
            pos_sentence=f"{o} {adj} não {v} {s}",
            pos_rule="R_COMP_ADJ_NEG_FALSE_TO_TRUE",
            neg_sentence=f"{s} {adj} não {v} {o}",
            neg_rule="R_COMP_ADJ_NEG_TRUE_TO_FALSE",
        )

        # 6. Composition: negation + locative (for family holdout generalization)
        add_pair(
            par_id=f"{fact.id}-loc-neg",
            tipo_contraste="negacao",
            pos_sentence=f"{o} não {v} {s} {prep} {loc}",
            pos_rule="R_COMP_LOC_NEG_FALSE_TO_TRUE",
            neg_sentence=f"{s} não {v} {o} {prep} {loc}",
            neg_rule="R_COMP_LOC_NEG_TRUE_TO_FALSE",
        )

    return items


def save_dataset(items: list[DatasetItem], path: Path | str | None = None) -> Path:
    """Write dataset items to a UTF-8 JSONL file."""
    out_path = Path(path) if path is not None else default_dataset_path()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        json.dumps(item.to_dict(), ensure_ascii=False)
        for item in items
    ]
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out_path


def load_dataset(path: Path | str | None = None) -> list[DatasetItem]:
    """Load dataset items from a UTF-8 JSONL file."""
    in_path = Path(path) if path is not None else default_dataset_path()
    items: list[DatasetItem] = []
    for line in in_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        items.append(DatasetItem.from_dict(json.loads(stripped)))
    return items
