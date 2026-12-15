"""Configurable dataset splits (standard, family holdout, lexical holdout) with pair grouping (D5)."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
import random
from typing import Any

from qnlp_ptbr.dataset.generate import DatasetItem


@dataclass(frozen=True)
class DatasetSplit:
    """Train/val/test split keeping minimal pairs strictly intact."""

    name: str
    train: tuple[DatasetItem, ...]
    val: tuple[DatasetItem, ...]
    test: tuple[DatasetItem, ...]
    metadata: dict[str, Any]


def _group_by_pair(items: list[DatasetItem]) -> dict[str, list[DatasetItem]]:
    grouped: dict[str, list[DatasetItem]] = defaultdict(list)
    for item in items:
        grouped[item.par_id].append(item)
    return dict(grouped)


def _flatten_pairs(
    pair_ids: list[str], grouped: dict[str, list[DatasetItem]]
) -> tuple[DatasetItem, ...]:
    out: list[DatasetItem] = []
    for pid in pair_ids:
        out.extend(grouped[pid])
    return tuple(out)


def standard_split(
    items: list[DatasetItem],
    *,
    train_ratio: float = 0.6,
    val_ratio: float = 0.2,
    seed: int = 42,
) -> DatasetSplit:
    """60/20/20 split stratified by family, keeping minimal pairs together."""
    rng = random.Random(seed)
    grouped = _group_by_pair(items)

    pairs_by_family: dict[str, list[str]] = defaultdict(list)
    for pid, group in grouped.items():
        families = {g.familia for g in group}
        if len(families) != 1:
            raise ValueError(f"Pair {pid!r} spans multiple families: {families}")
        pairs_by_family[next(iter(families))].append(pid)

    train_pids: list[str] = []
    val_pids: list[str] = []
    test_pids: list[str] = []

    for fam in sorted(pairs_by_family):
        pids = sorted(pairs_by_family[fam])
        rng.shuffle(pids)
        n = len(pids)
        n_train = round(n * train_ratio)
        n_val = round(n * val_ratio)
        if n_train + n_val >= n and n >= 3:
            n_val = max(1, n - n_train - 1)
        train_pids.extend(pids[:n_train])
        val_pids.extend(pids[n_train : n_train + n_val])
        test_pids.extend(pids[n_train + n_val :])

    return DatasetSplit(
        name="standard",
        train=_flatten_pairs(train_pids, grouped),
        val=_flatten_pairs(val_pids, grouped),
        test=_flatten_pairs(test_pids, grouped),
        metadata={"seed": seed, "train_ratio": train_ratio, "val_ratio": val_ratio},
    )


def family_holdout_split(
    items: list[DatasetItem],
    *,
    held_out_families: set[str] | frozenset[str] = frozenset(
        {"adjetivo+negacao", "locativo+negacao"}
    ),
    val_ratio: float = 0.25,
    seed: int = 42,
) -> DatasetSplit:
    """Hold out whole construction families for test; split remaining pairs into train/val."""
    rng = random.Random(seed)
    grouped = _group_by_pair(items)

    test_pids: list[str] = []
    remaining_by_family: dict[str, list[str]] = defaultdict(list)
    for pid, group in grouped.items():
        fam = group[0].familia
        if fam in held_out_families:
            test_pids.append(pid)
        else:
            remaining_by_family[fam].append(pid)

    train_pids: list[str] = []
    val_pids: list[str] = []
    for fam in sorted(remaining_by_family):
        pids = sorted(remaining_by_family[fam])
        rng.shuffle(pids)
        n_val = max(1, round(len(pids) * val_ratio)) if len(pids) > 1 else 0
        val_pids.extend(pids[:n_val])
        train_pids.extend(pids[n_val:])

    return DatasetSplit(
        name="family_holdout",
        train=_flatten_pairs(train_pids, grouped),
        val=_flatten_pairs(val_pids, grouped),
        test=_flatten_pairs(sorted(test_pids), grouped),
        metadata={
            "seed": seed,
            "held_out_families": sorted(held_out_families),
            "val_ratio": val_ratio,
        },
    )


def lexical_holdout_split(
    items: list[DatasetItem],
    *,
    held_out_words: set[str] | frozenset[str] = frozenset(
        {"engenheiro", "engenheira", "robô"}
    ),
    val_ratio: float = 0.25,
    seed: int = 42,
) -> DatasetSplit:
    """Hold out whole lexical items to test; report OOV rate in test."""
    rng = random.Random(seed)
    grouped = _group_by_pair(items)

    test_pids: list[str] = []
    remaining_by_family: dict[str, list[str]] = defaultdict(list)
    for pid, group in grouped.items():
        pair_words = {tok for item in group for tok in item.palavras}
        if pair_words & set(held_out_words):
            test_pids.append(pid)
        else:
            remaining_by_family[group[0].familia].append(pid)

    train_pids: list[str] = []
    val_pids: list[str] = []
    for fam in sorted(remaining_by_family):
        pids = sorted(remaining_by_family[fam])
        rng.shuffle(pids)
        n_val = max(1, round(len(pids) * val_ratio)) if len(pids) > 1 else 0
        val_pids.extend(pids[:n_val])
        train_pids.extend(pids[n_val:])

    train_items = _flatten_pairs(train_pids, grouped)
    val_items = _flatten_pairs(val_pids, grouped)
    test_items = _flatten_pairs(sorted(test_pids), grouped)

    train_vocab = {tok for item in train_items for tok in item.palavras}
    test_tokens = [tok for item in test_items for tok in item.palavras]
    oov_tokens = [tok for tok in test_tokens if tok not in train_vocab]
    oov_items = [
        item for item in test_items if any(tok not in train_vocab for tok in item.palavras)
    ]

    return DatasetSplit(
        name="lexical_holdout",
        train=train_items,
        val=val_items,
        test=test_items,
        metadata={
            "seed": seed,
            "held_out_words": sorted(held_out_words),
            "val_ratio": val_ratio,
            "oov_token_rate": len(oov_tokens) / len(test_tokens) if test_tokens else 0.0,
            "oov_item_rate": len(oov_items) / len(test_items) if test_items else 0.0,
            "oov_vocab": sorted(set(oov_tokens)),
        },
    )


def split_report(split: DatasetSplit) -> dict[str, Any]:
    """Build a structured count report for a DatasetSplit (by split, family, and label)."""
    partitions = {
        "train": split.train,
        "val": split.val,
        "test": split.test,
    }
    pair_sets = {name: {item.par_id for item in part} for name, part in partitions.items()}
    pair_overlap = (
        (pair_sets["train"] & pair_sets["val"])
        | (pair_sets["train"] & pair_sets["test"])
        | (pair_sets["val"] & pair_sets["test"])
    )

    counts: dict[str, Any] = {}
    for name, part in partitions.items():
        counts[name] = {
            "n_items": len(part),
            "n_pairs": len(pair_sets[name]),
            "by_label": dict(sorted(Counter(item.rotulo for item in part).items())),
            "by_family": dict(sorted(Counter(item.familia for item in part).items())),
        }

    return {
        "name": split.name,
        "total_items": sum(len(part) for part in partitions.values()),
        "pair_leakage_count": len(pair_overlap),
        "partitions": counts,
        "metadata": dict(split.metadata),
    }
