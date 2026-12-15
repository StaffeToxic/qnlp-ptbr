"""Contract tests for result JSON schema, writer, versions, and git_dirty (plan.md Decision 4)."""

from __future__ import annotations

import copy
import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from qnlp_ptbr.results import (
    ResultValidationError,
    collect_versions,
    is_git_dirty,
    read_result,
    result_path,
    validate_result,
    write_result,
)


def _valid_result_dict(origem: str = "exato") -> dict[str, Any]:
    shots = None if origem == "exato" else 1024
    job_id = "ibm-job-0001" if origem == "hardware" else None
    return {
        "schema_version": 1,
        "experiment": "base-mvp",
        "modelo": "quantum-iqp",
        "split": "padrao",
        "semente": 42,
        "origem": origem,
        "backend": "lambeq-pytorch-exact" if origem == "exato" else "ibm_brisbane",
        "shots": shots,
        "job_id": job_id,
        "data": "2026-12-15T05:00:00Z",
        "metricas_globais": {
            "balanced_accuracy": 0.825,
            "pair_accuracy": 0.70,
            "f1_macro": 0.82,
            "log_loss": 0.41,
        },
        "metricas_por_familia": {
            "svo": {
                "balanced_accuracy": 0.90,
                "pair_accuracy": 0.80,
                "f1_macro": 0.90,
                "log_loss": 0.30,
                "n": 20,
            },
            "negacao": {
                "balanced_accuracy": 0.75,
                "pair_accuracy": 0.60,
                "f1_macro": 0.74,
                "log_loss": 0.52,
                "n": 20,
            },
        },
        "ic": {
            "balanced_accuracy": {
                "estimate": 0.825,
                "lower": 0.70,
                "upper": 0.95,
                "confidence": 0.95,
                "n_resamples": 5000,
                "n_blocks": 20,
                "seed": 42,
            }
        },
        "taxa_pos_selecao": 0.48,
        "n": 40,
        "versoes": collect_versions(),
        "git_commit": "0123456789abcdef0123456789abcdef01234567",
        "git_dirty": False,
        "metadata": {},
    }


def test_write_and_read_result_utf8_lf_sorted_keys(tmp_path: Path) -> None:
    data = _valid_result_dict("exato")
    out_file = result_path(tmp_path / "results", "base-mvp", "quantum-iqp", "padrao", 42)
    assert out_file.name == "quantum-iqp-padrao-seed42.json"

    write_result(data, out_file)

    raw_bytes = out_file.read_bytes()
    assert b"\r\n" not in raw_bytes
    text = raw_bytes.decode("utf-8")
    assert text.endswith("\n")

    parsed = json.loads(text)
    assert list(parsed.keys()) == sorted(parsed.keys())
    assert read_result(out_file) == data


def test_result_without_origem_fails() -> None:
    """Sabotaged gate (Q005): a result missing 'origem' must be rejected."""
    data = _valid_result_dict("exato")
    del data["origem"]
    with pytest.raises(ResultValidationError, match="origem"):
        validate_result(data)


@pytest.mark.parametrize("bad_origem", ["simulador", "ideal", "", None, 123])
def test_result_with_invalid_origem_fails(bad_origem: Any) -> None:
    data = _valid_result_dict("exato")
    data["origem"] = bad_origem
    with pytest.raises(ResultValidationError, match="origem"):
        validate_result(data)


@pytest.mark.parametrize("origem", ["shots", "ruidoso", "hardware"])
def test_non_exact_origin_requires_positive_shots(origem: str) -> None:
    data = _valid_result_dict(origem)
    assert validate_result(data)["origem"] == origem

    broken = copy.deepcopy(data)
    broken["shots"] = None
    with pytest.raises(ResultValidationError, match="shots"):
        validate_result(broken)


def test_hardware_origin_requires_job_id_and_post_selection() -> None:
    data = _valid_result_dict("hardware")
    assert validate_result(data)["job_id"] == "ibm-job-0001"

    no_job = copy.deepcopy(data)
    no_job["job_id"] = None
    with pytest.raises(ResultValidationError, match="job_id"):
        validate_result(no_job)

    no_ps = copy.deepcopy(data)
    no_ps["taxa_pos_selecao"] = None
    with pytest.raises(ResultValidationError, match="taxa_pos_selecao"):
        validate_result(no_ps)


def test_unknown_field_and_inverted_ci_fail() -> None:
    extra = _valid_result_dict("exato")
    extra["campo_inesperado"] = 1
    with pytest.raises(ResultValidationError, match="unknown field"):
        validate_result(extra)

    bad_ci = _valid_result_dict("exato")
    bad_ci["ic"]["balanced_accuracy"]["lower"] = 0.96
    bad_ci["ic"]["balanced_accuracy"]["upper"] = 0.70
    with pytest.raises(ResultValidationError, match="lower"):
        validate_result(bad_ci)

    bad_metric = _valid_result_dict("exato")
    bad_metric["metricas_globais"]["balanced_accuracy"] = 1.2
    with pytest.raises(ResultValidationError, match="balanced_accuracy"):
        validate_result(bad_metric)


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def test_git_dirty_ignores_pipeline_outputs_and_detects_code_changes(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "Test User")

    (repo / "src").mkdir()
    (repo / "src" / "app.py").write_text("x = 1\n", encoding="utf-8")
    (repo / "results" / "exp").mkdir(parents=True)
    (repo / "results" / "exp" / "r.json").write_text("{}\n", encoding="utf-8")
    (repo / "docs" / "figures").mkdir(parents=True)
    (repo / "docs" / "figures" / "fig.svg").write_text("<svg/>\n", encoding="utf-8")
    (repo / "docs" / "resultados.md").write_text("# Resultados\n", encoding="utf-8")
    (repo / "README.md").write_text(
        "# Titulo\n\n<!-- results:start -->\nold\n<!-- results:end -->\n\nFim\n",
        encoding="utf-8",
    )
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "chore: init")

    assert is_git_dirty(repo) is False

    # Pipeline outputs must NOT mark git_dirty = True (plan.md Decision 4)
    (repo / "results" / "exp" / "r.json").write_text('{"v": 2}\n', encoding="utf-8")
    (repo / "docs" / "figures" / "fig.svg").write_text("<svg><g/></svg>\n", encoding="utf-8")
    (repo / "docs" / "resultados.md").write_text("# Resultados\nnovo\n", encoding="utf-8")
    (repo / "README.md").write_text(
        "# Titulo\n\n<!-- results:start -->\nnova tabela\n<!-- results:end -->\n\nFim\n",
        encoding="utf-8",
    )
    assert is_git_dirty(repo) is False

    # Editing README outside markers MUST mark git_dirty = True
    (repo / "README.md").write_text(
        "# Titulo alterado\n\n<!-- results:start -->\nnova tabela\n<!-- results:end -->\n\nFim\n",
        encoding="utf-8",
    )
    assert is_git_dirty(repo) is True

    # Restore README and modify tracked source file -> MUST mark git_dirty = True
    _git(repo, "checkout", "--", "README.md")
    assert is_git_dirty(repo) is False
    (repo / "src" / "app.py").write_text("x = 2\n", encoding="utf-8")
    assert is_git_dirty(repo) is True
