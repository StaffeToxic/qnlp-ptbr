"""Orchestrate SVG figures 1-3, README results block, docs/resultados.md, and --check validation."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
import statistics
from typing import Any, Mapping, Sequence

from qnlp_ptbr.grammar import load_lexicon
from qnlp_ptbr.report.figures import (
    DirtyResultError,
    FigureSpec,
    ReportError,
    load_results,
    render_fig1_pair_svg,
    render_fig2_diagram_circuit_svg,
    render_fig3_results_svg,
)
from qnlp_ptbr.results import README_RESULTS_END, README_RESULTS_START, read_result

MAX_README_TABLE_LINES = 40

_SPLIT_ORDER: dict[str, int] = {
    "standard": 0,
    "family_holdout": 1,
    "lexical_holdout": 2,
}

_MODEL_ORDER: dict[str, int] = {
    "bow_unigram": 0,
    "ngram_12": 1,
    "discocat_tensor": 2,
    "bigru": 3,
    "quantum_exact": 4,
    "quantum_shots": 5,
    "quantum_noisy": 6,
    "quantum_hardware": 7,
    "ablation_scrambled_structure": 8,
    "ablation_order_ignored": 9,
}


@dataclass(frozen=True)
class ReportSummary:
    """Summary returned by generate_report()."""

    figures: tuple[Path, ...]
    readme_path: Path | None
    n_results: int
    outdated: tuple[Path, ...] = ()
    detailed_results_path: Path | None = None
    n_hardware_runs: int = 0

    @property
    def is_up_to_date(self) -> bool:
        return len(self.outdated) == 0


def _fmt_num(val: Any, decimals: int = 3) -> str:
    if val is None:
        return "—"
    return f"{float(val):.{decimals}f}"


def _fmt_mean_std(values: Sequence[float], decimals: int = 3) -> str:
    mean_v = statistics.mean(values)
    std_v = statistics.stdev(values) if len(values) >= 2 else 0.0
    return f"{mean_v:.{decimals}f} ± {std_v:.{decimals}f}"


def _fmt_ci(ic_map: Mapping[str, Any], key: str = "balanced_accuracy") -> str:
    entry = ic_map.get(key)
    if not isinstance(entry, Mapping):
        return "—"
    return f"[{float(entry['lower']):.3f}, {float(entry['upper']):.3f}]"


def _fmt_ps_by_family(metadata: Mapping[str, Any]) -> str:
    ps_fam = metadata.get("taxa_pos_selecao_por_familia")
    if not isinstance(ps_fam, Mapping) or not ps_fam:
        return "—"
    return ", ".join(f"{k}: {float(v):.3f}" for k, v in sorted(ps_fam.items()))


def load_hardware_runs(hardware_runs_dir: str | Path) -> list[dict[str, Any]]:
    """Load validated result.json files from hardware/runs/*/result.json."""
    root = Path(hardware_runs_dir)
    if not root.is_dir():
        return []
    runs: list[dict[str, Any]] = []
    for path in sorted(root.glob("*/result.json")):
        payload = read_result(path)
        if payload.get("git_dirty"):
            raise DirtyResultError(
                f"Resultado de hardware com git_dirty=true recusado pelo relatório: {path}"
            )
        runs.append(payload)
    runs.sort(
        key=lambda r: (
            str(r.get("data", "")),
            str(r.get("backend", "")),
            str(r.get("job_id") or ""),
        )
    )
    return runs


