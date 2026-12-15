"""Contract tests for Figures 1-3 (Okabe-Ito), README results block, and qnlp report --check (Q007)."""

from __future__ import annotations

import json
import re
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from qnlp_ptbr.cli import main as cli_main
from qnlp_ptbr.report import (
    MAX_README_TABLE_LINES,
    OKABE_ITO_ROLES,
    DirtyResultError,
    ReportError,
    generate_report,
    load_results,
)
from qnlp_ptbr.results import README_RESULTS_END, README_RESULTS_START, read_result

REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURES_RESULTS = REPO_ROOT / "tests" / "fixtures" / "results"
REPO_README = REPO_ROOT / "README.md"
REPO_FIGURES = REPO_ROOT / "docs" / "figures"
REPO_LEXICON = REPO_ROOT / "data" / "lexicon.yaml"

EXPECTED_MODELS = {
    "quantum_exact",
    "quantum_shots",
    "quantum_noisy",
    "bow_unigram",
    "bigru",
}


def _prepare_workspace(tmp_path: Path) -> tuple[Path, Path, Path]:
    results_dir = tmp_path / "results"
    shutil.copytree(FIXTURES_RESULTS, results_dir)
    figures_dir = tmp_path / "docs" / "figures"
    readme_md = tmp_path / "README.md"
    shutil.copyfile(REPO_README, readme_md)
    return results_dir, figures_dir, readme_md


def _extract_results_block(readme_text: str) -> str:
    start = readme_text.index(README_RESULTS_START) + len(README_RESULTS_START)
    end = readme_text.index(README_RESULTS_END)
    return readme_text[start:end]


def test_fixtures_are_valid_schema_v1() -> None:
    files = sorted(FIXTURES_RESULTS.rglob("*.json"))
    assert len(files) == len(EXPECTED_MODELS)
    models = set()
    for path in files:
        data = read_result(path)
        assert data["git_dirty"] is False
        models.add(data["modelo"])
    assert models == EXPECTED_MODELS


def test_committed_concept_figures_are_up_to_date_and_okabe_ito() -> None:
    summary = generate_report(
        results_dir=REPO_ROOT / "results",
        figures_dir=REPO_FIGURES,
        readme_path=REPO_README,
        lexicon_path=REPO_LEXICON,
        check=True,
        require_results=False,
    )
    assert summary.is_up_to_date, f"Concept figures are outdated: {summary.outdated}"

    for fname in ("fig1_par_exemplo.svg", "fig2_diagrama_circuito.svg"):
        path = REPO_FIGURES / fname
        raw = path.read_bytes()
        assert b"\r\n" not in raw
        svg = raw.decode("utf-8")
        root = ET.fromstring(svg)
        assert root.tag.endswith("svg")
        for role in ("sujeito", "verbo", "objeto"):
            assert OKABE_ITO_ROLES[role] in svg


