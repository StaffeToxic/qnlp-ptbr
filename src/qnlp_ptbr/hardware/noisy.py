"""Offline noisy simulator execution over frozen SVO hardware circuits.

Implements plan.md Decision 5, research.md D8, FR-009, FR-010, and SC-005:
- Verifies and loads the frozen bundle (QPY + SHA-256 manifest) before execution.
- Transpiles each circuit to the target backend ISA via ``generate_preset_pass_manager``.
- Executes on ``AerSimulator.from_backend(backend)`` (default: ``FakeManilaV2``).
- Applies explicit post-selection filtering and records raw counts, transpiled QPYs,
  denominators, post-selection rates, and a schema-validated ``result.json`` under
  ``hardware/runs/<run_id>/``.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any

import numpy as np
from qiskit import QuantumCircuit, qpy
from qiskit.transpiler import generate_preset_pass_manager
from qiskit_aer import AerSimulator
from qiskit_ibm_runtime.fake_provider import FakeGuadalupeV2, FakeManilaV2

from qnlp_ptbr.evaluate import (
    balanced_accuracy,
    block_bootstrap_ci,
    compute_metrics,
    compute_metrics_by_family,
    pair_accuracy,
)
from qnlp_ptbr.hardware.freeze import (
    is_manifest_committed,
    load_frozen_bundle,
    sha256_file,
)
from qnlp_ptbr.results import (
    collect_versions,
    get_git_commit,
    is_git_dirty,
    validate_result,
    write_result,
)

DEFAULT_MIN_VALID_SHOTS = 100
DEFAULT_SC005_NOISY_REASON = (
    "Real IBM QPU submission requires explicit maintainer approval and QISKIT_IBM_TOKEN "
    "(research.md D8 / analysis.md A1); offline noisy simulation published per SC-005."
)


def evaluate_postselected_counts(
    counts: Mapping[str, int],
    *,
    n_clbits: int,
    post_selection: Mapping[int | str, int],
    open_bits: Sequence[int],
    shots: int,
    min_valid_shots: int = DEFAULT_MIN_VALID_SHOTS,
) -> dict[str, Any]:
    """Filter raw measurement counts by post-selection and compute class probabilities."""
    if type(shots) is not int or shots <= 0:
        raise ValueError(f"shots must be a positive integer, got {shots!r}")
    if len(open_bits) != 1:
        raise ValueError(f"Expected exactly 1 open output bit, got {list(open_bits)!r}")

    ps_map = {int(bit): int(target) for bit, target in post_selection.items()}
    out_bit_idx = int(open_bits[0])

    valid_shots = 0
    class_counts = [0, 0]
    total_counts = 0

    for bitstr, cnt in counts.items():
        c_int = int(cnt)
        total_counts += c_int
        clean = bitstr.replace(" ", "")
        if len(clean) < n_clbits:
            clean = clean.zfill(n_clbits)
        if all(int(clean[n_clbits - 1 - b]) == target for b, target in ps_map.items()):
            valid_shots += c_int
            out_val = int(clean[n_clbits - 1 - out_bit_idx])
            class_counts[out_val] += c_int

    denom = shots if shots > 0 else max(1, total_counts)
    rate = float(min(max(valid_shots / denom, 0.0), 1.0))

    if valid_shots == 0:
        p1 = 0.5
        inconclusive = True
    else:
        p1 = float(class_counts[1] / valid_shots)
        inconclusive = valid_shots < min_valid_shots

    return {
        "shots": int(shots),
        "total_counts": int(total_counts),
        "n_postselected_bits": len(ps_map),
        "post_selection": {str(k): int(v) for k, v in sorted(ps_map.items())},
        "open_bits": [out_bit_idx],
        "valid_shots": int(valid_shots),
        "post_selection_rate": rate,
        "class_counts": {"0": int(class_counts[0]), "1": int(class_counts[1])},
        "p1": p1,
        "predicted_label": 1 if p1 >= 0.5 else 0,
        "inconclusive": bool(inconclusive),
        "min_valid_shots": int(min_valid_shots),
    }


def save_hardware_run_artifacts(
    *,
    run_dir: Path,
    run_id: str,
    manifest: Mapping[str, Any],
    frozen_dir: Path,
    entries: Sequence[Mapping[str, Any]],
    transpiled_circuits: Sequence[QuantumCircuit],
    raw_counts_list: Sequence[Mapping[str, int]],
    origem: str,
    backend_name: str,
    job_id: str | None,
    shots: int,
    seed: int,
    optimization_level: int,
    seed_transpiler: int | None,
    seed_simulator: int | None,
    min_valid_shots: int,
    bootstrap_resamples: int,
    bootstrap_confidence: float,
    executed_at: str | None = None,
    modelo: str = "quantum_noisy",
    extra_metadata: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Persist transpiled QPYs, raw counts, run metadata, and validated result.json."""
    run_dir.mkdir(parents=True, exist_ok=True)
    transpiled_dir = run_dir / "transpiled"
    transpiled_dir.mkdir(parents=True, exist_ok=True)

    timestamp = executed_at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    manifest_path = frozen_dir / "manifest.json"
    manifest_sha = sha256_file(manifest_path) if manifest_path.exists() else None
    committed, frozen_commit = is_manifest_committed(frozen_dir)

    transpiled_records: list[dict[str, Any]] = []
    item_records: list[dict[str, Any]] = []

    y_true: list[int] = []
    y_pred: list[int] = []
    y_prob: list[float] = []
    par_ids: list[str] = []
    families: list[str] = []
    surv_by_family: dict[str, list[float]] = defaultdict(list)
    surv_by_item: dict[str, dict[str, Any]] = {}
    all_surv: list[float] = []
    inconclusive_count = 0
    partition_buckets: dict[str, list[int]] = defaultdict(list)
    family_buckets: dict[str, list[int]] = defaultdict(list)
    family_qubits: dict[str, set[int]] = defaultdict(set)

    for entry, tqc, raw_counts in zip(
        entries, transpiled_circuits, raw_counts_list, strict=True
    ):
        item_id = str(entry["item_id"])
        t_rel = f"transpiled/{item_id}.qpy"
        t_file = run_dir / t_rel
        with t_file.open("wb") as fh:
            qpy.dump(tqc, fh)
        t_sha = sha256_file(t_file)

        transpiled_records.append(
            {
                "item_id": item_id,
                "qpy_path": t_rel,
                "qpy_sha256": t_sha,
                "num_qubits": int(tqc.num_qubits),
                "depth": int(tqc.depth()),
                "size": int(tqc.size()),
                "count_ops": {str(k): int(v) for k, v in sorted(tqc.count_ops().items())},
            }
        )

        counts_sorted = {str(k): int(v) for k, v in sorted(raw_counts.items())}
        ps_eval = evaluate_postselected_counts(
            counts_sorted,
            n_clbits=int(entry["n_clbits"]),
            post_selection=entry["post_selection"],
            open_bits=entry["open_bits"],
            shots=shots,
            min_valid_shots=min_valid_shots,
        )

        if ps_eval["inconclusive"]:
            inconclusive_count += 1

        idx = len(y_true)
        y_true.append(int(entry["rotulo"]))
        y_pred.append(int(ps_eval["predicted_label"]))
        y_prob.append(float(ps_eval["p1"]))
        par_ids.append(str(entry["par_id"]))
        fam_name = str(entry["familia"])
        families.append(fam_name)
        family_buckets[fam_name].append(idx)
        if "n_qubits" in entry:
            family_qubits[fam_name].add(int(entry["n_qubits"]))
        all_surv.append(float(ps_eval["post_selection_rate"]))
        surv_by_family[fam_name].append(float(ps_eval["post_selection_rate"]))
        surv_entry: dict[str, Any] = {
            "valid_shots": ps_eval["valid_shots"],
            "shots": ps_eval["shots"],
            "post_selection_rate": ps_eval["post_selection_rate"],
            "p1": ps_eval["p1"],
            "inconclusive": ps_eval["inconclusive"],
        }
        item_record: dict[str, Any] = {
            "item_id": item_id,
            "par_id": str(entry["par_id"]),
            "frase": str(entry["frase"]),
            "familia": str(entry["familia"]),
            "rotulo": int(entry["rotulo"]),
            "raw_counts": counts_sorted,
            "post_selection_summary": ps_eval,
        }
        if "particao" in entry and entry["particao"] is not None:
            part_name = str(entry["particao"])
            partition_buckets[part_name].append(idx)
            surv_entry["particao"] = part_name
            item_record["particao"] = part_name

        surv_by_item[item_id] = surv_entry
        item_records.append(item_record)

    glob = compute_metrics(y_true, y_pred, y_prob=y_prob, par_ids=par_ids)
    by_family = compute_metrics_by_family(
        y_true, y_pred, families, y_prob=y_prob, par_ids=par_ids
    )
    ci_bacc = block_bootstrap_ci(
        y_true,
        y_pred,
        par_ids,
        metric_fn=balanced_accuracy,
        n_resamples=bootstrap_resamples,
        confidence=bootstrap_confidence,
        seed=seed,
    )
    ci_pair = block_bootstrap_ci(
        y_true,
        y_pred,
        par_ids,
        metric_fn=pair_accuracy,
        n_resamples=bootstrap_resamples,
        confidence=bootstrap_confidence,
        seed=seed,
    )

    ps_by_family = {
        fam: float(np.mean(vals)) for fam, vals in sorted(surv_by_family.items())
    }
    mean_ps_rate = float(np.mean(all_surv))

    details_by_family: dict[str, dict[str, Any]] = {}
    for fam_name in sorted(family_buckets):
        idxs = family_buckets[fam_name]
        f_y_true = [y_true[i] for i in idxs]
        f_y_pred = [y_pred[i] for i in idxs]
        f_y_prob = [y_prob[i] for i in idxs]
        f_par_ids = [par_ids[i] for i in idxs]
        f_surv = [all_surv[i] for i in idxs]
        f_inconclusive = sum(
            1 for i in idxs if item_records[i]["post_selection_summary"]["inconclusive"]
        )
        f_glob = compute_metrics(f_y_true, f_y_pred, y_prob=f_y_prob, par_ids=f_par_ids)
        f_ci_bacc = block_bootstrap_ci(
            f_y_true,
            f_y_pred,
            f_par_ids,
            metric_fn=balanced_accuracy,
            n_resamples=bootstrap_resamples,
            confidence=bootstrap_confidence,
            seed=seed,
        )
        f_ci_pair = block_bootstrap_ci(
            f_y_true,
            f_y_pred,
            f_par_ids,
            metric_fn=pair_accuracy,
            n_resamples=bootstrap_resamples,
            confidence=bootstrap_confidence,
            seed=seed,
        )
        q_vals = sorted(family_qubits.get(fam_name, set()))
        details_by_family[fam_name] = {
            "n": int(f_glob["n"]),
            "n_pairs": len(set(f_par_ids)),
            "n_qubits": q_vals[0] if len(q_vals) == 1 else q_vals,
            "balanced_accuracy": f_glob["balanced_accuracy"],
            "pair_accuracy": f_glob["pair_accuracy"],
            "f1_macro": f_glob["f1_macro"],
            "log_loss": f_glob["log_loss"],
            "taxa_pos_selecao": float(np.mean(f_surv)),
            "inconclusive_count": int(f_inconclusive),
            "ic": {
                "balanced_accuracy": f_ci_bacc.to_dict(),
                "pair_accuracy": f_ci_pair.to_dict(),
            },
        }

    metrics_by_partition: dict[str, dict[str, Any]] = {}
    if partition_buckets:
        canonical_order = [p for p in ("train", "val", "test") if p in partition_buckets]
        extra_parts = sorted(p for p in partition_buckets if p not in canonical_order)
        for part_name in [*canonical_order, *extra_parts]:
            idxs = partition_buckets[part_name]
            p_y_true = [y_true[i] for i in idxs]
            p_y_pred = [y_pred[i] for i in idxs]
            p_y_prob = [y_prob[i] for i in idxs]
            p_par_ids = [par_ids[i] for i in idxs]
            p_surv = [all_surv[i] for i in idxs]
            p_inconclusive = sum(
                1 for i in idxs if item_records[i]["post_selection_summary"]["inconclusive"]
            )
            p_glob = compute_metrics(p_y_true, p_y_pred, y_prob=p_y_prob, par_ids=p_par_ids)
            p_ci_bacc = block_bootstrap_ci(
                p_y_true,
                p_y_pred,
                p_par_ids,
                metric_fn=balanced_accuracy,
                n_resamples=bootstrap_resamples,
                confidence=bootstrap_confidence,
                seed=seed,
            )
            p_ci_pair = block_bootstrap_ci(
                p_y_true,
                p_y_pred,
                p_par_ids,
                metric_fn=pair_accuracy,
                n_resamples=bootstrap_resamples,
                confidence=bootstrap_confidence,
                seed=seed,
            )
            metrics_by_partition[part_name] = {
                "n": int(p_glob["n"]),
                "n_pairs": len(set(p_par_ids)),
                "balanced_accuracy": p_glob["balanced_accuracy"],
                "pair_accuracy": p_glob["pair_accuracy"],
                "f1_macro": p_glob["f1_macro"],
                "log_loss": p_glob["log_loss"],
                "taxa_pos_selecao": float(np.mean(p_surv)),
                "inconclusive_count": int(p_inconclusive),
                "ic": {
                    "balanced_accuracy": p_ci_bacc.to_dict(),
                    "pair_accuracy": p_ci_pair.to_dict(),
                },
            }

    metadata: dict[str, Any] = {
        "run_id": run_id,
        "frozen_manifest_sha256": manifest_sha,
        "frozen_manifest_commit": frozen_commit,
        "frozen_manifest_committed": committed,
        "frozen_at": manifest.get("frozen_at"),
        "n_circuits": len(entries),
        "transpiler_optimization_level": int(optimization_level),
        "min_valid_shots": int(min_valid_shots),
        "inconclusive_count": int(inconclusive_count),
        "taxa_pos_selecao_por_familia": ps_by_family,
        "taxa_pos_selecao_por_item": surv_by_item,
        "detalhes_por_familia": details_by_family,
    }
    if metrics_by_partition:
        metadata["metricas_por_particao"] = metrics_by_partition
    if extra_metadata:
        metadata.update(dict(extra_metadata))

    result_payload: dict[str, Any] = {
        "schema_version": 1,
        "experiment": str(manifest.get("experiment", "hardware_svo")),
        "modelo": modelo,
        "split": str(manifest.get("split", "standard")),
        "semente": int(seed),
        "origem": origem,
        "backend": backend_name,
        "shots": int(shots),
        "job_id": job_id,
        "data": timestamp,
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
        "taxa_pos_selecao": mean_ps_rate,
        "n": int(glob["n"]),
        "versoes": collect_versions(),
        "git_commit": get_git_commit() or "unknown",
        "git_dirty": is_git_dirty(),
        "metadata": metadata,
    }
    validated_result = validate_result(result_payload)

    raw_counts_path = run_dir / "raw_counts.json"
    with raw_counts_path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(
            json.dumps(
                {
                    "run_id": run_id,
                    "origem": origem,
                    "backend": backend_name,
                    "job_id": job_id,
                    "executed_at": timestamp,
                    "shots": int(shots),
                    "items": item_records,
                },
                indent=2,
                sort_keys=True,
                ensure_ascii=False,
            )
            + "\n"
        )

    run_metadata_path = run_dir / "run_metadata.json"
    with run_metadata_path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(
            json.dumps(
                {
                    "run_id": run_id,
                    "origem": origem,
                    "backend": backend_name,
                    "job_id": job_id,
                    "executed_at": timestamp,
                    "shots": int(shots),
                    "seed_transpiler": seed_transpiler,
                    "seed_simulator": seed_simulator,
                    "transpiler_optimization_level": int(optimization_level),
                    "frozen_manifest_sha256": manifest_sha,
                    "frozen_manifest_commit": frozen_commit,
                    "frozen_manifest_committed": committed,
                    "frozen_at": manifest.get("frozen_at"),
                    "transpiled_circuits": transpiled_records,
                    "versoes": collect_versions(),
                    "extra_metadata": dict(extra_metadata or {}),
                },
                indent=2,
                sort_keys=True,
                ensure_ascii=False,
            )
            + "\n"
        )

    result_file = write_result(validated_result, run_dir / "result.json")

    return {
        "run_dir": run_dir,
        "raw_counts_path": raw_counts_path,
        "run_metadata_path": run_metadata_path,
        "result_path": result_file,
        "transpiled_dir": transpiled_dir,
        "result": validated_result,
    }


