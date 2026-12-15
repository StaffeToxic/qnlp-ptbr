"""Submit frozen SVO circuits to IBM Quantum Platform or run an offline --dry-run.

Safety and governance (FR-009, FR-012, research.md D8, analysis.md A1):
- The IBM API token is read ONLY from the ``QISKIT_IBM_TOKEN`` environment variable
  and ONLY when ``dry_run=False``. Tokens are never written to disk or logged.
- ``--dry-run`` executes 100% offline using ``SamplerV2`` against a local fake backend
  (default ``FakeManilaV2``), never touches ``QiskitRuntimeService``, never reads
  ``QISKIT_IBM_TOKEN``, and records ``origem="ruidoso"`` (never ``"hardware"``).
- Real IBM QPU submission (``dry_run=False``) is a critical maintainer-only action.
"""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from datetime import datetime, timezone
import os
from pathlib import Path
import sys
from typing import Any

from qiskit.transpiler import generate_preset_pass_manager
from qiskit_ibm_runtime import SamplerV2
from qiskit_ibm_runtime.fake_provider import FakeGuadalupeV2, FakeManilaV2

from qnlp_ptbr.hardware.freeze import HARDWARE_MAX_QUBITS, load_frozen_bundle
from qnlp_ptbr.hardware.noisy import DEFAULT_MIN_VALID_SHOTS, save_hardware_run_artifacts

IBM_TOKEN_ENV_VAR = "QISKIT_IBM_TOKEN"
IBM_CHANNEL = "ibm_quantum_platform"


class MissingIBMTokenError(RuntimeError):
    """Raised when real IBM submission is requested without QISKIT_IBM_TOKEN."""


def _require_ibm_token(env: dict[str, str] | None = None) -> str:
    source = env if env is not None else os.environ
    token = (source.get(IBM_TOKEN_ENV_VAR) or "").strip()
    if not token:
        raise MissingIBMTokenError(
            f"Variavel de ambiente {IBM_TOKEN_ENV_VAR} nao definida. "
            f"Defina {IBM_TOKEN_ENV_VAR} fora do repositorio para enviar circuitos reais a IBM, "
            "ou use --dry-run para validar o fluxo offline com backend falso."
        )
    return token


def _extract_sampler_counts(pub_result: Any) -> dict[str, int]:
    bit_array = pub_result.join_data()
    raw = bit_array.get_counts()
    return {str(k): int(v) for k, v in raw.items()}


