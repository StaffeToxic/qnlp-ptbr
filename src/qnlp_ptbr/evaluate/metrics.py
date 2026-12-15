"""Classification metrics for contrastive sentence evaluation."""

from __future__ import annotations

import math
from collections import defaultdict
from typing import Any, Sequence

import numpy as np


def _as_int_array(values: Sequence[int], name: str) -> np.ndarray:
    arr = np.asarray(values)
    if arr.ndim != 1 or arr.size == 0:
        raise ValueError(f"{name} must be a non-empty 1D sequence.")
    if arr.dtype == bool or not np.issubdtype(arr.dtype, np.integer):
        raise ValueError(f"{name} must contain integer class labels.")
    return arr.astype(np.int64, copy=False)


def _check_same_length(*pairs: tuple[str, Sequence[Any] | np.ndarray]) -> int:
    lengths = [(name, len(seq)) for name, seq in pairs]
    expected = lengths[0][1]
    if expected == 0:
        raise ValueError(f"{lengths[0][0]} must not be empty.")
    for name, length in lengths[1:]:
        if length != expected:
            raise ValueError(
                f"Length mismatch: {lengths[0][0]} has {expected} items, "
                f"but {name} has {length}."
            )
    return expected


def balanced_accuracy(y_true: Sequence[int], y_pred: Sequence[int]) -> float:
    """Compute balanced accuracy (macro-averaged recall over present true classes)."""
    yt = _as_int_array(y_true, "y_true")
    yp = _as_int_array(y_pred, "y_pred")
    _check_same_length(("y_true", yt), ("y_pred", yp))

    classes = np.unique(yt)
    recalls: list[float] = []
    for cls in classes:
        mask = yt == cls
        tp = int(np.sum(yp[mask] == cls))
        recalls.append(tp / int(np.sum(mask)))
    return float(np.mean(recalls))


def pair_accuracy(
    y_true: Sequence[int],
    y_pred: Sequence[int],
    par_ids: Sequence[str],
) -> float:
    """Compute pair accuracy: fraction of par_id groups where every item is predicted correctly."""
    yt = _as_int_array(y_true, "y_true")
    yp = _as_int_array(y_pred, "y_pred")
    _check_same_length(("y_true", yt), ("y_pred", yp), ("par_ids", par_ids))

    groups: dict[str, list[bool]] = defaultdict(list)
    for true_val, pred_val, pid in zip(yt.tolist(), yp.tolist(), par_ids, strict=True):
        groups[str(pid)].append(true_val == pred_val)

    correct_pairs = sum(1 for outcomes in groups.values() if all(outcomes))
    return float(correct_pairs / len(groups))


def f1_macro(y_true: Sequence[int], y_pred: Sequence[int]) -> float:
    """Compute macro-averaged F1 score across all classes in y_true U y_pred."""
    yt = _as_int_array(y_true, "y_true")
    yp = _as_int_array(y_pred, "y_pred")
    _check_same_length(("y_true", yt), ("y_pred", yp))

    classes = np.union1d(yt, yp)
    f1s: list[float] = []
    for cls in classes:
        tp = int(np.sum((yt == cls) & (yp == cls)))
        fp = int(np.sum((yt != cls) & (yp == cls)))
        fn = int(np.sum((yt == cls) & (yp != cls)))
        denom = 2 * tp + fp + fn
        f1s.append((2.0 * tp / denom) if denom > 0 else 0.0)
    return float(np.mean(f1s))


def binary_log_loss(
    y_true: Sequence[int],
    y_prob: Sequence[float],
    *,
    eps: float = 1e-15,
) -> float:
    """Compute binary cross-entropy log-loss for labels in {0, 1} and class-1 probabilities."""
    yt = _as_int_array(y_true, "y_true")
    probs = np.asarray(y_prob, dtype=np.float64)
    if probs.ndim != 1:
        raise ValueError("y_prob must be a 1D sequence of probabilities.")
    _check_same_length(("y_true", yt), ("y_prob", probs))

    if not np.all((yt == 0) | (yt == 1)):
        raise ValueError("binary_log_loss requires y_true values in {0, 1}.")
    if not np.all(np.isfinite(probs)):
        raise ValueError("y_prob must contain only finite numbers.")
    if np.any((probs < 0.0) | (probs > 1.0)):
        raise ValueError("y_prob values must lie in [0.0, 1.0].")
    if not (0.0 < eps < 0.5):
        raise ValueError("eps must be in (0, 0.5).")

    clipped = np.clip(probs, eps, 1.0 - eps)
    losses = -(yt * np.log(clipped) + (1.0 - yt) * np.log(1.0 - clipped))
    val = float(np.mean(losses))
    if not math.isfinite(val):
        raise ValueError("Computed log-loss is not finite.")
    return val


def compute_metrics(
    y_true: Sequence[int],
    y_pred: Sequence[int],
    *,
    y_prob: Sequence[float] | None = None,
    par_ids: Sequence[str] | None = None,
) -> dict[str, float | int | None]:
    """Compute standard global metrics dictionary for a set of predictions."""
    n = _check_same_length(("y_true", y_true), ("y_pred", y_pred))
    result: dict[str, float | int | None] = {
        "balanced_accuracy": balanced_accuracy(y_true, y_pred),
        "pair_accuracy": pair_accuracy(y_true, y_pred, par_ids) if par_ids is not None else None,
        "f1_macro": f1_macro(y_true, y_pred),
        "log_loss": binary_log_loss(y_true, y_prob) if y_prob is not None else None,
        "n": n,
    }
    return result


def compute_metrics_by_family(
    y_true: Sequence[int],
    y_pred: Sequence[int],
    families: Sequence[str],
    *,
    y_prob: Sequence[float] | None = None,
    par_ids: Sequence[str] | None = None,
) -> dict[str, dict[str, float | int | None]]:
    """Compute metrics separately for each construction family, sorted by family name."""
    checks: list[tuple[str, Sequence[Any]]] = [
        ("y_true", y_true),
        ("y_pred", y_pred),
        ("families", families),
    ]
    if y_prob is not None:
        checks.append(("y_prob", y_prob))
    if par_ids is not None:
        checks.append(("par_ids", par_ids))
    _check_same_length(*checks)

    indices_by_family: dict[str, list[int]] = defaultdict(list)
    for idx, fam in enumerate(families):
        indices_by_family[str(fam)].append(idx)

    out: dict[str, dict[str, float | int | None]] = {}
    for fam in sorted(indices_by_family.keys()):
        idxs = indices_by_family[fam]
        sub_true = [y_true[i] for i in idxs]
        sub_pred = [y_pred[i] for i in idxs]
        sub_prob = [y_prob[i] for i in idxs] if y_prob is not None else None
        sub_pids = [par_ids[i] for i in idxs] if par_ids is not None else None
        out[fam] = compute_metrics(
            sub_true,
            sub_pred,
            y_prob=sub_prob,
            par_ids=sub_pids,
        )
    return out
