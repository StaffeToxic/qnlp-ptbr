"""Result JSON schema validation, git_dirty check, version capture, and I/O (plan.md Decision 4)."""

from __future__ import annotations

import importlib.metadata
import json
import math
import platform
import re
import subprocess
from pathlib import Path
from typing import Any, Mapping

SUPPORTED_RESULT_SCHEMA_VERSION = 1

VALID_ORIGINS = frozenset({"exato", "shots", "ruidoso", "hardware"})

README_RESULTS_START = "<!-- results:start -->"
README_RESULTS_END = "<!-- results:end -->"
_README_RESULTS_RE = re.compile(
    re.escape(README_RESULTS_START) + r".*?" + re.escape(README_RESULTS_END),
    re.DOTALL,
)

PIPELINE_OUTPUT_PREFIXES = ("results/", "docs/figures/")
PIPELINE_OUTPUT_FILES = frozenset({"docs/resultados.md"})

TOP_LEVEL_KEYS = frozenset(
    {
        "schema_version",
        "experiment",
        "modelo",
        "split",
        "semente",
        "origem",
        "backend",
        "shots",
        "job_id",
        "data",
        "metricas_globais",
        "metricas_por_familia",
        "ic",
        "taxa_pos_selecao",
        "n",
        "versoes",
        "git_commit",
        "git_dirty",
        "metadata",
    }
)

GLOBAL_METRICS_KEYS = frozenset(
    {"balanced_accuracy", "pair_accuracy", "f1_macro", "log_loss"}
)
FAMILY_METRICS_KEYS = frozenset(
    {"balanced_accuracy", "pair_accuracy", "f1_macro", "log_loss", "n"}
)
CI_KEYS = frozenset(
    {"estimate", "lower", "upper", "confidence", "n_resamples", "n_blocks", "seed"}
)
REQUIRED_VERSION_KEYS = frozenset(
    {
        "python",
        "qnlp_ptbr",
        "lambeq",
        "torch",
        "qiskit",
        "qiskit_aer",
        "scikit_learn",
        "scipy",
    }
)


class ResultValidationError(ValueError):
    """Raised when a result payload violates plan.md Decision 4 or FR-010."""


def _is_int(value: Any) -> bool:
    return not isinstance(value, bool) and isinstance(value, int)


def _is_finite_number(value: Any) -> bool:
    return (
        not isinstance(value, bool)
        and isinstance(value, (int, float))
        and math.isfinite(float(value))
    )


def _is_non_empty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _check_exact_keys(
    mapping: Any,
    expected: frozenset[str],
    path: str,
) -> Mapping[str, Any]:
    if not isinstance(mapping, Mapping):
        raise ResultValidationError(
            f"{path}: expected a mapping, got {type(mapping).__name__}"
        )
    keys = set(mapping.keys())
    unknown = sorted(keys - expected)
    if unknown:
        raise ResultValidationError(f"{path}: unknown field(s): {', '.join(unknown)}")
    absent = sorted(expected - keys)
    if absent:
        raise ResultValidationError(
            f"{path}: missing required field(s): {', '.join(absent)}"
        )
    return mapping


def _validate_unit_metric(value: Any, path: str, *, allow_none: bool = False) -> None:
    if value is None:
        if allow_none:
            return
        raise ResultValidationError(f"{path}: must be a number in [0, 1], got null")
    if not _is_finite_number(value) or not (0.0 <= float(value) <= 1.0):
        raise ResultValidationError(f"{path}: must be a finite number in [0, 1], got {value!r}")


def _validate_non_negative_metric(value: Any, path: str, *, allow_none: bool = True) -> None:
    if value is None:
        if allow_none:
            return
        raise ResultValidationError(f"{path}: must be a non-negative number, got null")
    if not _is_finite_number(value) or float(value) < 0.0:
        raise ResultValidationError(f"{path}: must be a finite number >= 0, got {value!r}")