def test_generate_report_creates_all_three_figures_and_updates_readme(tmp_path: Path) -> None:
    results_dir, figures_dir, readme_md = _prepare_workspace(tmp_path)
    original_readme = readme_md.read_text(encoding="utf-8").replace("\r\n", "\n")

    summary = generate_report(
        results_dir=results_dir,
        figures_dir=figures_dir,
        readme_path=readme_md,
        lexicon_path=REPO_LEXICON,
        check=False,
    )
    assert summary.n_results == len(EXPECTED_MODELS)
    assert [p.name for p in summary.figures] == [
        "fig1_par_exemplo.svg",
        "fig2_diagrama_circuito.svg",
        "fig3_resultados.svg",
    ]

    # Validate Fig 3 SVG XML, models, origins, and Okabe-Ito colors
    fig3_path = figures_dir / "fig3_resultados.svg"
    raw_fig3 = fig3_path.read_bytes()
    assert b"\r\n" not in raw_fig3
    fig3_svg = raw_fig3.decode("utf-8")
    assert ET.fromstring(fig3_svg).tag.endswith("svg")
    for model_name in EXPECTED_MODELS:
        assert model_name in fig3_svg, f"Model {model_name!r} missing from fig3_resultados.svg"
    assert "Simulador exato" in fig3_svg
    assert "Simulador com shots" in fig3_svg
    assert "Simulador ruidoso" in fig3_svg

    # README changes ONLY between markers
    updated_readme = readme_md.read_text(encoding="utf-8")
    assert "\r\n" not in updated_readme
    assert updated_readme.split(README_RESULTS_START, 1)[0] == original_readme.split(README_RESULTS_START, 1)[0]
    assert updated_readme.split(README_RESULTS_END, 1)[1] == original_readme.split(README_RESULTS_END, 1)[1]

    block = _extract_results_block(updated_readme)
    for model_name in EXPECTED_MODELS:
        assert f"`{model_name}`" in block
    assert "[docs/resultados.md](docs/resultados.md)" in block

    detailed_md = (tmp_path / "docs" / "resultados.md").read_text(encoding="utf-8")
    assert "Taxa média de pós-seleção por família" in detailed_md
    for model_name in EXPECTED_MODELS:
        assert f"`{model_name}`" in detailed_md

    # SC-008 & Principle V: >= 3 SVG figures in README, each with alt text and caption
    fig_matches = re.findall(
        r"!\[([^\]]{10,})\]\((docs/figures/fig[123]_[^)]+\.svg)\)\n\n\*([^*]{10,})\*",
        updated_readme,
    )
    assert len(fig_matches) >= 3, f"Expected >= 3 illustrated SVG figures with alt+caption, got {len(fig_matches)}"

    # Immediate --check must pass (deterministic SVGs and Markdown)
    check_summary = generate_report(
        results_dir=results_dir,
        figures_dir=figures_dir,
        readme_path=readme_md,
        lexicon_path=REPO_LEXICON,
        check=True,
    )
    assert check_summary.is_up_to_date


def test_sabotaged_fixture_mutation_changes_fig3_and_readme_and_fails_check(tmp_path: Path) -> None:
    results_dir, figures_dir, readme_md = _prepare_workspace(tmp_path)

    generate_report(
        results_dir=results_dir,
        figures_dir=figures_dir,
        readme_path=readme_md,
        lexicon_path=REPO_LEXICON,
    )
    fig3_path = figures_dir / "fig3_resultados.svg"
    fig3_before = fig3_path.read_text(encoding="utf-8")
    block_before = _extract_results_block(readme_md.read_text(encoding="utf-8"))

    # Sabotage: change balanced_accuracy in a fixture result
    target = results_dir / "base-fixture" / "quantum_exact-standard-seed42.json"
    payload = json.loads(target.read_text(encoding="utf-8"))
    payload["metricas_globais"]["balanced_accuracy"] = 0.875
    payload["metricas_por_familia"]["svo"]["balanced_accuracy"] = 0.9375
    payload["ic"]["balanced_accuracy"]["estimate"] = 0.875
    payload["ic"]["balanced_accuracy"]["lower"] = 0.75
    payload["ic"]["balanced_accuracy"]["upper"] = 0.95
    target.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    # --check must fail and flag both fig3_resultados.svg and README.md
    stale = generate_report(
        results_dir=results_dir,
        figures_dir=figures_dir,
        readme_path=readme_md,
        lexicon_path=REPO_LEXICON,
        check=True,
    )
    assert not stale.is_up_to_date
    assert fig3_path in stale.outdated
    assert readme_md in stale.outdated

    # Regenerating must change both fig3_resultados.svg and README results block
    generate_report(
        results_dir=results_dir,
        figures_dir=figures_dir,
        readme_path=readme_md,
        lexicon_path=REPO_LEXICON,
    )
    fig3_after = fig3_path.read_text(encoding="utf-8")
    block_after = _extract_results_block(readme_md.read_text(encoding="utf-8"))

    assert fig3_after != fig3_before, "Mutating a fixture result must change fig3_resultados.svg"
    assert block_after != block_before, "Mutating a fixture result must change README results block"
    assert "0.875" in block_after