def run_noisy_simulation(
    frozen_dir: str | Path = "hardware/frozen",
    runs_dir: str | Path = "hardware/runs",
    *,
    backend: Any | None = None,
    run_id: str | None = None,
    shots_override: int | None = None,
    optimization_level: int = 1,
    seed_transpiler: int = 42,
    seed_simulator: int = 42,
    min_valid_shots: int = DEFAULT_MIN_VALID_SHOTS,
    bootstrap_resamples: int = 5000,
    bootstrap_confidence: float = 0.95,
    sc005_reason: str | None = None,
) -> dict[str, Any]:
    """Execute frozen SVO circuits on an offline noisy AerSimulator backend."""
    frozen_path = Path(frozen_dir)
    manifest, loaded_pairs = load_frozen_bundle(frozen_path)

    shots = int(shots_override if shots_override is not None else manifest["shots"])
    if shots <= 0:
        raise ValueError(f"shots must be positive, got {shots!r}")

    if backend is not None:
        target_backend = backend
    elif int(manifest.get("max_qubits", 3)) > 5:
        target_backend = FakeGuadalupeV2()
    else:
        target_backend = FakeManilaV2()
    backend_label = f"aer_noisy:{getattr(target_backend, 'name', type(target_backend).__name__)}"

    pass_manager = generate_preset_pass_manager(
        target=target_backend.target,
        optimization_level=optimization_level,
        seed_transpiler=seed_transpiler,
    )
    entries = [entry for entry, _ in loaded_pairs]
    transpiled = [pass_manager.run(qc) for _, qc in loaded_pairs]

    simulator = AerSimulator.from_backend(target_backend)
    raw_counts_list: list[dict[str, int]] = []
    for idx, tqc in enumerate(transpiled):
        counts = (
            simulator.run(tqc, shots=shots, seed_simulator=seed_simulator + idx)
            .result()
            .get_counts()
        )
        raw_counts_list.append({str(k): int(v) for k, v in counts.items()})

    effective_run_id = run_id or datetime.now(timezone.utc).strftime("%Y-%m-%d-noisy")
    out_run_dir = Path(runs_dir) / effective_run_id
    job_id = f"local-noisy-{effective_run_id}"

    return save_hardware_run_artifacts(
        run_dir=out_run_dir,
        run_id=effective_run_id,
        manifest=manifest,
        frozen_dir=frozen_path,
        entries=entries,
        transpiled_circuits=transpiled,
        raw_counts_list=raw_counts_list,
        origem="ruidoso",
        backend_name=backend_label,
        job_id=job_id,
        shots=shots,
        seed=int(manifest.get("seed", seed_simulator)),
        optimization_level=optimization_level,
        seed_transpiler=seed_transpiler,
        seed_simulator=seed_simulator,
        min_valid_shots=min_valid_shots,
        bootstrap_resamples=bootstrap_resamples,
        bootstrap_confidence=bootstrap_confidence,
        modelo="quantum_noisy",
        extra_metadata={
            "sc005_hardware_status": sc005_reason or DEFAULT_SC005_NOISY_REASON,
            "simulated_device": getattr(target_backend, "name", type(target_backend).__name__),
        },
    )