def validate_result(data: Any) -> dict[str, Any]:
    """Validate a result dictionary against plan.md Decision 4 and FR-010."""
    root = _check_exact_keys(data, TOP_LEVEL_KEYS, "result")

    if not _is_int(root["schema_version"]) or root["schema_version"] != SUPPORTED_RESULT_SCHEMA_VERSION:
        raise ResultValidationError(
            f"schema_version: expected {SUPPORTED_RESULT_SCHEMA_VERSION}, "
            f"got {root['schema_version']!r}"
        )

    for str_field in ("experiment", "modelo", "split", "backend", "data", "git_commit"):
        if not _is_non_empty_str(root[str_field]):
            raise ResultValidationError(f"{str_field}: must be a non-empty string")

    if not _is_int(root["semente"]):
        raise ResultValidationError("semente: must be an integer")

    origem = root["origem"]
    if not isinstance(origem, str) or origem not in VALID_ORIGINS:
        raise ResultValidationError(
            f"origem: must be one of {sorted(VALID_ORIGINS)}, got {origem!r}"
        )

    shots = root["shots"]
    if origem == "exato":
        if shots is not None and (not _is_int(shots) or shots <= 0):
            raise ResultValidationError("shots: must be null or a positive integer for origem='exato'")
    else:
        if not _is_int(shots) or shots <= 0:
            raise ResultValidationError(
                f"shots: must be a positive integer when origem={origem!r}, got {shots!r}"
            )

    job_id = root["job_id"]
    if origem == "hardware":
        if not _is_non_empty_str(job_id):
            raise ResultValidationError(
                "job_id: must be a non-empty string when origem='hardware' (analysis.md A1)"
            )
    elif job_id is not None and not _is_non_empty_str(job_id):
        raise ResultValidationError("job_id: must be null or a non-empty string")

    if not _is_int(root["n"]) or root["n"] < 1:
        raise ResultValidationError(f"n: must be an integer >= 1, got {root['n']!r}")

    _validate_unit_metric(root["taxa_pos_selecao"], "taxa_pos_selecao", allow_none=True)
    if origem == "hardware" and root["taxa_pos_selecao"] is None:
        raise ResultValidationError(
            "taxa_pos_selecao: must be reported (number in [0, 1]) when origem='hardware'"
        )

    # metricas_globais
    mg = _check_exact_keys(root["metricas_globais"], GLOBAL_METRICS_KEYS, "metricas_globais")
    _validate_unit_metric(mg["balanced_accuracy"], "metricas_globais.balanced_accuracy")
    _validate_unit_metric(mg["pair_accuracy"], "metricas_globais.pair_accuracy", allow_none=True)
    _validate_unit_metric(mg["f1_macro"], "metricas_globais.f1_macro")
    _validate_non_negative_metric(mg["log_loss"], "metricas_globais.log_loss", allow_none=True)

    # metricas_por_familia
    mpf = root["metricas_por_familia"]
    if not isinstance(mpf, Mapping):
        raise ResultValidationError("metricas_por_familia: must be a mapping")
    for fam_name, fam_metrics in mpf.items():
        if not _is_non_empty_str(fam_name):
            raise ResultValidationError("metricas_por_familia: family names must be non-empty strings")
        fm_path = f"metricas_por_familia.{fam_name}"
        fm = _check_exact_keys(fam_metrics, FAMILY_METRICS_KEYS, fm_path)
        _validate_unit_metric(fm["balanced_accuracy"], f"{fm_path}.balanced_accuracy")
        _validate_unit_metric(fm["pair_accuracy"], f"{fm_path}.pair_accuracy", allow_none=True)
        _validate_unit_metric(fm["f1_macro"], f"{fm_path}.f1_macro")
        _validate_non_negative_metric(fm["log_loss"], f"{fm_path}.log_loss", allow_none=True)
        if not _is_int(fm["n"]) or fm["n"] < 1:
            raise ResultValidationError(f"{fm_path}.n: must be an integer >= 1")

    # ic (confidence intervals)
    ic = root["ic"]
    if not isinstance(ic, Mapping) or not ic:
        raise ResultValidationError("ic: must be a non-empty mapping of confidence intervals")
    for metric_name, ci_val in ic.items():
        if not _is_non_empty_str(metric_name):
            raise ResultValidationError("ic: keys must be non-empty strings")
        ci_path = f"ic.{metric_name}"
        ci = _check_exact_keys(ci_val, CI_KEYS, ci_path)
        for num_field in ("estimate", "lower", "upper"):
            if not _is_finite_number(ci[num_field]):
                raise ResultValidationError(f"{ci_path}.{num_field}: must be a finite number")
        if float(ci["lower"]) > float(ci["upper"]):
            raise ResultValidationError(f"{ci_path}: lower ({ci['lower']}) > upper ({ci['upper']})")
        if not _is_finite_number(ci["confidence"]) or not (0.0 < float(ci["confidence"]) < 1.0):
            raise ResultValidationError(f"{ci_path}.confidence: must be in (0, 1)")
        if not _is_int(ci["n_resamples"]) or ci["n_resamples"] < 1:
            raise ResultValidationError(f"{ci_path}.n_resamples: must be an integer >= 1")
        if not _is_int(ci["n_blocks"]) or ci["n_blocks"] < 1:
            raise ResultValidationError(f"{ci_path}.n_blocks: must be an integer >= 1")
        if not _is_int(ci["seed"]):
            raise ResultValidationError(f"{ci_path}.seed: must be an integer")

    # versoes
    versoes = root["versoes"]
    if not isinstance(versoes, Mapping):
        raise ResultValidationError("versoes: must be a mapping")
    absent_versions = sorted(REQUIRED_VERSION_KEYS - set(versoes.keys()))
    if absent_versions:
        raise ResultValidationError(
            f"versoes: missing required version key(s): {', '.join(absent_versions)}"
        )
    for k, v in versoes.items():
        if not _is_non_empty_str(k) or not _is_non_empty_str(v):
            raise ResultValidationError(
                f"versoes[{k!r}]: keys and values must be non-empty strings"
            )

    if not isinstance(root["git_dirty"], bool):
        raise ResultValidationError("git_dirty: must be a boolean")

    if not isinstance(root["metadata"], Mapping):
        raise ResultValidationError("metadata: must be a mapping")

    return dict(root)


