"""Block bootstrap confidence intervals grouped by par_id and paired difference tests."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict, dataclass
from typing import Any, Callable, Sequence

import numpy as np

from qnlp_ptbr.evaluate.metrics import balanced_accuracy, pair_accuracy

MetricFn = Callable[..., float]


@dataclass(frozen=True)
class BootstrapCI:
    """Percentile confidence interval produced by block bootstrap."""

    estimate: float
    lower: float
    upper: float
    confidence: float
    n_resamples: int
    n_blocks: int
    seed: int

    def to_dict(self) -> dict[str, float | int]:
        return asdict(self)


def _group_indices_by_par_id(par_ids: Sequence[str]) -> list[tuple[str, list[int]]]:
    groups: dict[str, list[int]] = defaultdict(list)
    for idx, pid in enumerate(par_ids):
        groups[str(pid)].append(idx)
    return [(pid, groups[pid]) for pid in sorted(groups.keys())]


def _validate_bootstrap_args(
    n_resamples: int,
    confidence: float,
    seed: int,
) -> None:
    if isinstance(n_resamples, bool) or not isinstance(n_resamples, int) or n_resamples < 1:
        raise ValueError("n_resamples must be a positive integer.")
    if not (0.0 < confidence < 1.0):
        raise ValueError("confidence must lie strictly in (0, 1).")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer.")


def _evaluate_metric(
    metric_fn: MetricFn,
    y_true: Sequence[int],
    y_pred: Sequence[int],
    par_ids: Sequence[str],
    y_prob: Sequence[float] | None,
) -> float:
    if metric_fn is pair_accuracy:
        return float(pair_accuracy(y_true, y_pred, par_ids))
    try:
        return float(metric_fn(y_true, y_pred))
    except TypeError:
        if y_prob is not None:
            return float(metric_fn(y_true, y_prob))
        return float(metric_fn(y_true, y_pred, par_ids))


def block_bootstrap_ci(
    y_true: Sequence[int],
    y_pred: Sequence[int],
    par_ids: Sequence[str],
    metric_fn: MetricFn = balanced_accuracy,
    *,
    y_prob: Sequence[float] | None = None,
    n_resamples: int = 5000,
    confidence: float = 0.95,
    seed: int = 42,
) -> BootstrapCI:
    """Compute a reproducible percentile bootstrap CI resampling whole par_id blocks."""
    _validate_bootstrap_args(n_resamples, confidence, seed)
    n = len(y_true)
    if n == 0 or len(y_pred) != n or len(par_ids) != n:
        raise ValueError("y_true, y_pred, and par_ids must be non-empty and of equal length.")
    if y_prob is not None and len(y_prob) != n:
        raise ValueError("y_prob must have the same length as y_true.")

    blocks = _group_indices_by_par_id(par_ids)
    n_blocks = len(blocks)
    estimate = _evaluate_metric(metric_fn, y_true, y_pred, par_ids, y_prob)

    rng = np.random.default_rng(seed)
    draws = rng.integers(0, n_blocks, size=(n_resamples, n_blocks))

    boot_scores = np.empty(n_resamples, dtype=np.float64)
    for b_idx in range(n_resamples):
        r_true: list[int] = []
        r_pred: list[int] = []
        r_pids: list[str] = []
        r_prob: list[float] | None = [] if y_prob is not None else None

        for slot, blk_idx in enumerate(draws[b_idx].tolist()):
            pid, idxs = blocks[blk_idx]
            # Tag each drawn block with its draw slot so pair_accuracy treats repeated draws distinctly
            tagged_pid = f"{pid}#{slot}"
            for i in idxs:
                r_true.append(int(y_true[i]))
                r_pred.append(int(y_pred[i]))
                r_pids.append(tagged_pid)
                if r_prob is not None and y_prob is not None:
                    r_prob.append(float(y_prob[i]))

        boot_scores[b_idx] = _evaluate_metric(metric_fn, r_true, r_pred, r_pids, r_prob)

    alpha = 1.0 - confidence
    lower = float(np.quantile(boot_scores, alpha / 2.0))
    upper = float(np.quantile(boot_scores, 1.0 - alpha / 2.0))
    return BootstrapCI(
        estimate=estimate,
        lower=lower,
        upper=upper,
        confidence=confidence,
        n_resamples=n_resamples,
        n_blocks=n_blocks,
        seed=seed,
    )


def paired_bootstrap_diff(
    y_true: Sequence[int],
    y_pred_a: Sequence[int],
    y_pred_b: Sequence[int],
    par_ids: Sequence[str],
    metric_fn: MetricFn = balanced_accuracy,
    *,
    y_prob_a: Sequence[float] | None = None,
    y_prob_b: Sequence[float] | None = None,
    n_resamples: int = 5000,
    confidence: float = 0.95,
    seed: int = 42,
) -> BootstrapCI:
    """Compute a paired block-bootstrap CI for delta = metric(A) - metric(B) over par_id blocks."""
    _validate_bootstrap_args(n_resamples, confidence, seed)
    n = len(y_true)
    if n == 0 or len(y_pred_a) != n or len(y_pred_b) != n or len(par_ids) != n:
        raise ValueError(
            "y_true, y_pred_a, y_pred_b, and par_ids must be non-empty and of equal length."
        )
    if (y_prob_a is not None and len(y_prob_a) != n) or (
        y_prob_b is not None and len(y_prob_b) != n
    ):
        raise ValueError("y_prob_a and y_prob_b must have the same length as y_true.")

    blocks = _group_indices_by_par_id(par_ids)
    n_blocks = len(blocks)

    obs_a = _evaluate_metric(metric_fn, y_true, y_pred_a, par_ids, y_prob_a)
    obs_b = _evaluate_metric(metric_fn, y_true, y_pred_b, par_ids, y_prob_b)
    estimate = obs_a - obs_b

    rng = np.random.default_rng(seed)
    draws = rng.integers(0, n_blocks, size=(n_resamples, n_blocks))

    diffs = np.empty(n_resamples, dtype=np.float64)
    for b_idx in range(n_resamples):
        r_true: list[int] = []
        r_pred_a: list[int] = []
        r_pred_b: list[int] = []
        r_pids: list[str] = []
        r_prob_a: list[float] | None = [] if y_prob_a is not None else None
        r_prob_b: list[float] | None = [] if y_prob_b is not None else None

        for slot, blk_idx in enumerate(draws[b_idx].tolist()):
            pid, idxs = blocks[blk_idx]
            tagged_pid = f"{pid}#{slot}"
            for i in idxs:
                r_true.append(int(y_true[i]))
                r_pred_a.append(int(y_pred_a[i]))
                r_pred_b.append(int(y_pred_b[i]))
                r_pids.append(tagged_pid)
                if r_prob_a is not None and y_prob_a is not None:
                    r_prob_a.append(float(y_prob_a[i]))
                if r_prob_b is not None and y_prob_b is not None:
                    r_prob_b.append(float(y_prob_b[i]))

        score_a = _evaluate_metric(metric_fn, r_true, r_pred_a, r_pids, r_prob_a)
        score_b = _evaluate_metric(metric_fn, r_true, r_pred_b, r_pids, r_prob_b)
        diffs[b_idx] = score_a - score_b

    alpha = 1.0 - confidence
    lower = float(np.quantile(diffs, alpha / 2.0))
    upper = float(np.quantile(diffs, 1.0 - alpha / 2.0))
    return BootstrapCI(
        estimate=estimate,
        lower=lower,
        upper=upper,
        confidence=confidence,
        n_resamples=n_resamples,
        n_blocks=n_blocks,
        seed=seed,
    )


def aggregate_seeds(values: Sequence[float]) -> dict[str, float | int]:
    """Summarize a metric across multiple random seeds as mean, sample std, and count."""
    arr = np.asarray(values, dtype=np.float64)
    if arr.ndim != 1 or arr.size == 0:
        raise ValueError("values must be a non-empty 1D sequence.")
    std = float(np.std(arr, ddof=1)) if arr.size >= 2 else 0.0
    return {
        "mean": float(np.mean(arr)),
        "std": std,
        "n_seeds": int(arr.size),
    }
