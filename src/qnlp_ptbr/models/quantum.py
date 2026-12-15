"""Quantum DisCoCat (IQPAnsatz + PytorchQuantumModel) training and exact/shot evaluation."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
import random
from typing import Any

import numpy as np
from lambeq import PytorchQuantumModel
from pytket.extensions.qiskit import tk_to_qiskit
from qiskit_aer import AerSimulator
import torch

from qnlp_ptbr.circuits import CircuitConfig, CircuitRecord, compile_sentences
from qnlp_ptbr.dataset.generate import DatasetItem
from qnlp_ptbr.evaluate import (
    balanced_accuracy,
    block_bootstrap_ci,
    compute_metrics,
    compute_metrics_by_family,
    pair_accuracy,
)
from qnlp_ptbr.grammar import Lexicon
from qnlp_ptbr.results import (
    collect_versions,
    get_git_commit,
    is_git_dirty,
    validate_result,
)


@dataclass(frozen=True)
class QuantumTrainConfig:
    """Configuration for IQPAnsatz circuit compilation and PyTorch simulator training."""

    n_qubits_n: int = 1
    n_qubits_s: int = 1
    n_layers: int = 1
    n_single_qubit_params: int = 3
    max_qubits: int = 10
    epochs: int = 40
    lr: float = 0.1
    batch_size: int = 16
    seed: int = 42

    def to_circuit_config(self) -> CircuitConfig:
        return CircuitConfig(
            n_qubits_n=self.n_qubits_n,
            n_qubits_s=self.n_qubits_s,
            n_layers=self.n_layers,
            n_single_qubit_params=self.n_single_qubit_params,
            max_qubits=self.max_qubits,
        )


@dataclass
class TrainedQuantumModel:
    """Trained PytorchQuantumModel along with its config and training history."""

    model: PytorchQuantumModel
    config: QuantumTrainConfig
    train_losses: list[float]
    val_losses: list[float]
    n_params: int
    qubits_by_construction: dict[str, dict[str, int]]
    excluded_train: int
    train_balanced_accuracy: float = 0.0
    final_train_loss: float = 0.0


@dataclass(frozen=True)
class QuantumEvaluation:
    """Prediction and post-selection outputs from evaluating a quantum model."""

    y_true: list[int]
    y_pred: list[int]
    y_prob: list[float]
    par_ids: list[str]
    families: list[str]
    origem: str
    backend: str
    shots: int | None
    post_selection_rate: float
    post_selection_by_family: dict[str, float]
    inconclusive_count: int
    excluded_count: int


def _seed_everything(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def _compile_items(
    items: Sequence[DatasetItem],
    lexicon: Lexicon,
    circuit_cfg: CircuitConfig,
) -> tuple[list[tuple[DatasetItem, CircuitRecord]], int, dict[str, dict[str, int]]]:
    sentences = [item.frase for item in items]
    batch = compile_sentences(sentences, lexicon, circuit_cfg)

    accepted_by_sentence: dict[str, list[CircuitRecord]] = defaultdict(list)
    for rec in batch.accepted:
        accepted_by_sentence[rec.sentence].append(rec)

    paired: list[tuple[DatasetItem, CircuitRecord]] = []
    for item in items:
        recs = accepted_by_sentence.get(item.frase)
        if recs:
            paired.append((item, recs.pop(0)))

    return paired, len(batch.excluded), batch.qubits_by_construction


def _binary_ce_from_probs(probs: torch.Tensor, labels: torch.Tensor) -> torch.Tensor:
    p1 = probs[:, 1].clamp(1e-7, 1.0 - 1e-7)
    return -(labels * torch.log(p1) + (1.0 - labels) * torch.log(1.0 - p1)).mean()


def _model_symbol_map(model: PytorchQuantumModel) -> dict[Any, float]:
    weights = model.weights.detach().cpu().tolist()
    return {sym: float(val) for sym, val in zip(model.symbols, weights, strict=True)}


def _bind_circuit(
    circuit: Any,
    symbol_map: dict[Any, float],
    default_value: float = 0.0,
) -> Any:
    syms = sorted(circuit.free_symbols, key=str)
    if not syms:
        return circuit
    vals = [symbol_map.get(sym, default_value) for sym in syms]
    return circuit.lambdify(*syms)(*vals)


def _exact_survival_rate(bound_circuit: Any) -> float:
    state = np.asarray(bound_circuit.eval(), dtype=complex).reshape(-1)
    rate = float(np.sum(np.abs(state) ** 2))
    return float(min(max(rate, 0.0), 1.0))


def train_quantum_model(
    train_items: Sequence[DatasetItem],
    val_items: Sequence[DatasetItem],
    lexicon: Lexicon,
    config: QuantumTrainConfig | None = None,
    *,
    extra_items_for_symbols: Sequence[DatasetItem] = (),
) -> TrainedQuantumModel:
    """Compile sentences via compile_sentences and train PytorchQuantumModel on CPU."""
    cfg = config or QuantumTrainConfig()
    _seed_everything(cfg.seed)

    circuit_cfg = cfg.to_circuit_config()
    train_pairs, excluded_train, qubits_summary = _compile_items(train_items, lexicon, circuit_cfg)
    if not train_pairs:
        raise ValueError(
            f"Nenhum item de treino coube no orçamento max_qubits={cfg.max_qubits}."
        )

    val_pairs, _, _ = _compile_items(val_items, lexicon, circuit_cfg) if val_items else ([], 0, {})
    extra_pairs, _, _ = (
        _compile_items(extra_items_for_symbols, lexicon, circuit_cfg)
        if extra_items_for_symbols
        else ([], 0, {})
    )

    all_circuits = (
        [rec.circuit for _, rec in train_pairs]
        + [rec.circuit for _, rec in val_pairs]
        + [rec.circuit for _, rec in extra_pairs]
    )

    _seed_everything(cfg.seed)
    model = PytorchQuantumModel.from_diagrams(all_circuits)
    model.initialise_weights()

    optimizer = torch.optim.Adam(model.parameters(), lr=cfg.lr)
    rng = random.Random(cfg.seed)

    train_circuits = [rec.circuit for _, rec in train_pairs]
    train_labels = [float(item.rotulo) for item, _ in train_pairs]
    val_circuits = [rec.circuit for _, rec in val_pairs]
    val_labels = torch.tensor([float(item.rotulo) for item, _ in val_pairs], dtype=torch.float64)

    train_losses: list[float] = []
    val_losses: list[float] = []
    best_val_loss = float("inf")
    best_state: dict[str, torch.Tensor] | None = None

    indices = list(range(len(train_circuits)))
    for _epoch in range(cfg.epochs):
        model.train()
        rng.shuffle(indices)
        epoch_loss = 0.0
        n_batches = 0

        for start in range(0, len(indices), cfg.batch_size):
            batch_idx = indices[start : start + cfg.batch_size]
            batch_circuits = [train_circuits[i] for i in batch_idx]
            batch_y = torch.tensor(
                [train_labels[i] for i in batch_idx], dtype=torch.float64
            )

            optimizer.zero_grad()
            probs = model(batch_circuits)
            loss = _binary_ce_from_probs(probs, batch_y)
            loss.backward()
            optimizer.step()

            epoch_loss += float(loss.detach().item())
            n_batches += 1

        train_losses.append(epoch_loss / max(1, n_batches))

        if val_circuits:
            model.eval()
            with torch.no_grad():
                v_probs = model(val_circuits)
                v_loss = float(_binary_ce_from_probs(v_probs, val_labels).item())
            val_losses.append(v_loss)
            if v_loss < best_val_loss:
                best_val_loss = v_loss
                best_state = {k: v.detach().clone() for k, v in model.state_dict().items()}

    if best_state is not None:
        model.load_state_dict(best_state)

    model.eval()
    with torch.no_grad():
        tr_probs = model(train_circuits)
        tr_y_t = torch.tensor(train_labels, dtype=torch.float64)
        final_tr_loss = float(_binary_ce_from_probs(tr_probs, tr_y_t).item())
        tr_p1 = tr_probs[:, 1].detach().cpu().numpy()
        tr_preds = [1 if float(p) >= 0.5 else 0 for p in tr_p1]
        tr_bacc = balanced_accuracy([int(y) for y in train_labels], tr_preds)

    n_params = sum(p.numel() for p in model.parameters())
    return TrainedQuantumModel(
        model=model,
        config=cfg,
        train_losses=train_losses,
        val_losses=val_losses,
        n_params=int(n_params),
        qubits_by_construction=qubits_summary,
        excluded_train=excluded_train,
        train_balanced_accuracy=float(tr_bacc),
        final_train_loss=final_tr_loss,
    )


def evaluate_quantum_exact(
    trained: TrainedQuantumModel,
    items: Sequence[DatasetItem],
    lexicon: Lexicon,
) -> QuantumEvaluation:
    """Evaluate a trained quantum model on the exact statevector simulator."""
    circuit_cfg = trained.config.to_circuit_config()
    pairs, excluded_count, _ = _compile_items(items, lexicon, circuit_cfg)
    if not pairs:
        raise ValueError(
            f"Nenhum item de avaliação coube no orçamento max_qubits={trained.config.max_qubits}."
        )

    circuits = [rec.circuit for _, rec in pairs]
    symbol_map = _model_symbol_map(trained.model)

    trained.model.eval()
    with torch.no_grad():
        probs_tensor = trained.model(circuits).detach().cpu().numpy()

    y_true: list[int] = []
    y_pred: list[int] = []
    y_prob: list[float] = []
    par_ids: list[str] = []
    families: list[str] = []
    surv_by_family: dict[str, list[float]] = defaultdict(list)
    all_surv: list[float] = []

    for (item, rec), row in zip(pairs, probs_tensor, strict=True):
        p1 = float(np.clip(row[1], 0.0, 1.0))
        y_true.append(int(item.rotulo))
        y_prob.append(p1)
        y_pred.append(1 if p1 >= 0.5 else 0)
        par_ids.append(item.par_id)
        families.append(item.familia)

        bound_c = _bind_circuit(rec.circuit, symbol_map)
        rate = _exact_survival_rate(bound_c)
        all_surv.append(rate)
        surv_by_family[item.familia].append(rate)

    ps_by_family = {
        fam: float(np.mean(vals)) for fam, vals in sorted(surv_by_family.items())
    }
    return QuantumEvaluation(
        y_true=y_true,
        y_pred=y_pred,
        y_prob=y_prob,
        par_ids=par_ids,
        families=families,
        origem="exato",
        backend="lambeq-pytorch-exact",
        shots=None,
        post_selection_rate=float(np.mean(all_surv)),
        post_selection_by_family=ps_by_family,
        inconclusive_count=0,
        excluded_count=excluded_count,
    )


def evaluate_quantum_shots(
    trained: TrainedQuantumModel,
    items: Sequence[DatasetItem],
    lexicon: Lexicon,
    *,
    shots: int = 1024,
    seed: int = 42,
) -> QuantumEvaluation:
    """Evaluate a trained quantum model with finite shots on Qiskit AerSimulator."""
    if type(shots) is not int or shots <= 0:
        raise ValueError(f"shots must be a positive integer, got {shots!r}")

    circuit_cfg = trained.config.to_circuit_config()
    pairs, excluded_count, _ = _compile_items(items, lexicon, circuit_cfg)
    if not pairs:
        raise ValueError(
            f"Nenhum item de avaliação coube no orçamento max_qubits={trained.config.max_qubits}."
        )

    symbol_map = _model_symbol_map(trained.model)
    simulator = AerSimulator(seed_simulator=seed)

    y_true: list[int] = []
    y_pred: list[int] = []
    y_prob: list[float] = []
    par_ids: list[str] = []
    families: list[str] = []
    surv_by_family: dict[str, list[float]] = defaultdict(list)
    all_surv: list[float] = []
    inconclusive = 0

    for idx, (item, rec) in enumerate(pairs):
        bound_c = _bind_circuit(rec.circuit, symbol_map)
        tk_circuit = bound_c.to_tk()
        tk_circuit.measure_all()
        qc = tk_to_qiskit(tk_circuit)

        counts = (
            simulator.run(qc, shots=shots, seed_simulator=seed + idx)
            .result()
            .get_counts()
        )
        n_bits = qc.num_clbits
        post_sel = tk_circuit.post_selection
        open_bits = [b for b in range(n_bits) if b not in post_sel]

        survived = 0
        class_counts = [0, 0]
        for bitstr, cnt in counts.items():
            clean = bitstr.replace(" ", "")
            if all(int(clean[n_bits - 1 - b]) == target for b, target in post_sel.items()):
                survived += cnt
                out_bit = int(clean[n_bits - 1 - open_bits[0]])
                class_counts[out_bit] += cnt

        rate = float(survived / shots)
        all_surv.append(rate)
        surv_by_family[item.familia].append(rate)

        if survived == 0:
            inconclusive += 1
            p1 = 0.5
        else:
            p1 = float(class_counts[1] / survived)

        y_true.append(int(item.rotulo))
        y_prob.append(p1)
        y_pred.append(1 if p1 >= 0.5 else 0)
        par_ids.append(item.par_id)
        families.append(item.familia)

    ps_by_family = {
        fam: float(np.mean(vals)) for fam, vals in sorted(surv_by_family.items())
    }
    return QuantumEvaluation(
        y_true=y_true,
        y_pred=y_pred,
        y_prob=y_prob,
        par_ids=par_ids,
        families=families,
        origem="shots",
        backend="qiskit-aer-shots",
        shots=shots,
        post_selection_rate=float(np.mean(all_surv)),
        post_selection_by_family=ps_by_family,
        inconclusive_count=inconclusive,
        excluded_count=excluded_count,
    )


def build_result_payload(
    evaluation: Any,
    *,
    experiment: str,
    modelo: str,
    split_name: str,
    seed: int,
    bootstrap_resamples: int = 5000,
    bootstrap_confidence: float = 0.95,
    extra_metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Convert a QuantumEvaluation or BaselineEvaluation into a schema-validated result dict."""
    glob = compute_metrics(
        evaluation.y_true,
        evaluation.y_pred,
        y_prob=evaluation.y_prob,
        par_ids=evaluation.par_ids,
    )
    by_family = compute_metrics_by_family(
        evaluation.y_true,
        evaluation.y_pred,
        evaluation.families,
        y_prob=evaluation.y_prob,
        par_ids=evaluation.par_ids,
    )

    ci_bacc = block_bootstrap_ci(
        evaluation.y_true,
        evaluation.y_pred,
        evaluation.par_ids,
        metric_fn=balanced_accuracy,
        n_resamples=bootstrap_resamples,
        confidence=bootstrap_confidence,
        seed=seed,
    )
    ci_pair = block_bootstrap_ci(
        evaluation.y_true,
        evaluation.y_pred,
        evaluation.par_ids,
        metric_fn=pair_accuracy,
        n_resamples=bootstrap_resamples,
        confidence=bootstrap_confidence,
        seed=seed,
    )

    metadata: dict[str, Any] = dict(extra_metadata or {})
    if getattr(evaluation, "train_balanced_accuracy", None) is not None and "train_balanced_accuracy" not in metadata:
        metadata["train_balanced_accuracy"] = float(evaluation.train_balanced_accuracy)
    if getattr(evaluation, "train_loss", None) is not None and "train_loss" not in metadata:
        metadata["train_loss"] = float(evaluation.train_loss)
    if getattr(evaluation, "post_selection_by_family", None):
        metadata["taxa_pos_selecao_por_familia"] = dict(evaluation.post_selection_by_family)
    if getattr(evaluation, "inconclusive_count", 0):
        metadata["inconclusive_count"] = int(evaluation.inconclusive_count)
    if getattr(evaluation, "excluded_count", 0):
        metadata["excluded_count"] = int(evaluation.excluded_count)

    commit = get_git_commit() or "unknown"
    payload: dict[str, Any] = {
        "schema_version": 1,
        "experiment": experiment,
        "modelo": modelo,
        "split": split_name,
        "semente": int(seed),
        "origem": evaluation.origem,
        "backend": evaluation.backend,
        "shots": evaluation.shots,
        "job_id": None,
        "data": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "metricas_globais": {
            "balanced_accuracy": glob["balanced_accuracy"],
            "pair_accuracy": glob["pair_accuracy"],
            "f1_macro": glob["f1_macro"],
            "log_loss": glob["log_loss"],
        },
        "metricas_por_familia": by_family,
        "ic": {
            "balanced_accuracy": ci_bacc.to_dict(),
            "pair_accuracy": ci_pair.to_dict(),
        },
        "taxa_pos_selecao": evaluation.post_selection_rate,
        "n": int(glob["n"]),
        "versoes": collect_versions(),
        "git_commit": commit,
        "git_dirty": is_git_dirty(),
        "metadata": metadata,
    }
    return validate_result(payload)