def _run_git(args: list[str], cwd: Path) -> str | None:
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout


def _strip_readme_results_block(text: str) -> str:
    normalized = text.replace("\r\n", "\n")
    return _README_RESULTS_RE.sub(
        f"{README_RESULTS_START}\n<GENERATED>\n{README_RESULTS_END}",
        normalized,
    )


def _is_readme_only_results_change(repo_root: Path) -> bool:
    head_readme = _run_git(["show", "HEAD:README.md"], repo_root)
    readme_path = repo_root / "README.md"
    if head_readme is None or not readme_path.exists():
        return False
    current_readme = readme_path.read_text(encoding="utf-8")
    if README_RESULTS_START not in head_readme or README_RESULTS_END not in head_readme:
        return False
    if README_RESULTS_START not in current_readme or README_RESULTS_END not in current_readme:
        return False
    return _strip_readme_results_block(head_readme) == _strip_readme_results_block(
        current_readme
    )


def _is_pipeline_output_path(rel_path: str, repo_root: Path) -> bool:
    normalized = rel_path.replace("\\", "/")
    if any(normalized.startswith(prefix) for prefix in PIPELINE_OUTPUT_PREFIXES):
        return True
    if normalized in PIPELINE_OUTPUT_FILES:
        return True
    if normalized == "README.md":
        return _is_readme_only_results_change(repo_root)
    return False


def get_git_commit(repo_root: str | Path | None = None) -> str | None:
    """Return the current HEAD commit SHA, or None if not in a git repository."""
    cwd = Path(repo_root) if repo_root is not None else Path.cwd()
    out = _run_git(["rev-parse", "HEAD"], cwd)
    if out is None:
        return None
    sha = out.strip()
    return sha or None


def is_git_dirty(repo_root: str | Path | None = None) -> bool:
    """Return True if tracked files outside pipeline outputs have uncommitted changes.

    Per plan.md Decision 4, changes under ``results/``, ``docs/figures/``,
    ``docs/resultados.md``, and inside the generated ``<!-- results:start -->``..
    ``<!-- results:end -->`` block of ``README.md`` are ignored.
    """
    cwd = Path(repo_root) if repo_root is not None else Path.cwd()
    top = _run_git(["rev-parse", "--show-toplevel"], cwd)
    if top is None:
        return True
    root = Path(top.strip())

    porcelain = _run_git(["status", "--porcelain", "-uno"], root)
    if porcelain is None:
        return True

    for line in porcelain.splitlines():
        if not line.strip():
            continue
        path_part = line[3:].strip()
        if " -> " in path_part:
            old_path, new_path = path_part.split(" -> ", 1)
            paths = [old_path.strip('"'), new_path.strip('"')]
        else:
            paths = [path_part.strip('"')]
        for rel_path in paths:
            if not _is_pipeline_output_path(rel_path, root):
                return True
    return False


def _pkg_version(dist_name: str, fallback: str = "unavailable") -> str:
    try:
        return importlib.metadata.version(dist_name)
    except importlib.metadata.PackageNotFoundError:
        return fallback


def collect_versions() -> dict[str, str]:
    """Collect installed versions of the core QNLP evaluation stack."""
    return {
        "python": platform.python_version(),
        "qnlp_ptbr": _pkg_version("qnlp-ptbr", fallback="0.1.0"),
        "lambeq": _pkg_version("lambeq"),
        "torch": _pkg_version("torch"),
        "qiskit": _pkg_version("qiskit"),
        "qiskit_aer": _pkg_version("qiskit-aer"),
        "scikit_learn": _pkg_version("scikit-learn"),
        "scipy": _pkg_version("scipy"),
    }


def result_path(
    results_dir: str | Path,
    experiment: str,
    modelo: str,
    split: str,
    semente: int,
) -> Path:
    """Build the canonical result path: results/<exp>/<modelo>-<split>-seed<k>.json."""
    return Path(results_dir) / experiment / f"{modelo}-{split}-seed{semente}.json"


def write_result(result: Mapping[str, Any], path: str | Path) -> Path:
    """Validate and write a result JSON file (UTF-8, LF, sorted keys)."""
    validated = validate_result(result)
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(validated, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    with out_path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(payload)
    return out_path


def read_result(path: str | Path) -> dict[str, Any]:
    """Read and validate a result JSON file."""
    in_path = Path(path)
    with in_path.open("r", encoding="utf-8") as fh:
        raw = json.load(fh)
    return validate_result(raw)
