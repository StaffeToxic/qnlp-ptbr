"""Anti-shortcut and structural integrity gates for the contrastive dataset (research D4)."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass

from qnlp_ptbr.dataset.generate import DatasetItem


FUNCTION_WORDS = frozenset({"não", "em", "na", "no"})


@dataclass(frozen=True)
class CheckViolation:
    """Single failed anti-shortcut or structural dataset check."""

    check: str
    message: str


def run_dataset_checks(
    items: list[DatasetItem],
    *,
    min_items: int = 120,
    min_families: int = 4,
    negation_balance_tol: float = 0.05,
    length_diff_tol: float = 0.05,
) -> list[CheckViolation]:
    """Run all D4 anti-shortcut and SC-002 integrity checks; return list of violations."""
    violations: list[CheckViolation] = []

    # 1. Minimum size and family diversity (SC-002)
    if len(items) < min_items:
        violations.append(
            CheckViolation(
                check="min_items",
                message=f"Dataset has {len(items)} items; required >= {min_items}.",
            )
        )

    families = {item.familia for item in items}
    if len(families) < min_families:
        violations.append(
            CheckViolation(
                check="min_families",
                message=f"Dataset has {len(families)} families ({sorted(families)}); required >= {min_families}.",
            )
        )

    # 2. No duplicate IDs or duplicate sentences
    id_counts = Counter(item.id for item in items)
    dup_ids = sorted(k for k, v in id_counts.items() if v > 1)
    if dup_ids:
        violations.append(
            CheckViolation(
                check="unique_ids",
                message=f"Duplicate item IDs found: {dup_ids[:5]}.",
            )
        )

    sent_counts = Counter(item.frase for item in items)
    dup_sents = sorted(k for k, v in sent_counts.items() if v > 1)
    if dup_sents:
        violations.append(
            CheckViolation(
                check="unique_sentences",
                message=f"Duplicate sentences found: {dup_sents[:5]}.",
            )
        )

    # 3. Valid labels, non-empty regra_id, and balanced minimal pairs
    by_pair: dict[str, list[DatasetItem]] = defaultdict(list)
    for item in items:
        if item.rotulo not in (0, 1):
            violations.append(
                CheckViolation(
                    check="valid_labels",
                    message=f"Item {item.id} has invalid label {item.rotulo!r}.",
                )
            )
        if not item.regra_id.strip():
            violations.append(
                CheckViolation(
                    check="regra_id",
                    message=f"Item {item.id} has empty regra_id.",
                )
            )
        by_pair[item.par_id].append(item)

    bad_pairs = [
        par_id
        for par_id, group in by_pair.items()
        if len(group) != 2 or {g.rotulo for g in group} != {0, 1}
    ]
    if bad_pairs:
        violations.append(
            CheckViolation(
                check="minimal_pairs",
                message=(
                    f"{len(bad_pairs)} pairs do not contain exactly one label-0 and one label-1 item "
                    f"(e.g. {bad_pairs[:5]})."
                ),
            )
        )

    # 4. Anti-shortcut: every content word appears in both classes 0 and 1
    word_labels: dict[str, set[int]] = defaultdict(set)
    for item in items:
        for tok in item.palavras:
            if tok not in FUNCTION_WORDS:
                word_labels[tok].add(item.rotulo)

    one_sided_words = sorted(
        word for word, labels in word_labels.items() if labels != {0, 1}
    )
    if one_sided_words:
        violations.append(
            CheckViolation(
                check="content_word_both_classes",
                message=(
                    f"Content words appearing in only one class: {one_sided_words[:10]}."
                ),
            )
        )

    # 5. Anti-shortcut: 'não' appears ~50% in class 0 and ~50% in class 1
    neg_items = [item for item in items if "não" in item.palavras]
    if not neg_items:
        violations.append(
            CheckViolation(
                check="negation_balance",
                message="Dataset contains no sentences with 'não'.",
            )
        )
    else:
        pos_frac = sum(1 for item in neg_items if item.rotulo == 1) / len(neg_items)
        if abs(pos_frac - 0.5) > negation_balance_tol:
            violations.append(
                CheckViolation(
                    check="negation_balance",
                    message=(
                        f"Negation shortcut detected: 'não' has class-1 fraction "
                        f"{pos_frac:.3f} (expected 0.50 ± {negation_balance_tol})."
                    ),
                )
            )

    # 6. Anti-shortcut: sentence length balanced by class within each family
    by_family_label: dict[tuple[str, int], list[int]] = defaultdict(list)
    for item in items:
        by_family_label[(item.familia, item.rotulo)].append(len(item.palavras))

    for fam in sorted(families):
        lens_0 = by_family_label.get((fam, 0), [])
        lens_1 = by_family_label.get((fam, 1), [])
        if not lens_0 or not lens_1:
            violations.append(
                CheckViolation(
                    check="length_balance",
                    message=f"Family {fam!r} is missing items in class 0 or class 1.",
                )
            )
            continue
        mean_0 = sum(lens_0) / len(lens_0)
        mean_1 = sum(lens_1) / len(lens_1)
        if abs(mean_1 - mean_0) > length_diff_tol:
            violations.append(
                CheckViolation(
                    check="length_balance",
                    message=(
                        f"Length imbalance in family {fam!r}: "
                        f"mean(class 0)={mean_0:.2f}, mean(class 1)={mean_1:.2f}."
                    ),
                )
            )

    return violations
