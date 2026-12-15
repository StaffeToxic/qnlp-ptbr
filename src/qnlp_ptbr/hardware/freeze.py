"""Freeze shallow SVO circuits (<= 3 qubits) into QPY + manifest before execution.

Implements plan.md Decision 5, research.md D3a & D8, and FR-009:
- Only SVO circuits up to 3 qubits are eligible for hardware demonstration.
- 4 to 8 circuits are selected deterministically before seeing hardware/noisy results.
- Each bound Qiskit circuit is serialized to QPY with a SHA-256 checksum recorded
  in ``manifest.json`` alongside post-selection metadata and trained parameters.
- ``manifest.json`` MUST be committed to git before any noisy or real hardware run.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import random
import subprocess
from typing import TYPE_CHECKING, Any

from qiskit import QuantumCircuit, qpy

from qnlp_ptbr.results import collect_versions, get_git_commit, is_git_dirty

if TYPE_CHECKING:
    from qnlp_ptbr.dataset.generate import DatasetItem
    from qnlp_ptbr.grammar import Lexicon
    from qnlp_ptbr.models.quantum import TrainedQuantumModel

FREEZE_SCHEMA_VERSION = 1
HARDWARE_ALLOWED_FAMILIES = frozenset({"svo"})
HARDWARE_V3_ALLOWED_FAMILIES = frozenset(
    {"adjetivo", "locativo", "negacao", "adjetivo+negacao", "locativo+negacao"}
)
HARDWARE_EXTENDED_ALLOWED_FAMILIES = (
    HARDWARE_ALLOWED_FAMILIES | HARDWARE_V3_ALLOWED_FAMILIES
)
HARDWARE_MAX_QUBITS = 3
HARDWARE_EXTENDED_MAX_QUBITS = 9
HARDWARE_MIN_CIRCUITS = 4
HARDWARE_MAX_CIRCUITS = 8
HARDWARE_V3_MAX_CIRCUITS = 100
VALID_PARTITIONS = frozenset({"train", "val", "test"})


class HardwareFreezeError(ValueError):
    """Raised when circuit selection or freezing violates hardware constraints."""


class ManifestIntegrityError(ValueError):
    """Raised when a frozen hardware bundle fails schema or SHA-256 verification."""


def sha256_file(path: str | Path) -> str:
    """Compute the SHA-256 hex digest of a file."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def select_hardware_items(
    items: Sequence[DatasetItem],
    *,
    max_circuits: int = HARDWARE_MAX_CIRCUITS,
    min_circuits: int = HARDWARE_MIN_CIRCUITS,
    allowed_families: frozenset[str] = HARDWARE_ALLOWED_FAMILIES,
) -> list[DatasetItem]:
    """Deterministically select complete SVO minimal pairs before any execution.

    Pairs are ordered by ``par_id`` then ``id`` so selection depends solely on
    the split and dataset metadata, never on model predictions or hardware results.
    """
    if not (HARDWARE_MIN_CIRCUITS <= min_circuits <= max_circuits <= HARDWARE_MAX_CIRCUITS):
        raise HardwareFreezeError(
            f"Hardware circuit count bounds must satisfy "
            f"{HARDWARE_MIN_CIRCUITS} <= min ({min_circuits}) <= max ({max_circuits}) "
            f"<= {HARDWARE_MAX_CIRCUITS}."
        )
    if not allowed_families or not allowed_families.issubset(HARDWARE_ALLOWED_FAMILIES):
        raise HardwareFreezeError(
            f"Hardware circuits are restricted to {sorted(HARDWARE_ALLOWED_FAMILIES)}, "
            f"got {sorted(allowed_families)}."
        )

    by_pair: dict[str, list[DatasetItem]] = defaultdict(list)
    for item in items:
        if item.familia in allowed_families:
            by_pair[item.par_id].append(item)

    selected: list[DatasetItem] = []
    for par_id in sorted(by_pair.keys()):
        pair_items = sorted(by_pair[par_id], key=lambda it: it.id)
        if len(pair_items) != 2:
            continue
        if len(selected) + len(pair_items) > max_circuits:
            break
        selected.extend(pair_items)

    if len(selected) < min_circuits:
        raise HardwareFreezeError(
            f"Only {len(selected)} eligible items found in families "
            f"{sorted(allowed_families)}; at least {min_circuits} are required."
        )
    return selected