def submit_frozen_circuits(
    frozen_dir: str | Path = "hardware/frozen",
    runs_dir: str | Path = "hardware/runs",
    *,
    dry_run: bool = False,
    backend: Any | None = None,
    backend_name: str | None = None,
    shots_override: int | None = None,
    optimization_level: int = 1,
    seed_transpiler: int = 42,
    run_id: str | None = None,
    min_valid_shots: int = DEFAULT_MIN_VALID_SHOTS,
    bootstrap_resamples: int = 5000,
    bootstrap_confidence: float = 0.95,
    env: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Run frozen circuits via SamplerV2 (offline fake backend in dry-run, IBM QPU otherwise)."""
    frozen_path = Path(frozen_dir)
    manifest, loaded_pairs = load_frozen_bundle(frozen_path)
    shots = int(shots_override if shots_override is not None else manifest["shots"])
    if shots <= 0:
        raise ValueError(f"shots must be positive, got {shots!r}")

    entries = [entry for entry, _ in loaded_pairs]
    circuits = [qc for _, qc in loaded_pairs]

    if dry_run:
        if backend is not None:
            target_backend = backend
        elif int(manifest.get("max_qubits", HARDWARE_MAX_QUBITS)) > 5:
            target_backend = FakeGuadalupeV2()
        else:
            target_backend = FakeManilaV2()
        pass_manager = generate_preset_pass_manager(
            target=target_backend.target,
            optimization_level=optimization_level,
            seed_transpiler=seed_transpiler,
        )
        transpiled = [pass_manager.run(qc) for qc in circuits]

        sampler = SamplerV2(mode=target_backend)
        job = sampler.run(transpiled, shots=shots)
        result = job.result()
        raw_counts_list = [_extract_sampler_counts(result[i]) for i in range(len(transpiled))]

        effective_run_id = run_id or datetime.now(timezone.utc).strftime("%Y-%m-%d-dryrun")
        dev_name = getattr(target_backend, "name", type(target_backend).__name__)
        return save_hardware_run_artifacts(
            run_dir=Path(runs_dir) / effective_run_id,
            run_id=effective_run_id,
            manifest=manifest,
            frozen_dir=frozen_path,
            entries=entries,
            transpiled_circuits=transpiled,
            raw_counts_list=raw_counts_list,
            origem="ruidoso",
            backend_name=f"dry_run:{dev_name}",
            job_id=f"dry-run-{job.job_id()}",
            shots=shots,
            seed=int(manifest.get("seed", seed_transpiler)),
            optimization_level=optimization_level,
            seed_transpiler=seed_transpiler,
            seed_simulator=None,
            min_valid_shots=min_valid_shots,
            bootstrap_resamples=bootstrap_resamples,
            bootstrap_confidence=bootstrap_confidence,
            modelo="quantum_dry_run",
            extra_metadata={
                "dry_run": True,
                "simulated_device": dev_name,
                "sc005_hardware_status": (
                    "Dry-run executed offline with SamplerV2 against a fake backend; "
                    "no job submitted to IBM Quantum."
                ),
            },
        )

    # Real IBM hardware submission path (requires explicit maintainer execution + token).
    token = _require_ibm_token(env=env)
    from qiskit_ibm_runtime import QiskitRuntimeService

    service = QiskitRuntimeService(channel=IBM_CHANNEL, token=token)
    if backend_name:
        target_backend = service.backend(backend_name)
    else:
        target_backend = service.least_busy(
            operational=True,
            simulator=False,
            min_num_qubits=int(manifest.get("max_qubits", HARDWARE_MAX_QUBITS)),
        )

    pass_manager = generate_preset_pass_manager(
        target=target_backend.target,
        optimization_level=optimization_level,
        seed_transpiler=seed_transpiler,
    )
    transpiled = [pass_manager.run(qc) for qc in circuits]

    sampler = SamplerV2(mode=target_backend)
    job = sampler.run(transpiled, shots=shots)
    job_id = str(job.job_id())
    result = job.result()
    raw_counts_list = [_extract_sampler_counts(result[i]) for i in range(len(transpiled))]

    effective_run_id = run_id or datetime.now(timezone.utc).strftime("%Y-%m-%d-hardware")
    real_backend_name = str(getattr(target_backend, "name", backend_name or "ibm_qpu"))

    return save_hardware_run_artifacts(
        run_dir=Path(runs_dir) / effective_run_id,
        run_id=effective_run_id,
        manifest=manifest,
        frozen_dir=frozen_path,
        entries=entries,
        transpiled_circuits=transpiled,
        raw_counts_list=raw_counts_list,
        origem="hardware",
        backend_name=real_backend_name,
        job_id=job_id,
        shots=shots,
        seed=int(manifest.get("seed", seed_transpiler)),
        optimization_level=optimization_level,
        seed_transpiler=seed_transpiler,
        seed_simulator=None,
        min_valid_shots=min_valid_shots,
        bootstrap_resamples=bootstrap_resamples,
        bootstrap_confidence=bootstrap_confidence,
        modelo="quantum_hardware",
        extra_metadata={
            "dry_run": False,
            "channel": IBM_CHANNEL,
        },
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m qnlp_ptbr.hardware.submit_ibm",
        description=(
            "Submit frozen SVO circuits to IBM Quantum Platform (requires QISKIT_IBM_TOKEN) "
            "or run an offline --dry-run against a fake backend."
        ),
    )
    parser.add_argument(
        "--frozen-dir",
        default="hardware/frozen",
        help="Directory containing frozen manifest.json and QPY circuits.",
    )
    parser.add_argument(
        "--runs-dir",
        default="hardware/runs",
        help="Directory where run artifacts will be stored.",
    )
    parser.add_argument(
        "--backend",
        default=None,
        help="Optional IBM backend name (ignored in --dry-run, which uses FakeManilaV2).",
    )
    parser.add_argument(
        "--shots",
        type=int,
        default=None,
        help="Override shot count from manifest.json.",
    )
    parser.add_argument(
        "--optimization-level",
        type=int,
        default=1,
        choices=(0, 1, 2, 3),
        help="Qiskit transpiler optimization level (default: 1).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Transpiler seed (default: 42).",
    )
    parser.add_argument(
        "--run-id",
        default=None,
        help="Optional explicit run identifier under runs-dir.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run offline with SamplerV2 against FakeManilaV2 without contacting IBM.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    args = build_parser().parse_args(argv)
    try:
        summary = submit_frozen_circuits(
            frozen_dir=args.frozen_dir,
            runs_dir=args.runs_dir,
            dry_run=bool(args.dry_run),
            backend_name=args.backend,
            shots_override=args.shots,
            optimization_level=args.optimization_level,
            seed_transpiler=args.seed,
            run_id=args.run_id,
        )
    except MissingIBMTokenError as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"Erro ao executar submit_ibm: {exc}", file=sys.stderr)
        return 1

    res = summary["result"]
    print(
        f"[submit_ibm | origem={res['origem']} | backend={res['backend']} | "
        f"job_id={res['job_id']}] bacc={res['metricas_globais']['balanced_accuracy']:.3f} "
        f"ps={res['taxa_pos_selecao']:.3f} -> {summary['run_dir']}"
    )
    by_fam = res.get("metadata", {}).get("detalhes_por_familia")
    if isinstance(by_fam, dict) and len(by_fam) > 1:
        for fam_name, fdata in by_fam.items():
            ci_b = fdata["ic"]["balanced_accuracy"]
            print(
                f"  [fam={fam_name} | q={fdata['n_qubits']} | n={fdata['n']}] "
                f"bacc={fdata['balanced_accuracy']:.3f} "
                f"[{ci_b['lower']:.3f}, {ci_b['upper']:.3f}] "
                f"ps={fdata['taxa_pos_selecao']:.3f} "
                f"inconc={fdata['inconclusive_count']}"
            )
    by_part = res.get("metadata", {}).get("metricas_por_particao")
    if isinstance(by_part, dict):
        for part_name, pdata in by_part.items():
            ci_b = pdata["ic"]["balanced_accuracy"]
            ci_p = pdata["ic"]["pair_accuracy"]
            print(
                f"  [{part_name} | n={pdata['n']} | pairs={pdata['n_pairs']}] "
                f"bacc={pdata['balanced_accuracy']:.3f} "
                f"[{ci_b['lower']:.3f}, {ci_b['upper']:.3f}] "
                f"pair={pdata['pair_accuracy']:.3f} "
                f"[{ci_p['lower']:.3f}, {ci_p['upper']:.3f}] "
                f"ps={pdata['taxa_pos_selecao']:.3f} "
                f"inconc={pdata['inconclusive_count']}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
