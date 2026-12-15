"""Generate deterministic Okabe-Ito SVG figures (Figures 1-3, research D9)."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from html import escape
import io
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from qnlp_ptbr.circuits import CircuitConfig, CircuitRecord, sentence_to_circuit
from qnlp_ptbr.grammar import Lexicon, load_lexicon
from qnlp_ptbr.results import read_result

# Colorblind-safe Okabe-Ito palette (research D9 / R5d)
OKABE_ITO_ROLES: dict[str, str] = {
    "sujeito": "#0072B2",      # blue
    "verbo": "#E69F00",        # orange/amber
    "objeto": "#009E73",       # bluish green
    "negacao": "#D55E00",      # vermilion
    "modificador": "#CC79A7",  # reddish purple
}

OKABE_ITO_ORIGINS: dict[str, tuple[str, str, str]] = {
    "exato": ("#0072B2", "", "Simulador exato"),
    "shots": ("#009E73", "//", "Simulador com shots"),
    "ruidoso": ("#E69F00", "..", "Simulador ruidoso"),
    "hardware": ("#D55E00", "xx", "Hardware IBM"),
}


class ReportError(ValueError):
    """Raised when report or figure generation cannot proceed."""


class DirtyResultError(ReportError):
    """Raised when a result JSON was recorded with git_dirty=true (Principle III)."""


@dataclass(frozen=True)
class FigureSpec:
    """Generated SVG figure along with its accessible alt text and caption."""

    filename: str
    svg_content: str
    alt_text: str
    caption: str


def load_results(results_dir: str | Path) -> list[dict[str, Any]]:
    """Load and validate all result JSON files under results_dir using qnlp_ptbr.results.read_result.

    Refuses any result whose ``git_dirty`` is True (Principle III).
    Returns results in deterministic order by (experiment, split, modelo, origem, semente).
    """
    base = Path(results_dir)
    if not base.exists() or not base.is_dir():
        raise ReportError(f"Diretório de resultados não encontrado: {base}")

    json_files = sorted(
        base.rglob("*.json"),
        key=lambda p: p.relative_to(base).as_posix(),
    )
    if not json_files:
        raise ReportError(f"Nenhum arquivo de resultado (*.json) encontrado em: {base}")

    results: list[dict[str, Any]] = []
    for path in json_files:
        data = read_result(path)
        if data["git_dirty"] is True:
            raise DirtyResultError(
                f"Resultado recusado por git_dirty=true: {path} "
                f"(experimento={data['experiment']!r}, modelo={data['modelo']!r}). "
                "Resultados em árvore suja não podem ser publicados (Princípio III)."
            )
        results.append(data)

    results.sort(
        key=lambda r: (
            str(r["experiment"]),
            str(r["split"]),
            str(r["modelo"]),
            str(r["origem"]),
            int(r["semente"]),
        )
    )
    return results


def render_fig1_pair_svg(
    sentence_a: str = "Ana ajuda Bia",
    sentence_b: str = "Bia ajuda Ana",
) -> FigureSpec:
    """Render Figure 1: contrastive minimal pair with Okabe-Ito colored grammatical roles."""
    tokens_a = sentence_a.split()
    tokens_b = sentence_b.split()
    if len(tokens_a) != 3 or len(tokens_b) != 3:
        raise ReportError("Figura 1 espera duas frases SVO de 3 palavras.")

    c_subj = OKABE_ITO_ROLES["sujeito"]
    c_verb = OKABE_ITO_ROLES["verbo"]
    c_obj = OKABE_ITO_ROLES["objeto"]

    def _card(x: int, y: int, word: str, role: str, ptype: str, fill: str, text_color: str = "#ffffff") -> str:
        return (
            f'  <rect x="{x}" y="{y}" width="130" height="62" rx="10" fill="{fill}" />\n'
            f'  <text x="{x + 65}" y="{y + 26}" text-anchor="middle" font-size="16" font-weight="bold" fill="{text_color}">{escape(word)}</text>\n'
            f'  <text x="{x + 65}" y="{y + 44}" text-anchor="middle" font-size="11" fill="{text_color}">{escape(role)} ({escape(ptype)})</text>\n'
        )

    svg = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 820 320" width="820" height="320" '
        'font-family="DejaVu Sans, Arial, sans-serif">\n'
        '  <title>Par mínimo contrastivo com papéis gramaticais coloridos</title>\n'
        '  <desc>Comparação entre "Ana ajuda Bia" e "Bia ajuda Ana": mesmas palavras com papéis de sujeito e objeto invertidos na paleta Okabe-Ito.</desc>\n'
        '  <defs>\n'
        '    <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">\n'
        '      <path d="M 0 1 L 10 5 L 0 9 z" fill="#334155" />\n'
        '    </marker>\n'
        '  </defs>\n'
        '  <rect x="0" y="0" width="820" height="320" fill="#ffffff" />\n'
        '  <text x="410" y="28" text-anchor="middle" font-size="16" font-weight="bold" fill="#0f172a">'
        'Par mínimo contrastivo: mesmas palavras, papéis invertidos</text>\n'
        '  <rect x="24" y="46" width="772" height="98" rx="12" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2" />\n'
        '  <text x="42" y="70" font-size="12" font-weight="bold" fill="#0f172a">Frase A (classe 1 — relação canônica)</text>\n'
        + _card(42, 78, tokens_a[0], "Sujeito", "n", c_subj)
        + '  <line x1="176" y1="109" x2="212" y2="109" stroke="#334155" stroke-width="2" marker-end="url(#arrow)" />\n'
        + _card(218, 78, tokens_a[1], "Verbo", "n.r · s · n.l", c_verb, "#0f172a")
        + '  <line x1="352" y1="109" x2="388" y2="109" stroke="#334155" stroke-width="2" marker-end="url(#arrow)" />\n'
        + _card(394, 78, tokens_a[2], "Objeto", "n", c_obj)
        + f'  <text x="550" y="102" font-size="12" font-weight="bold" fill="#0f172a">Ação: {escape(tokens_a[0])} → {escape(tokens_a[2])}</text>\n'
        + '  <text x="550" y="122" font-size="11" fill="#475569">BoW vê o mesmo vetor nas duas frases</text>\n'
        + '  <rect x="24" y="158" width="772" height="98" rx="12" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2" />\n'
        + '  <text x="42" y="182" font-size="12" font-weight="bold" fill="#0f172a">Frase B (classe 0 — papéis invertidos)</text>\n'
        + _card(42, 190, tokens_b[0], "Sujeito", "n", c_subj)
        + '  <line x1="176" y1="221" x2="212" y2="221" stroke="#334155" stroke-width="2" marker-end="url(#arrow)" />\n'
        + _card(218, 190, tokens_b[1], "Verbo", "n.r · s · n.l", c_verb, "#0f172a")
        + '  <line x1="352" y1="221" x2="388" y2="221" stroke="#334155" stroke-width="2" marker-end="url(#arrow)" />\n'
        + _card(394, 190, tokens_b[2], "Objeto", "n", c_obj)
        + f'  <text x="550" y="214" font-size="12" font-weight="bold" fill="#0f172a">Ação: {escape(tokens_b[0])} → {escape(tokens_b[2])}</text>\n'
        + '  <text x="550" y="234" font-size="11" fill="#475569">DisCoCat conecta os blocos em fios trocados</text>\n'
        # Palette legend
        + f'  <rect x="120" y="276" width="14" height="14" rx="3" fill="{c_subj}" />\n'
        + '  <text x="140" y="288" font-size="11" fill="#0f172a">Sujeito (n)</text>\n'
        + f'  <rect x="260" y="276" width="14" height="14" rx="3" fill="{c_verb}" />\n'
        + '  <text x="280" y="288" font-size="11" fill="#0f172a">Verbo (n.r · s · n.l)</text>\n'
        + f'  <rect x="440" y="276" width="14" height="14" rx="3" fill="{c_obj}" />\n'
        + '  <text x="460" y="288" font-size="11" fill="#0f172a">Objeto (n)</text>\n'
        + f'  <rect x="570" y="276" width="14" height="14" rx="3" fill="{OKABE_ITO_ROLES["negacao"]}" />\n'
        + '  <text x="590" y="288" font-size="11" fill="#0f172a">Negação</text>\n'
        + f'  <rect x="670" y="276" width="14" height="14" rx="3" fill="{OKABE_ITO_ROLES["modificador"]}" />\n'
        + '  <text x="690" y="288" font-size="11" fill="#0f172a">Modificador</text>\n'
        + '</svg>\n'
    )

    alt_text = (
        f'Par mínimo contrastivo "{sentence_a}" versus "{sentence_b}" com papéis gramaticais '
        "coloridos na paleta Okabe-Ito: sujeito em azul, verbo em laranja e objeto em verde."
    )
    caption = (
        f'Par mínimo "{sentence_a}" vs. "{sentence_b}". Observe que as palavras são idênticas, '
        "mas os papéis de sujeito (azul) e objeto (verde) trocam de posição."
    )
    return FigureSpec(
        filename="fig1_par_exemplo.svg",
        svg_content=svg,
        alt_text=alt_text,
        caption=caption,
    )


def render_fig2_diagram_circuit_svg(
    sentence: str = "Ana ajuda Bia",
    lexicon: Lexicon | None = None,
) -> FigureSpec:
    """Render Figure 2: Okabe-Ito pregroup diagram side-by-side with its compiled IQP circuit."""
    lex = lexicon if lexicon is not None else load_lexicon()
    outcome = sentence_to_circuit(sentence, lex, CircuitConfig(max_qubits=10))
    if not isinstance(outcome, CircuitRecord):
        raise ReportError(f"Não foi possível compilar '{sentence}' para Figura 2: {outcome.reason}")

    rec = outcome
    syms = sorted(rec.circuit.free_symbols, key=str)
    bound_c = rec.circuit.lambdify(*syms)(*([0.25] * len(syms)))
    tk_c = bound_c.to_tk()
    n_qubits = int(tk_c.n_qubits)
    post_sel = dict(tk_c.post_selection)
    gate_cmds = [cmd for cmd in tk_c.get_commands() if "Measure" not in str(cmd.op)]

    c_subj = OKABE_ITO_ROLES["sujeito"]
    c_verb = OKABE_ITO_ROLES["verbo"]
    c_obj = OKABE_ITO_ROLES["objeto"]
    c_mod = OKABE_ITO_ROLES["modificador"]

    tokens = sentence.split()
    subj_word = tokens[0] if len(tokens) >= 1 else "Ana"
    verb_word = tokens[1] if len(tokens) >= 2 else "ajuda"
    obj_word = tokens[2] if len(tokens) >= 3 else "Bia"

    # Left panel (x: 20..390): Pregroup diagram with Okabe-Ito boxes and Bézier cups
    left_parts = [
        '  <rect x="20" y="48" width="370" height="270" rx="12" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2" />',
        '  <text x="205" y="72" text-anchor="middle" font-size="13" font-weight="bold" fill="#0f172a">1. Diagrama de pregroup</text>',
        # Word boxes
        f'  <rect x="44" y="96" width="84" height="40" rx="8" fill="{c_subj}" />',
        f'  <text x="86" y="121" text-anchor="middle" font-size="13" font-weight="bold" fill="#ffffff">{escape(subj_word)}</text>',
        f'  <rect x="148" y="96" width="114" height="40" rx="8" fill="{c_verb}" />',
        f'  <text x="205" y="121" text-anchor="middle" font-size="13" font-weight="bold" fill="#0f172a">{escape(verb_word)}</text>',
        f'  <rect x="282" y="96" width="84" height="40" rx="8" fill="{c_obj}" />',
        f'  <text x="324" y="121" text-anchor="middle" font-size="13" font-weight="bold" fill="#ffffff">{escape(obj_word)}</text>',
        # Type labels
        '  <text x="86" y="152" text-anchor="middle" font-size="11" fill="#334155">n</text>',
        '  <text x="170" y="152" text-anchor="middle" font-size="11" fill="#334155">n.r</text>',
        '  <text x="205" y="152" text-anchor="middle" font-size="11" font-weight="bold" fill="#0f172a">s</text>',
        '  <text x="240" y="152" text-anchor="middle" font-size="11" fill="#334155">n.l</text>',
        '  <text x="324" y="152" text-anchor="middle" font-size="11" fill="#334155">n</text>',
        # Cups (Bézier curves)
        f'  <path d="M 86 158 C 86 226, 170 226, 170 158" fill="none" stroke="{c_subj}" stroke-width="2.5" />',
        f'  <path d="M 240 158 C 240 226, 324 226, 324 158" fill="none" stroke="{c_obj}" stroke-width="2.5" />',
        '  <text x="128" y="226" text-anchor="middle" font-size="10" fill="#475569">cup(n, n.r)</text>',
        '  <text x="282" y="226" text-anchor="middle" font-size="10" fill="#475569">cup(n.l, n)</text>',
        # Open sentence wire s
        f'  <line x1="205" y1="158" x2="205" y2="278" stroke="{c_verb}" stroke-width="3" />',
        '  <circle cx="205" cy="284" r="12" fill="#0f172a" />',
        '  <text x="205" y="288" text-anchor="middle" font-size="11" font-weight="bold" fill="#ffffff">s</text>',
        '  <text x="205" y="309" text-anchor="middle" font-size="10" fill="#475569">fio de sentença (saída)</text>',
    ]

    # Right panel (x: 416..940): Quantum circuit drawn directly from tk_c commands
    right_x0 = 416
    right_w = 524
    wire_x_start = 468
    wire_x_end = 890
    wire_y_base = 118
    wire_y_step = 62

    right_parts = [
        f'  <rect x="{right_x0}" y="48" width="{right_w}" height="270" rx="12" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2" />',
        f'  <text x="{right_x0 + right_w // 2}" y="72" text-anchor="middle" font-size="13" font-weight="bold" fill="#0f172a">'
        f'2. Circuito IQP compilado ({n_qubits} qubits, {len(rec.symbols)} parâmetros)</text>',
    ]

    # Draw qubit wires and initial |0> / final post-selection or measurement badges
    for q in range(n_qubits):
        wy = wire_y_base + q * wire_y_step
        right_parts.append(
            f'  <text x="442" y="{wy + 4}" text-anchor="middle" font-size="11" font-weight="bold" fill="#0f172a">q{q} |0⟩</text>'
        )
        right_parts.append(
            f'  <line x1="{wire_x_start}" y1="{wy}" x2="{wire_x_end}" y2="{wy}" stroke="#64748b" stroke-width="1.8" />'
        )
        if q in post_sel:
            right_parts.append(
                f'  <rect x="{wire_x_end - 4}" y="{wy - 14}" width="40" height="28" rx="6" fill="#334155" />'
            )
            right_parts.append(
                f'  <text x="{wire_x_end + 16}" y="{wy + 4}" text-anchor="middle" font-size="11" font-weight="bold" fill="#ffffff">⟨{post_sel[q]}|</text>'
            )
        else:
            right_parts.append(
                f'  <rect x="{wire_x_end - 4}" y="{wy - 14}" width="40" height="28" rx="6" fill="{c_verb}" />'
            )
            right_parts.append(
                f'  <text x="{wire_x_end + 16}" y="{wy + 4}" text-anchor="middle" font-size="11" font-weight="bold" fill="#0f172a">M (s)</text>'
            )

    # Place compiled gates in time columns (greedy non-overlapping slot allocation)
    qubit_next_col = [0] * n_qubits
    placed: list[tuple[int, str, list[int]]] = []
    for cmd in gate_cmds:
        op_name = cmd.op.type.name
        q_idxs = [q.index[0] for q in cmd.qubits]
        lo, hi = min(q_idxs), max(q_idxs)
        col = max(qubit_next_col[lo : hi + 1])
        placed.append((col, op_name, q_idxs))
        for qi in range(lo, hi + 1):
            qubit_next_col[qi] = col + 1

    n_cols = max((col for col, _, _ in placed), default=0) + 1
    usable_w = (wire_x_end - 22) - (wire_x_start + 16)
    col_step = usable_w / max(n_cols, 1)

    for col, op_name, q_idxs in placed:
        cx = wire_x_start + 16 + (col + 0.5) * col_step
        if len(q_idxs) == 2:
            y0 = wire_y_base + q_idxs[0] * wire_y_step
            y1 = wire_y_base + q_idxs[1] * wire_y_step
            right_parts.append(
                f'  <line x1="{cx:.1f}" y1="{y0}" x2="{cx:.1f}" y2="{y1}" stroke="{c_verb}" stroke-width="2.2" />'
            )
            right_parts.append(
                f'  <circle cx="{cx:.1f}" cy="{y0}" r="5" fill="{c_verb}" />'
            )
            right_parts.append(
                f'  <rect x="{cx - 17:.1f}" y="{y1 - 13}" width="34" height="26" rx="5" fill="{c_verb}" stroke="#ffffff" stroke-width="1" />'
            )
            right_parts.append(
                f'  <text x="{cx:.1f}" y="{y1 + 4}" text-anchor="middle" font-size="10" font-weight="bold" fill="#0f172a">{escape(op_name)}</text>'
            )
        else:
            q0 = q_idxs[0]
            wy = wire_y_base + q0 * wire_y_step
            if op_name == "H":
                fill, fg = c_mod, "#ffffff"
            elif q0 == 0:
                fill, fg = c_subj, "#ffffff"
            elif q0 == n_qubits - 1:
                fill, fg = c_obj, "#ffffff"
            else:
                fill, fg = c_verb, "#0f172a"
            right_parts.append(
                f'  <rect x="{cx - 15:.1f}" y="{wy - 13}" width="30" height="26" rx="5" fill="{fill}" stroke="#ffffff" stroke-width="1" />'
            )
            right_parts.append(
                f'  <text x="{cx:.1f}" y="{wy + 4}" text-anchor="middle" font-size="10" font-weight="bold" fill="{fg}">{escape(op_name)}</text>'
            )

    right_parts.append(
        f'  <text x="{right_x0 + right_w // 2}" y="305" text-anchor="middle" font-size="10" fill="#475569">'
        f'RemoveCupsRewriter + IQPAnsatz · pós-seleção em q{sorted(post_sel.keys())} (⟨0|), leitura em q{[q for q in range(n_qubits) if q not in post_sel]}</text>'
    )

    svg = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 340" width="960" height="340" '
        'font-family="DejaVu Sans, Arial, sans-serif">\n'
        f'  <title>Diagrama de pregroup e circuito quântico IQP para "{escape(sentence)}"</title>\n'
        f'  <desc>Painel comparando o diagrama gramatical colorido de "{escape(sentence)}" à esquerda e o circuito IQP equivalente ({n_qubits} qubits) à direita, na paleta Okabe-Ito.</desc>\n'
        '  <rect x="0" y="0" width="960" height="340" fill="#ffffff" />\n'
        f'  <text x="480" y="28" text-anchor="middle" font-size="16" font-weight="bold" fill="#0f172a">'
        f'Da frase ao circuito: "{escape(sentence)}"</text>\n'
        + "\n".join(left_parts)
        + "\n"
        + "\n".join(right_parts)
        + "\n</svg>\n"
    )

    alt_text = (
        f'Painel lado a lado mostrando o diagrama de pregroup de "{sentence}" (sujeito em azul, '
        f"verbo em laranja, objeto em verde) e o circuito quântico IQP compilado ({n_qubits} qubits "
        f"e {len(rec.symbols)} parâmetros) com pós-seleção."
    )
    caption = (
        f'Conversão de "{sentence}" em circuito IQP ({n_qubits} qubits, {len(rec.symbols)} parâmetros). '
        "Observe que as cores dos papéis gramaticais (Okabe-Ito) correspondem aos blocos de portas nos fios do circuito."
    )
    return FigureSpec(
        filename="fig2_diagrama_circuito.svg",
        svg_content=svg,
        alt_text=alt_text,
        caption=caption,
    )


def render_fig3_results_svg(results: Sequence[Mapping[str, Any]]) -> FigureSpec:
    """Render Figure 3: balanced accuracy by family with 95% CI and explicit origin (D9)."""
    if not results:
        raise ReportError("Lista de resultados vazia para Figura 3.")

    # Group by (modelo, origem) to aggregate across seeds if multiple seeds exist
    grouped: dict[tuple[str, str], list[Mapping[str, Any]]] = defaultdict(list)
    families_set: set[str] = set()
    for res in results:
        key = (str(res["modelo"]), str(res["origem"]))
        grouped[key].append(res)
        for fam in res["metricas_por_familia"].keys():
            families_set.add(str(fam))

    series_keys = sorted(grouped.keys())
    categories = ["global"] + sorted(families_set)
    cat_labels = ["Global"] + [f.replace("+", " +\n") for f in sorted(families_set)]

    n_cats = len(categories)
    n_series = len(series_keys)

    rc_overrides = {
        "svg.hashsalt": "qnlp-ptbr-report",
        "svg.fonttype": "none",
        "font.family": "DejaVu Sans",
        "axes.edgecolor": "#cbd5e1",
        "axes.linewidth": 0.8,
    }

    import matplotlib
    from matplotlib.backends.backend_svg import FigureCanvasSVG
    from matplotlib.figure import Figure

    with matplotlib.rc_context(rc_overrides):
        fig_w = max(8.2, 1.5 * n_cats + 2.0)
        fig = Figure(figsize=(fig_w, 4.8), dpi=100)
        FigureCanvasSVG(fig)
        fig.patch.set_facecolor("#ffffff")
        ax = fig.add_subplot(1, 1, 1)
        ax.set_facecolor("#f8fafc")
        ax.grid(True, axis="y", linestyle="--", linewidth=0.6, color="#cbd5e1", alpha=0.85)
        ax.set_axisbelow(True)

        x = np.arange(n_cats, dtype=np.float64)
        total_w = 0.78
        bar_w = total_w / max(n_series, 1)

        # Distinct Okabe-Ito color list for multiple models sharing an origin
        model_palette = [
            "#0072B2",
            "#009E73",
            "#E69F00",
            "#D55E00",
            "#CC79A7",
            "#56B4E9",
            "#000000",
        ]

        for s_idx, (modelo, origem) in enumerate(series_keys):
            items = grouped[(modelo, origem)]
            orig_color, hatch, orig_label = OKABE_ITO_ORIGINS.get(
                origem, ("#4b5563", "", origem)
            )
            # Use origin color for quantum/hardware variants; palette for multiple exact baselines
            color = orig_color if origem != "exato" else model_palette[s_idx % len(model_palette)]

            heights: list[float] = []
            err_low: list[float] = []
            err_high: list[float] = []

            for cat in categories:
                if cat == "global":
                    vals = [float(r["metricas_globais"]["balanced_accuracy"]) for r in items]
                    mean_v = float(np.mean(vals))
                    if len(items) == 1 and "balanced_accuracy" in items[0]["ic"]:
                        ci = items[0]["ic"]["balanced_accuracy"]
                        lo = max(0.0, mean_v - float(ci["lower"]))
                        hi = max(0.0, float(ci["upper"]) - mean_v)
                    else:
                        sd = float(np.std(vals, ddof=1)) if len(vals) >= 2 else 0.0
                        lo, hi = sd, sd
                else:
                    vals = [
                        float(r["metricas_por_familia"][cat]["balanced_accuracy"])
                        for r in items
                        if cat in r["metricas_por_familia"]
                    ]
                    mean_v = float(np.mean(vals)) if vals else 0.0
                    sd = float(np.std(vals, ddof=1)) if len(vals) >= 2 else 0.0
                    lo, hi = sd, sd
                heights.append(mean_v)
                err_low.append(lo)
                err_high.append(hi)

            offset = (s_idx - (n_series - 1) / 2.0) * bar_w
            legend_label = f"{modelo} [{orig_label}]"
            ax.bar(
                x + offset,
                heights,
                width=bar_w * 0.92,
                color=color,
                hatch=hatch,
                edgecolor="#ffffff",
                linewidth=0.8,
                yerr=[err_low, err_high],
                capsize=3,
                error_kw={"ecolor": "#0f172a", "elinewidth": 1.0},
                label=legend_label,
                zorder=3,
            )

        ax.axhline(0.5, color="#64748b", linestyle=":", linewidth=1.2, zorder=2, label="Acaso (0,50)")
        ax.set_xticks(x)
        ax.set_xticklabels(cat_labels, fontsize=9, color="#0f172a")
        ax.set_ylim(0.0, 1.08)
        ax.set_ylabel("Acurácia balanceada", fontsize=10, color="#0f172a")
        ax.set_xlabel("Escopo / família de construção", fontsize=10, color="#0f172a")

        experiments = sorted({str(r["experiment"]) for r in results})
        splits = sorted({str(r["split"]) for r in results})
        ax.set_title(
            f"Acurácia balanceada por família — {', '.join(experiments)} (split: {', '.join(splits)})",
            fontsize=11,
            fontweight="bold",
            color="#0f172a",
        )
        ax.legend(
            loc="upper center",
            bbox_to_anchor=(0.5, -0.18),
            ncol=min(3, n_series + 1),
            fontsize=8.5,
            frameon=True,
            facecolor="#ffffff",
            edgecolor="#cbd5e1",
        )
        fig.tight_layout()

        buf = io.StringIO()
        fig.savefig(
            buf,
            format="svg",
            metadata={"Date": None, "Creator": "qnlp-ptbr"},
        )
        svg_text = buf.getvalue().replace("\r\n", "\n")
        if not svg_text.endswith("\n"):
            svg_text += "\n"

    origins_present = sorted({str(r["origem"]) for r in results})
    alt_text = (
        f"Gráfico de barras de acurácia balanceada global e por família comparando {n_series} "
        f"séries de modelos ({', '.join(origins_present)}) com intervalos de confiança e linha de acaso em 0,50."
    )
    caption = (
        f"Desempenho por família com incerteza (IC 95% no global) e origem explícita "
        f"({', '.join(origins_present)}). Observe a comparação honesta entre modelos quânticos e baselines clássicos "
        "acima da linha pontilhada de acaso (0,50)."
    )
    return FigureSpec(
        filename="fig3_resultados.svg",
        svg_content=svg_text,
        alt_text=alt_text,
        caption=caption,
    )