def select_hardware_v3_items(
    items: Sequence[DatasetItem],
    partition_by_item_id: Mapping[str, str],
    *,
    allowed_families: frozenset[str] = HARDWARE_V3_ALLOWED_FAMILIES,
    max_circuits: int = HARDWARE_V3_MAX_CIRCUITS,
    sampling_seed: int = 42,
) -> list[DatasetItem]:
    """Deterministically sample complete minimal pairs per family for Q009c.

    Preserves complete minimal pairs and stratifies across partitions (preferring
    all test pairs first, then balanced train/val pairs) using a fixed RNG seed.
    """
    if not allowed_families or not allowed_families.issubset(HARDWARE_EXTENDED_ALLOWED_FAMILIES):
        raise HardwareFreezeError(
            f"Unsupported hardware v3 families: {sorted(allowed_families)} "
            f"(allowed: {sorted(HARDWARE_EXTENDED_ALLOWED_FAMILIES)})."
        )
    if type(max_circuits) is not int or max_circuits < HARDWARE_MIN_CIRCUITS:
        raise HardwareFreezeError(f"max_circuits must be >= {HARDWARE_MIN_CIRCUITS}, got {max_circuits!r}")

    fams = sorted(allowed_families)
    max_pairs_total = max_circuits // 2
    base_pairs_per_fam = max_pairs_total // len(fams)
    remainder = max_pairs_total % len(fams)

    rng = random.Random(sampling_seed)
    selected: list[DatasetItem] = []

    for fam_idx, fam in enumerate(fams):
        target_pairs = base_pairs_per_fam + (1 if fam_idx < remainder else 0)
        by_pair: dict[str, list[DatasetItem]] = defaultdict(list)
        for item in items:
            if item.familia == fam:
                by_pair[item.par_id].append(item)

        pairs_by_part: dict[str, list[str]] = defaultdict(list)
        for pid in sorted(by_pair):
            pair_items = sorted(by_pair[pid], key=lambda it: it.id)
            if len(pair_items) != 2:
                continue
            parts = {partition_by_item_id.get(it.id) for it in pair_items}
            if len(parts) != 1 or not parts.issubset(VALID_PARTITIONS):
                raise HardwareFreezeError(
                    f"Pair '{pid}' has invalid or mixed partitions: {parts}."
                )
            pairs_by_part[next(iter(parts))].append(pid)

        # Deterministic shuffle within each partition using fixed seed.
        for part in ("test", "train", "val"):
            rng.shuffle(pairs_by_part[part])

        chosen_pids: list[str] = []
        # Take all test pairs first (up to target_pairs), then split remainder across train/val.
        take_test = min(len(pairs_by_part["test"]), target_pairs)
        chosen_pids.extend(pairs_by_part["test"][:take_test])
        rem = target_pairs - len(chosen_pids)

        if rem > 0:
            # Aim for 2/3 train, 1/3 val of remaining budget (e.g., 4 train + 2 val when rem=6).
            want_val = min(len(pairs_by_part["val"]), max(1, rem // 3))
            want_train = min(len(pairs_by_part["train"]), rem - want_val)
            chosen_pids.extend(pairs_by_part["train"][:want_train])
            chosen_pids.extend(pairs_by_part["val"][:want_val])

            leftover = target_pairs - len(chosen_pids)
            if leftover > 0:
                pool = (
                    pairs_by_part["train"][want_train:]
                    + pairs_by_part["val"][want_val:]
                    + pairs_by_part["test"][take_test:]
                )
                chosen_pids.extend(pool[:leftover])

        for pid in sorted(chosen_pids):
            selected.extend(sorted(by_pair[pid], key=lambda it: it.id))

    if len(selected) < HARDWARE_MIN_CIRCUITS:
        raise HardwareFreezeError(
            f"Only {len(selected)} eligible items found; at least {HARDWARE_MIN_CIRCUITS} required."
        )
    return selected


def freeze_circuits(
    items: Sequence[DatasetItem],
    trained: TrainedQuantumModel,
    lexicon: Lexicon,
    out_dir: str | Path = "hardware/frozen",
    *,
    shots: int = 4096,
    split_name: str = "standard",
    experiment: str = "hardware_svo",
    allowed_families: frozenset[str] = HARDWARE_ALLOWED_FAMILIES,
    max_qubits: int = HARDWARE_MAX_QUBITS,
    min_circuits: int = HARDWARE_MIN_CIRCUITS,
    max_circuits: int = HARDWARE_MAX_CIRCUITS,
    frozen_at: str | None = None,
    partition_by_item_id: Mapping[str, str] | None = None,
    allow_extended: bool = False,
    note: str | None = None,
    extra_manifest_fields: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Compile, bind, serialize (QPY), and manifest hardware circuits."""
    qubit_ceiling = HARDWARE_EXTENDED_MAX_QUBITS if allow_extended else HARDWARE_MAX_QUBITS
    family_ceiling = (
        HARDWARE_EXTENDED_ALLOWED_FAMILIES if allow_extended else HARDWARE_ALLOWED_FAMILIES
    )

    if type(shots) is not int or shots <= 0:
        raise HardwareFreezeError(f"shots must be a positive integer, got {shots!r}")
    if type(max_qubits) is not int or max_qubits < 1 or max_qubits > qubit_ceiling:
        raise HardwareFreezeError(
            f"max_qubits for hardware must be in [1, {qubit_ceiling}], got {max_qubits!r}"
        )
    if not allowed_families or not allowed_families.issubset(family_ceiling):
        raise HardwareFreezeError(
            f"Hardware circuits are restricted to {sorted(family_ceiling)}, "
            f"got {sorted(allowed_families)}."
        )
    if not (min_circuits <= len(items) <= max_circuits):
        raise HardwareFreezeError(
            f"Expected between {min_circuits} and {max_circuits} items to freeze, "
            f"got {len(items)}."
        )

    for item in items:
        if item.familia not in allowed_families:
            raise HardwareFreezeError(
                f"Item '{item.id}' ('{item.frase}') belongs to family '{item.familia}', "
                f"which is not allowed for hardware (allowed: {sorted(allowed_families)})."
            )

    seen_ids: set[str] = set()
    for item in items:
        if item.id in seen_ids:
            raise HardwareFreezeError(f"Duplicate item id '{item.id}' in hardware freeze set.")
        seen_ids.add(item.id)

    if partition_by_item_id is not None:
        for item in items:
            part = partition_by_item_id.get(item.id)
            if part not in VALID_PARTITIONS:
                raise HardwareFreezeError(
                    f"Item '{item.id}' has invalid or missing partition {part!r} "
                    f"(allowed: {sorted(VALID_PARTITIONS)})."
                )

    from pytket.extensions.qiskit import tk_to_qiskit
    from qnlp_ptbr.circuits import CircuitConfig, CircuitExclusion, sentence_to_circuit
    from qnlp_ptbr.models.quantum import _bind_circuit, _model_symbol_map

    circuit_cfg = CircuitConfig(
        n_qubits_n=trained.config.n_qubits_n,
        n_qubits_s=trained.config.n_qubits_s,
        n_layers=trained.config.n_layers,
        n_single_qubit_params=trained.config.n_single_qubit_params,
        max_qubits=max_qubits,
    )
    symbol_map = _model_symbol_map(trained.model)

    out_path = Path(out_dir)
    circuits_dir = out_path / "circuits"
    circuits_dir.mkdir(parents=True, exist_ok=True)

    # Remove stale QPY files if re-freezing into the same directory.
    for stale in circuits_dir.glob("*.qpy"):
        stale.unlink()

    circuit_entries: list[dict[str, Any]] = []
    used_parameters: dict[str, float] = {}

    for item in items:
        outcome = sentence_to_circuit(item.frase, lexicon, circuit_cfg)
        if isinstance(outcome, CircuitExclusion):
            raise HardwareFreezeError(
                f"Item '{item.id}' ('{item.frase}') rejected during hardware freeze "
                f"[{outcome.code}]: {outcome.reason}"
            )
        if outcome.n_qubits > max_qubits:
            raise HardwareFreezeError(
                f"Item '{item.id}' uses {outcome.n_qubits} qubits > max_qubits={max_qubits}."
            )

        bound_c = _bind_circuit(outcome.circuit, symbol_map)
        tk_circuit = bound_c.to_tk()
        tk_circuit.measure_all()
        qc = tk_to_qiskit(tk_circuit)

        if qc.num_qubits > max_qubits:
            raise HardwareFreezeError(
                f"Converted Qiskit circuit for '{item.id}' uses {qc.num_qubits} qubits "
                f"> max_qubits={max_qubits}."
            )

        post_sel = {int(bit): int(val) for bit, val in sorted(tk_circuit.post_selection.items())}
        open_bits = [bit for bit in range(qc.num_clbits) if bit not in post_sel]
        if len(open_bits) != 1:
            raise HardwareFreezeError(
                f"Item '{item.id}' expected 1 open output bit after post-selection, "
                f"got {open_bits}."
            )

        qpy_rel = f"circuits/{item.id}.qpy"
        qpy_file = out_path / qpy_rel
        with qpy_file.open("wb") as fh:
            qpy.dump(qc, fh)
        digest = sha256_file(qpy_file)

        item_params: dict[str, float] = {}
        for sym in sorted(outcome.circuit.free_symbols, key=str):
            val = float(symbol_map.get(sym, 0.0))
            item_params[str(sym)] = val
            used_parameters[str(sym)] = val

        entry_dict: dict[str, Any] = {
            "item_id": item.id,
            "par_id": item.par_id,
            "frase": item.frase,
            "familia": item.familia,
            "tipo_contraste": item.tipo_contraste,
            "rotulo": int(item.rotulo),
            "regra_id": item.regra_id,
            "qpy_path": qpy_rel,
            "qpy_sha256": digest,
            "n_qubits": int(qc.num_qubits),
            "n_clbits": int(qc.num_clbits),
            "n_gates": int(outcome.metrics.n_gates),
            "depth": int(qc.depth()),
            "post_selection": {str(k): int(v) for k, v in post_sel.items()},
            "open_bits": open_bits,
            "symbols": list(outcome.symbols),
            "bound_parameters": item_params,
        }
        if partition_by_item_id is not None:
            entry_dict["particao"] = str(partition_by_item_id[item.id])
        circuit_entries.append(entry_dict)

    timestamp = frozen_at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    manifest: dict[str, Any] = {
        "schema_version": FREEZE_SCHEMA_VERSION,
        "experiment": experiment,
        "split": split_name,
        "seed": int(trained.config.seed),
        "shots": int(shots),
        "frozen_at": timestamp,
        "max_qubits": int(max_qubits),
        "allowed_families": sorted(allowed_families),
        "circuit_config": {
            "n_qubits_n": int(circuit_cfg.n_qubits_n),
            "n_qubits_s": int(circuit_cfg.n_qubits_s),
            "n_layers": int(circuit_cfg.n_layers),
            "n_single_qubit_params": int(circuit_cfg.n_single_qubit_params),
            "max_qubits": int(max_qubits),
        },
        "training_config": {
            "epochs": int(trained.config.epochs),
            "lr": float(trained.config.lr),
            "batch_size": int(trained.config.batch_size),
            "seed": int(trained.config.seed),
            "n_params": int(trained.n_params),
        },
        "trained_parameters": dict(sorted(used_parameters.items())),
        "circuits": circuit_entries,
        "versoes": collect_versions(),
        "git_commit": get_git_commit() or "unknown",
        "git_dirty": is_git_dirty(),
        "note": note
        or (
            "Circuits frozen before any noisy or real hardware execution "
            "(plan.md Decision 5; research.md D3a & D8). Only SVO circuits (<= 3 qubits)."
        ),
    }
    if partition_by_item_id is not None:
        manifest["partition_counts"] = dict(
            sorted(Counter(str(partition_by_item_id[it.id]) for it in items).items())
        )
    if extra_manifest_fields:
        for k, v in extra_manifest_fields.items():
            if k not in manifest:
                manifest[k] = v

    manifest_path = out_path / "manifest.json"
    payload = json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    with manifest_path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(payload)

    # Verify what was just written before returning.
    verify_frozen_bundle(out_path, min_circuits=min_circuits, max_circuits=max_circuits)
    return manifest


def verify_frozen_bundle(
    frozen_dir: str | Path,
    *,
    min_circuits: int = HARDWARE_MIN_CIRCUITS,
    max_circuits: int | None = None,
) -> dict[str, Any]:
    """Validate manifest schema, SVO/qubit constraints, and QPY SHA-256 checksums."""
    base = Path(frozen_dir)
    manifest_path = base / "manifest.json"
    if not manifest_path.exists():
        raise ManifestIntegrityError(f"Missing frozen manifest: {manifest_path}")

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ManifestIntegrityError(f"Failed to parse {manifest_path}: {exc}") from exc

    if not isinstance(manifest, dict):
        raise ManifestIntegrityError("manifest.json must contain a JSON object.")

    required_keys = {
        "schema_version",
        "experiment",
        "split",
        "seed",
        "shots",
        "frozen_at",
        "max_qubits",
        "allowed_families",
        "trained_parameters",
        "circuits",
    }
    missing = sorted(required_keys - set(manifest.keys()))
    if missing:
        raise ManifestIntegrityError(f"manifest.json missing required field(s): {', '.join(missing)}")

    if manifest["schema_version"] != FREEZE_SCHEMA_VERSION:
        raise ManifestIntegrityError(
            f"Unsupported freeze schema_version: {manifest['schema_version']!r}"
        )

    shots = manifest["shots"]
    if isinstance(shots, bool) or not isinstance(shots, int) or shots <= 0:
        raise ManifestIntegrityError(f"manifest.shots must be a positive integer, got {shots!r}")

    max_qubits = manifest["max_qubits"]
    if (
        isinstance(max_qubits, bool)
        or not isinstance(max_qubits, int)
        or not (1 <= max_qubits <= HARDWARE_EXTENDED_MAX_QUBITS)
    ):
        raise ManifestIntegrityError(
            f"manifest.max_qubits must be in [1, {HARDWARE_EXTENDED_MAX_QUBITS}], got {max_qubits!r}"
        )

    raw_allowed = manifest["allowed_families"]
    if not isinstance(raw_allowed, list) or not raw_allowed:
        raise ManifestIntegrityError("manifest.allowed_families must be a non-empty list.")
    allowed_families = set(raw_allowed)
    if not allowed_families.issubset(HARDWARE_EXTENDED_ALLOWED_FAMILIES):
        raise ManifestIntegrityError(
            f"manifest.allowed_families contains unknown family: "
            f"{sorted(allowed_families - HARDWARE_EXTENDED_ALLOWED_FAMILIES)}."
        )

    circuits = manifest["circuits"]
    if not isinstance(circuits, list) or len(circuits) < min_circuits:
        raise ManifestIntegrityError(
            f"manifest.circuits must contain at least {min_circuits} entries, "
            f"got {len(circuits) if isinstance(circuits, list) else type(circuits).__name__}"
        )
    if max_circuits is not None and len(circuits) > max_circuits:
        raise ManifestIntegrityError(
            f"manifest.circuits must contain {min_circuits}..{max_circuits} entries, "
            f"got {len(circuits)}"
        )

    has_partitions = "partition_counts" in manifest or any(
        isinstance(entry, dict) and "particao" in entry for entry in circuits
    )

    for entry in circuits:
        if not isinstance(entry, dict):
            raise ManifestIntegrityError("Each circuit entry must be a JSON object.")
        item_id = entry.get("item_id", "<unknown>")
        if has_partitions:
            particao = entry.get("particao")
            if particao not in VALID_PARTITIONS:
                raise ManifestIntegrityError(
                    f"Circuit '{item_id}' has invalid or missing particao {particao!r} "
                    f"(allowed: {sorted(VALID_PARTITIONS)})."
                )
        familia = entry.get("familia")
        if familia not in allowed_families:
            raise ManifestIntegrityError(
                f"Circuit '{item_id}' has disallowed family '{familia}' "
                f"(allowed: {sorted(allowed_families)})."
            )
        n_qubits = entry.get("n_qubits")
        if isinstance(n_qubits, bool) or not isinstance(n_qubits, int) or n_qubits > max_qubits:
            raise ManifestIntegrityError(
                f"Circuit '{item_id}' declares {n_qubits} qubits > {max_qubits}."
            )

        qpy_rel = entry.get("qpy_path")
        expected_sha = entry.get("qpy_sha256")
        if not isinstance(qpy_rel, str) or not isinstance(expected_sha, str):
            raise ManifestIntegrityError(f"Circuit '{item_id}' missing qpy_path or qpy_sha256.")

        qpy_file = base / qpy_rel
        if not qpy_file.exists():
            raise ManifestIntegrityError(f"Missing QPY file for '{item_id}': {qpy_file}")

        actual_sha = sha256_file(qpy_file)
        if actual_sha != expected_sha:
            raise ManifestIntegrityError(
                f"SHA-256 mismatch for '{item_id}' ({qpy_rel}): "
                f"expected {expected_sha}, got {actual_sha}."
            )

        try:
            with qpy_file.open("rb") as fh:
                loaded = qpy.load(fh)
        except Exception as exc:
            raise ManifestIntegrityError(f"Failed to load QPY for '{item_id}': {exc}") from exc

        if len(loaded) != 1 or not isinstance(loaded[0], QuantumCircuit):
            raise ManifestIntegrityError(
                f"QPY file for '{item_id}' must contain exactly one QuantumCircuit."
            )
        qc = loaded[0]
        if qc.num_qubits != n_qubits or qc.num_qubits > max_qubits:
            raise ManifestIntegrityError(
                f"Loaded QPY for '{item_id}' has {qc.num_qubits} qubits "
                f"(manifest={n_qubits}, max={max_qubits})."
            )

    return manifest


def load_frozen_bundle(
    frozen_dir: str | Path,
    *,
    min_circuits: int = HARDWARE_MIN_CIRCUITS,
    max_circuits: int | None = None,
) -> tuple[dict[str, Any], list[tuple[dict[str, Any], QuantumCircuit]]]:
    """Verify and load a frozen hardware bundle into (manifest, [(entry, circuit), ...])."""
    base = Path(frozen_dir)
    manifest = verify_frozen_bundle(
        base, min_circuits=min_circuits, max_circuits=max_circuits
    )
    loaded_pairs: list[tuple[dict[str, Any], QuantumCircuit]] = []
    for entry in manifest["circuits"]:
        qpy_file = base / entry["qpy_path"]
        with qpy_file.open("rb") as fh:
            qc = qpy.load(fh)[0]
        loaded_pairs.append((entry, qc))
    return manifest, loaded_pairs


def is_manifest_committed(
    frozen_dir: str | Path,
    repo_root: str | Path | None = None,
) -> tuple[bool, str | None]:
    """Check whether ``manifest.json`` is tracked and unmodified in git HEAD."""
    manifest_path = Path(frozen_dir).resolve() / "manifest.json"
    cwd = Path(repo_root).resolve() if repo_root is not None else manifest_path.parent
    try:
        top = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
            timeout=10,
        )
        if top.returncode != 0:
            return False, None
        root = Path(top.stdout.strip()).resolve()
        rel = manifest_path.relative_to(root).as_posix()

        ls_proc = subprocess.run(
            ["git", "ls-files", "--error-unmatch", rel],
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
            timeout=10,
        )
        if ls_proc.returncode != 0:
            return False, None

        diff_proc = subprocess.run(
            ["git", "diff", "--quiet", "HEAD", "--", rel],
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
            timeout=10,
        )
        if diff_proc.returncode != 0:
            return False, None

        rev_proc = subprocess.run(
            ["git", "log", "-n", "1", "--format=%H", "--", rel],
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
            timeout=10,
        )
        commit_sha = rev_proc.stdout.strip() if rev_proc.returncode == 0 else None
        return bool(commit_sha), (commit_sha or None)
    except (OSError, ValueError, subprocess.SubprocessError):
        return False, None
