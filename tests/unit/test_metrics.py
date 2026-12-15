"""Unit tests for classification metrics and block bootstrap by par_id (Q005)."""

from __future__ import annotations

import math

import pytest
from sklearn.metrics import balanced_accuracy_score, f1_score, log_loss

from qnlp_ptbr.evaluate import (
    aggregate_seeds,
    balanced_accuracy,
    binary_log_loss,
    block_bootstrap_ci,
    compute_metrics,
    compute_metrics_by_family,
    f1_macro,
    pair_accuracy,
    paired_bootstrap_diff,
)


def test_metrics_match_hand_calculated_values_and_sklearn() -> None:
    # 6 items across 3 contrastive pairs (4 of class 0, 2 of class 1 -> imbalanced)
    y_true = [0, 0, 0, 0, 1, 1]
    y_pred = [0, 0, 0, 1, 1, 0]
    y_prob = [0.1, 0.2, 0.3, 0.7, 0.8, 0.4]
    par_ids = ["p1", "p2", "p3", "p1", "p2", "p3"]

    # Hand calculations:
    # Class 0: TP=3, FN=1, FP=1 -> recall0 = 3/4 = 0.75, prec0 = 3/4 = 0.75, f1_0 = 0.75
    # Class 1: TP=1, FN=1, FP=1 -> recall1 = 1/2 = 0.50, prec1 = 1/2 = 0.50, f1_1 = 0.50
    expected_bacc = (0.75 + 0.50) / 2.0  # 0.625
    expected_f1 = (0.75 + 0.50) / 2.0  # 0.625
    # Pairs:
    #   p1: (0==0, 0==1) -> False
    #   p2: (0==0, 1==1) -> True
    #   p3: (0==0, 1==0) -> False
    expected_pair_acc = 1.0 / 3.0
    expected_ll = -(
        math.log(0.9)
        + math.log(0.8)
        + math.log(0.7)
        + math.log(0.3)
        + math.log(0.8)
        + math.log(0.4)
    ) / 6.0

    assert balanced_accuracy(y_true, y_pred) == pytest.approx(expected_bacc, abs=1e-12)
    assert balanced_accuracy(y_true, y_pred) == pytest.approx(
        float(balanced_accuracy_score(y_true, y_pred)), abs=1e-12
    )

    assert f1_macro(y_true, y_pred) == pytest.approx(expected_f1, abs=1e-12)
    assert f1_macro(y_true, y_pred) == pytest.approx(
        float(f1_score(y_true, y_pred, average="macro")), abs=1e-12
    )

    assert pair_accuracy(y_true, y_pred, par_ids) == pytest.approx(expected_pair_acc, abs=1e-12)

    assert binary_log_loss(y_true, y_prob) == pytest.approx(expected_ll, abs=1e-12)
    assert binary_log_loss(y_true, y_prob) == pytest.approx(
        float(log_loss(y_true, y_prob, labels=[0, 1])), abs=1e-12
    )


def test_compute_metrics_and_by_family() -> None:
    y_true = [1, 0, 1, 0, 1, 0, 1, 0]
    y_pred = [1, 0, 1, 1, 1, 0, 0, 0]
    y_prob = [0.9, 0.1, 0.8, 0.6, 0.85, 0.15, 0.3, 0.2]
    par_ids = ["svo-1", "svo-1", "svo-2", "svo-2", "neg-1", "neg-1", "neg-2", "neg-2"]
    families = ["svo", "svo", "svo", "svo", "negacao", "negacao", "negacao", "negacao"]

    glob = compute_metrics(y_true, y_pred, y_prob=y_prob, par_ids=par_ids)
    assert glob["n"] == 8
    assert glob["balanced_accuracy"] == pytest.approx(0.75, abs=1e-12)
    assert glob["pair_accuracy"] == pytest.approx(0.5, abs=1e-12)

    by_fam = compute_metrics_by_family(
        y_true, y_pred, families, y_prob=y_prob, par_ids=par_ids
    )
    assert list(by_fam.keys()) == ["negacao", "svo"]
    assert by_fam["svo"]["n"] == 4
    assert by_fam["svo"]["pair_accuracy"] == pytest.approx(0.5, abs=1e-12)
    assert by_fam["negacao"]["n"] == 4
    assert by_fam["negacao"]["pair_accuracy"] == pytest.approx(0.5, abs=1e-12)


