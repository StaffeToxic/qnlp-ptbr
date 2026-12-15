"""Report and figure generation (Okabe-Ito SVGs 1-3 and README results block, D9)."""

from qnlp_ptbr.report.figures import (
    OKABE_ITO_ORIGINS,
    OKABE_ITO_ROLES,
    DirtyResultError,
    FigureSpec,
    ReportError,
    load_results,
    render_fig1_pair_svg,
    render_fig2_diagram_circuit_svg,
    render_fig3_results_svg,
)
from qnlp_ptbr.report.readme import (
    MAX_README_TABLE_LINES,
    ReportSummary,
    generate_report,
    load_hardware_runs,
    render_detailed_results_md,
    render_readme_results_block,
    update_readme_text,
)

__all__ = [
    "DirtyResultError",
    "FigureSpec",
    "MAX_README_TABLE_LINES",
    "OKABE_ITO_ORIGINS",
    "OKABE_ITO_ROLES",
    "ReportError",
    "ReportSummary",
    "generate_report",
    "load_hardware_runs",
    "load_results",
    "render_detailed_results_md",
    "render_fig1_pair_svg",
    "render_fig2_diagram_circuit_svg",
    "render_fig3_results_svg",
    "render_readme_results_block",
    "update_readme_text",
]
