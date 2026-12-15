"""Quantum DisCoCat and classical baseline models for Brazilian Portuguese QNLP (research D6)."""

from qnlp_ptbr.models.baselines import (
    BASELINE_NAMES,
    BaselineEvaluation,
    run_baseline,
)
from qnlp_ptbr.models.quantum import (
    QuantumEvaluation,
    QuantumTrainConfig,
    TrainedQuantumModel,
    build_result_payload,
    evaluate_quantum_exact,
    evaluate_quantum_shots,
    train_quantum_model,
)

__all__ = [
    "BASELINE_NAMES",
    "BaselineEvaluation",
    "QuantumEvaluation",
    "QuantumTrainConfig",
    "TrainedQuantumModel",
    "build_result_payload",
    "evaluate_quantum_exact",
    "evaluate_quantum_shots",
    "run_baseline",
    "train_quantum_model",
]