def render_readme_results_block(
    results: Sequence[Mapping[str, Any]],
    fig3: FigureSpec,
    *,
    figure_rel_prefix: str = "docs/figures",
    hardware_runs: Sequence[Mapping[str, Any]] = (),
    detailed_results_rel_path: str = "docs/resultados.md",
) -> str:
    """Render a concise aggregated Markdown block for README (Principle V)."""
    fig_path = f"{figure_rel_prefix.rstrip('/')}/{fig3.filename}"
    lines: list[str] = [
        f"![{fig3.alt_text}]({fig_path})",
        "",
        f"*{fig3.caption}*",
        "",
        "| Modelo | Split | Origem | Sementes | Acurácia bal. (média ± dp) | Acurácia par (média ± dp) |",
        "|---|---|---|---:|---:|---:|",
    ]

    # Exclude auxiliary sensitivity runs from the main per-(model, split) summary table
    main_results = [r for r in results if str(r.get("experiment", "")) != "sensitivity"]
    grouped: dict[tuple[str, str], list[Mapping[str, Any]]] = defaultdict(list)
    for res in main_results:
        grouped[(str(res["split"]), str(res["modelo"]))].append(res)

    sorted_keys = sorted(
        grouped.keys(),
        key=lambda k: (
            _SPLIT_ORDER.get(k[0], 99),
            k[0],
            _MODEL_ORDER.get(k[1], 99),
            k[1],
        ),
    )

    for split_name, model_name in sorted_keys:
        group = grouped[(split_name, model_name)]
        origens = sorted({str(r["origem"]) for r in group})
        origem_str = ", ".join(origens)
        baccs = [float(r["metricas_globais"]["balanced_accuracy"]) for r in group]
        paccs = [float(r["metricas_globais"]["pair_accuracy"]) for r in group]
        lines.append(
            f"| `{model_name}` "
            f"| `{split_name}` "
            f"| `{origem_str}` "
            f"| {len(group)} "
            f"| {_fmt_mean_std(baccs, 3)} "
            f"| {_fmt_mean_std(paccs, 3)} |"
        )

    if hardware_runs:
        lines.extend(
            [
                "",
                "### Rodadas em hardware / simulador ruidoso",
                "",
                "| Backend | Job ID | n | Acurácia bal. | Pós-seleção |",
                "|---|---|---:|---:|---:|",
            ]
        )
        for run in hardware_runs:
            mg = run["metricas_globais"]
            job_id = str(run["job_id"]) if run.get("job_id") else "—"
            lines.append(
                f"| `{run['backend']}` "
                f"| `{job_id}` "
                f"| {run['n']} "
                f"| {_fmt_num(mg['balanced_accuracy'], 3)} "
                f"| {_fmt_num(run['taxa_pos_selecao'], 3)} |"
            )

    commits = sorted({str(r["git_commit"])[:10] for r in main_results})
    lines.append("")
    lines.append(
        f"Tabela completa por semente (com IC 95% e pós-seleção por família): "
        f"[{detailed_results_rel_path}]({detailed_results_rel_path})."
    )
    lines.append("")
    lines.append(
        f"Gerado automaticamente por `qnlp report` a partir de {len(main_results)} resultado(s) "
        f"principal(is) versionado(s) (commit(s): {', '.join(f'`{c}`' for c in commits)}, `git_dirty: false`)."
    )
    return "\n".join(lines).rstrip()


def render_detailed_results_md(
    results: Sequence[Mapping[str, Any]],
    *,
    hardware_runs: Sequence[Mapping[str, Any]] = (),
) -> str:
    """Render the full per-seed results table written to docs/resultados.md."""
    lines: list[str] = [
        "# Resultados completos por semente",
        "",
        "Tabela detalhada gerada automaticamente por `qnlp report` a partir dos JSONs versionados em `results/`.",
        "Para o resumo agregado por modelo e split, consulte o [README.md](../README.md).",
        "",
        "| Modelo | Split | Semente | Origem | Backend | Shots | Acurácia bal. | IC 95% | Acurácia par | F1 macro | Pós-seleção | n |",
        "|---|---|---:|---|---|---:|---:|---|---:|---:|---:|---:|",
    ]

    ps_notes: list[str] = []
    for res in results:
        mg = res["metricas_globais"]
        shots_str = str(res["shots"]) if res["shots"] is not None else "—"
        ps_str = _fmt_num(res["taxa_pos_selecao"], 3)
        lines.append(
            f"| `{res['modelo']}` "
            f"| `{res['split']}` "
            f"| {res['semente']} "
            f"| `{res['origem']}` "
            f"| `{res['backend']}` "
            f"| {shots_str} "
            f"| {_fmt_num(mg['balanced_accuracy'], 3)} "
            f"| {_fmt_ci(res['ic'], 'balanced_accuracy')} "
            f"| {_fmt_num(mg['pair_accuracy'], 3)} "
            f"| {_fmt_num(mg['f1_macro'], 3)} "
            f"| {ps_str} "
            f"| {res['n']} |"
        )
        fam_str = _fmt_ps_by_family(res.get("metadata") or {})
        if fam_str != "—":
            ps_notes.append(
                f"- `{res['modelo']}` (`{res['split']}`, `{res['origem']}`, seed `{res['semente']}`): {fam_str}"
            )

    if hardware_runs:
        lines.extend(
            [
                "",
                "## Rodadas em hardware / simulador ruidoso",
                "",
                "| Backend | Job ID | Origem | Shots | n | Acurácia bal. | Acurácia par | Pós-seleção |",
                "|---|---|---|---:|---:|---:|---:|---:|",
            ]
        )
        for run in hardware_runs:
            mg = run["metricas_globais"]
            job_id = str(run["job_id"]) if run.get("job_id") else "—"
            shots_str = str(run["shots"]) if run["shots"] is not None else "—"
            lines.append(
                f"| `{run['backend']}` "
                f"| `{job_id}` "
                f"| `{run['origem']}` "
                f"| {shots_str} "
                f"| {run['n']} "
                f"| {_fmt_num(mg['balanced_accuracy'], 3)} "
                f"| {_fmt_num(mg['pair_accuracy'], 3)} "
                f"| {_fmt_num(run['taxa_pos_selecao'], 3)} |"
            )

    if ps_notes:
        lines.append("")
        lines.append("## Taxa média de pós-seleção por família")
        lines.append("")
        lines.extend(ps_notes)

    commits = sorted({str(r["git_commit"])[:10] for r in results})
    lines.append("")
    lines.append(
        f"Gerado automaticamente por `qnlp report` a partir de {len(results)} resultado(s) "
        f"versionado(s) (commit(s): {', '.join(f'`{c}`' for c in commits)}, `git_dirty: false`)."
    )
    return "\n".join(lines).rstrip() + "\n"