def test_git_dirty_result_is_refused(tmp_path: Path) -> None:
    results_dir, figures_dir, readme_md = _prepare_workspace(tmp_path)
    target = results_dir / "base-fixture" / "bow_unigram-standard-seed42.json"
    payload = json.loads(target.read_text(encoding="utf-8"))
    payload["git_dirty"] = True
    target.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    with pytest.raises(DirtyResultError, match="git_dirty"):
        load_results(results_dir)

    with pytest.raises(DirtyResultError, match="git_dirty"):
        generate_report(
            results_dir=results_dir,
            figures_dir=figures_dir,
            readme_path=readme_md,
            lexicon_path=REPO_LEXICON,
        )


def test_missing_readme_markers_raises_report_error(tmp_path: Path) -> None:
    results_dir, figures_dir, readme_md = _prepare_workspace(tmp_path)
    readme_md.write_text("# Sem marcadores\n", encoding="utf-8", newline="\n")

    with pytest.raises(ReportError, match="README"):
        generate_report(
            results_dir=results_dir,
            figures_dir=figures_dir,
            readme_path=readme_md,
            lexicon_path=REPO_LEXICON,
        )


def test_cli_report_and_check_roundtrip(tmp_path: Path) -> None:
    results_dir, figures_dir, readme_md = _prepare_workspace(tmp_path)
    args = [
        "report",
        "--results-dir",
        str(results_dir),
        "--figures-dir",
        str(figures_dir),
        "--readme",
        str(readme_md),
        "--lexicon",
        str(REPO_LEXICON),
    ]

    assert cli_main([*args, "--check"]) == 1
    assert cli_main(args) == 0
    assert cli_main([*args, "--check"]) == 0


def test_readme_results_block_has_at_most_40_table_lines_and_links_detailed_md(tmp_path: Path) -> None:
    """Principle V: README results block must stay readable (<= 40 table lines); per-seed goes to docs/resultados.md."""
    # Check committed README.md directly
    committed_block = _extract_results_block(REPO_README.read_text(encoding="utf-8"))
    committed_table_lines = [ln for ln in committed_block.splitlines() if ln.strip().startswith("|")]
    assert len(committed_table_lines) <= MAX_README_TABLE_LINES, (
        f"README results block has {len(committed_table_lines)} table lines "
        f"(max {MAX_README_TABLE_LINES})"
    )

    # Also verify full generation against repo results/ and hardware/runs/
    figures_dir = tmp_path / "docs" / "figures"
    readme_md = tmp_path / "README.md"
    detailed_md_path = tmp_path / "docs" / "resultados.md"
    shutil.copyfile(REPO_README, readme_md)

    summary = generate_report(
        results_dir=REPO_ROOT / "results",
        figures_dir=figures_dir,
        readme_path=readme_md,
        lexicon_path=REPO_LEXICON,
        detailed_results_path=detailed_md_path,
        hardware_runs_dir=REPO_ROOT / "hardware" / "runs",
        check=False,
    )
    block = _extract_results_block(readme_md.read_text(encoding="utf-8"))
    table_lines = [ln for ln in block.splitlines() if ln.strip().startswith("|")]
    assert len(table_lines) <= MAX_README_TABLE_LINES, (
        f"Generated README results block has {len(table_lines)} table lines "
        f"(max {MAX_README_TABLE_LINES})"
    )
    assert "docs/figures/fig3_resultados.svg" in block
    assert "[docs/resultados.md](docs/resultados.md)" in block
    assert "±" in block
    if summary.n_hardware_runs > 0:
        assert "Backend | Job ID | n | Acurácia bal. | Pós-seleção" in block

    detailed_text = detailed_md_path.read_text(encoding="utf-8")
    detailed_table_lines = [ln for ln in detailed_text.splitlines() if ln.strip().startswith("|")]
    assert len(detailed_table_lines) > MAX_README_TABLE_LINES
