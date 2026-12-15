"""Hardware freezing, offline noisy simulation, and IBM Quantum submission."""

from qnlp_ptbr.hardware.freeze import (
    FREEZE_SCHEMA_VERSION,
    HARDWARE_ALLOWED_FAMILIES,
    HARDWARE_EXTENDED_ALLOWED_FAMILIES,
    HARDWARE_EXTENDED_MAX_QUBITS,
    HARDWARE_MAX_CIRCUITS,
    HARDWARE_MAX_QUBITS,
    HARDWARE_MIN_CIRCUITS,
    HARDWARE_V3_ALLOWED_FAMILIES,
    HARDWARE_V3_MAX_CIRCUITS,
    VALID_PARTITIONS,
    HardwareFreezeError,
    ManifestIntegrityError,
    freeze_circuits,
    is_manifest_committed,
    load_frozen_bundle,
    select_hardware_items,
    select_hardware_v3_items,
    sha256_file,
    verify_frozen_bundle,
)
from qnlp_ptbr.hardware.noisy import (
    DEFAULT_MIN_VALID_SHOTS,
    evaluate_postselected_counts,
    run_noisy_simulation,
)
from qnlp_ptbr.hardware.report import (
    FAMILY_QUBITS,
    HardwareQubitsReport,
    generate_hardware_qubits_report,
)
from qnlp_ptbr.hardware.submit_ibm import (
    IBM_TOKEN_ENV_VAR,
    MissingIBMTokenError,
    submit_frozen_circuits,
)

__all__ = [
    "DEFAULT_MIN_VALID_SHOTS",
    "FAMILY_QUBITS",
    "FREEZE_SCHEMA_VERSION",
    "HARDWARE_ALLOWED_FAMILIES",
    "HARDWARE_EXTENDED_ALLOWED_FAMILIES",
    "HARDWARE_EXTENDED_MAX_QUBITS",
    "HARDWARE_MAX_CIRCUITS",
    "HARDWARE_MAX_QUBITS",
    "HARDWARE_MIN_CIRCUITS",
    "HARDWARE_V3_ALLOWED_FAMILIES",
    "HARDWARE_V3_MAX_CIRCUITS",
    "IBM_TOKEN_ENV_VAR",
    "VALID_PARTITIONS",
    "HardwareFreezeError",
    "HardwareQubitsReport",
    "ManifestIntegrityError",
    "MissingIBMTokenError",
    "evaluate_postselected_counts",
    "freeze_circuits",
    "generate_hardware_qubits_report",
    "is_manifest_committed",
    "load_frozen_bundle",
    "run_noisy_simulation",
    "select_hardware_items",
    "select_hardware_v3_items",
    "sha256_file",
    "submit_frozen_circuits",
    "verify_frozen_bundle",
]