def test_sabotaged_prediction_breaks_exact_metric_match() -> None:
    y_true = [1, 0, 1, 0]
    y_pred_clean = [1, 0, 1, 0]
    par_ids = ["p1", "p1", "p2", "p2"]

    assert balanced_accuracy(y_true, y_pred_clean) == 1.0
    assert pair_accuracy(y_true, y_pred_clean, par_ids) == 1.0

    # Flip one prediction -> pair_accuracy drops from 1.0 to 0.5, bacc drops to 0.75
    y_pred_sabotaged = [1, 1, 1, 0]
    assert balanced_accuracy(y_true, y_pred_sabotaged) == pytest.approx(0.75)
    assert pair_accuracy(y_true, y_pred_sabotaged, par_ids) == pytest.approx(0.5)


def test_block_bootstrap_by_par_id_is_reproducible_and_order_invariant() -> None:
    # 8 contrastive pairs (16 items)
    y_true = [1, 0] * 8
    y_pred = [1, 0, 1, 0, 1, 0, 1, 1, 0, 0, 1, 0, 1, 0, 0, 1]
    par_ids = [f"pair-{i // 2:02d}" for i in range(16)]

    ci1 = block_bootstrap_ci(
        y_true, y_pred, par_ids, metric_fn=balanced_accuracy, n_resamples=500, seed=1234
    )
    ci2 = block_bootstrap_ci(
        y_true, y_pred, par_ids, metric_fn=balanced_accuracy, n_resamples=500, seed=1234
    )
    assert ci1 == ci2
    assert ci1.n_blocks == 8
    assert ci1.n_resamples == 500
    assert 0.0 <= ci1.lower <= ci1.estimate <= ci1.upper <= 1.0

    # Permuting input rows must produce the exact same CI (blocks are sorted by par_id)
    perm = list(reversed(range(16)))
    ci_perm = block_bootstrap_ci(
        [y_true[i] for i in perm],
        [y_pred[i] for i in perm],
        [par_ids[i] for i in perm],
        metric_fn=balanced_accuracy,
        n_resamples=500,
        seed=1234,
    )
    assert ci_perm == ci1

    # Also works with pair_accuracy
    ci_pair = block_bootstrap_ci(
        y_true, y_pred, par_ids, metric_fn=pair_accuracy, n_resamples=500, seed=1234
    )
    assert ci_pair.estimate == pytest.approx(pair_accuracy(y_true, y_pred, par_ids))
    assert 0.0 <= ci_pair.lower <= ci_pair.upper <= 1.0


def test_paired_bootstrap_diff_detects_clear_improvement_and_zero_diff() -> None:
    y_true = [1, 0] * 10
    par_ids = [f"p{i // 2:02d}" for i in range(20)]
    y_pred_good = list(y_true)  # 100% accurate
    y_pred_bad = [1, 1] * 10  # 50% balanced accuracy (always predicts 1)

    diff = paired_bootstrap_diff(
        y_true, y_pred_good, y_pred_bad, par_ids, n_resamples=400, seed=7
    )
    diff_repeat = paired_bootstrap_diff(
        y_true, y_pred_good, y_pred_bad, par_ids, n_resamples=400, seed=7
    )
    assert diff == diff_repeat
    assert diff.estimate == pytest.approx(0.5)
    assert diff.lower == pytest.approx(0.5)
    assert diff.upper == pytest.approx(0.5)

    zero_diff = paired_bootstrap_diff(
        y_true, y_pred_good, y_pred_good, par_ids, n_resamples=200, seed=7
    )
    assert zero_diff.estimate == 0.0
    assert zero_diff.lower == 0.0
    assert zero_diff.upper == 0.0


def test_aggregate_seeds_and_validation_errors() -> None:
    agg = aggregate_seeds([0.8, 0.9, 1.0])
    assert agg["mean"] == pytest.approx(0.9)
    assert agg["std"] == pytest.approx(0.1)
    assert agg["n_seeds"] == 3

    with pytest.raises(ValueError, match="Length mismatch"):
        balanced_accuracy([0, 1], [0])
    with pytest.raises(ValueError, match=r"\[0\.0, 1\.0\]"):
        binary_log_loss([0, 1], [0.2, 1.5])