def update_readme_text(readme_text: str, results_block: str) -> str:
    """Replace only the content between README_RESULTS_START and README_RESULTS_END."""
    normalized = readme_text.replace("\r\n", "\n")
    if normalized.count(README_RESULTS_START) != 1 or normalized.count(README_RESULTS_END) != 1:
        raise ReportError(
            f"README deve conter exatamente um {README_RESULTS_START} e um {README_RESULTS_END}."
        )
    start_idx = normalized.index(README_RESULTS_START)
    end_idx = normalized.index(README_RESULTS_END)
    if end_idx < start_idx:
        raise ReportError(
            f"{README_RESULTS_END} aparece antes de {README_RESULTS_START} no README."
        )
    before = normalized[: start_idx + len(README_RESULTS_START)]
    after = normalized[end_idx:]
    updated = f"{before}\n{results_block.strip()}\n{after}"
    if not updated.endswith("\n"):
        updated += "\n"
    return updated


def _relative_posix(target: Path, base_dir: Path) -> str:
    try:
        return target.resolve().relative_to(base_dir.resolve()).as_posix()
    except ValueError:
        return target.as_posix()


def generate_report(
    results_dir: str | Path = Path("results"),
    figures_dir: str | Path = Path("docs/figures"),
    readme_path: str | Path = Path("README.md"),
    lexicon_path: str | Path = Path("data/lexicon.yaml"),
    *,
    detailed_results_path: str | Path | None = None,
    hardware_runs_dir: str | Path | None = None,
    check: bool = False,
    require_results: bool = True,
) -> ReportSummary:
    """Generate (or verify via --check) Figures 1-3, README results block, and docs/resultados.md."""
    fig_dir = Path(figures_dir)
    rdm_path = Path(readme_path)
    res_dir = Path(results_dir)
    det_path = (
        Path(detailed_results_path)
        if detailed_results_path is not None
        else rdm_path.parent / "docs" / "resultados.md"
    )
    hw_dir = (
        Path(hardware_runs_dir)
        if hardware_runs_dir is not None
        else rdm_path.parent / "hardware" / "runs"
    )

    lexicon = load_lexicon(lexicon_path)
    fig1 = render_fig1_pair_svg()
    fig2 = render_fig2_diagram_circuit_svg(lexicon=lexicon)

    expected_files: list[tuple[Path, str]] = [
        (fig_dir / fig1.filename, fig1.svg_content),
        (fig_dir / fig2.filename, fig2.svg_content),
    ]
    figure_paths: list[Path] = [fig_dir / fig1.filename, fig_dir / fig2.filename]

    has_results = res_dir.is_dir() and any(res_dir.rglob("*.json"))
    results: list[dict[str, Any]] = []
    hardware_runs: list[dict[str, Any]] = []
    updated_readme_path: Path | None = None
    updated_detailed_path: Path | None = None

    if has_results or require_results:
        results = load_results(res_dir)
        hardware_runs = load_hardware_runs(hw_dir)
        fig3 = render_fig3_results_svg(results)
        f3_path = fig_dir / fig3.filename
        expected_files.append((f3_path, fig3.svg_content))
        figure_paths.append(f3_path)

        if not rdm_path.exists():
            raise ReportError(f"Arquivo README não encontrado: {rdm_path}")
        fig_prefix = _relative_posix(fig_dir, rdm_path.parent)
        detailed_rel = _relative_posix(det_path, rdm_path.parent)
        block = render_readme_results_block(
            results,
            fig3,
            figure_rel_prefix=fig_prefix,
            hardware_runs=hardware_runs,
            detailed_results_rel_path=detailed_rel,
        )
        current_readme = rdm_path.read_text(encoding="utf-8")
        updated_readme = update_readme_text(current_readme, block)
        expected_files.append((rdm_path, updated_readme))
        updated_readme_path = rdm_path

        detailed_md = render_detailed_results_md(results, hardware_runs=hardware_runs)
        expected_files.append((det_path, detailed_md))
        updated_detailed_path = det_path

    if check:
        outdated: list[Path] = []
        for path, expected_content in expected_files:
            if not path.exists():
                outdated.append(path)
                continue
            actual = path.read_text(encoding="utf-8").replace("\r\n", "\n")
            if actual != expected_content:
                outdated.append(path)
        return ReportSummary(
            figures=tuple(figure_paths),
            readme_path=updated_readme_path,
            n_results=len(results),
            outdated=tuple(outdated),
            detailed_results_path=updated_detailed_path,
            n_hardware_runs=len(hardware_runs),
        )

    fig_dir.mkdir(parents=True, exist_ok=True)
    for path, content in expected_files:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)

    return ReportSummary(
        figures=tuple(figure_paths),
        readme_path=updated_readme_path,
        n_results=len(results),
        outdated=(),
        detailed_results_path=updated_detailed_path,
        n_hardware_runs=len(hardware_runs),
    )
