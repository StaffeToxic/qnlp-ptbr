"""Generate offline SVGs for IBM hardware jobs from their saved artifacts."""

from collections import defaultdict
from html import escape
from io import StringIO
from pathlib import Path
import sys

from matplotlib import rc_context
from matplotlib.figure import Figure
import numpy as np
from qiskit.quantum_info import Statevector
import rustworkx as rx

from qnlp_ptbr.report.figures import OKABE_ITO_ORIGINS

from .fetch_job_metadata import physical_qubits, read_circuit, read_json, validate_job_metadata
from .freeze import sha256_file
from .noisy import evaluate_postselected_counts


BLUE = OKABE_ITO_ORIGINS["exato"][0]
ORANGE = OKABE_ITO_ORIGINS["hardware"][0]


def ideal_probabilities(circuit):
    """Exhaustively branch on measurements, preserving classical bit overwrites."""
    indices = np.arange(2 ** circuit.num_qubits)
    branches = [(0, Statevector.from_int(0, 2 ** circuit.num_qubits))]
    for item in circuit.data:
        name = item.operation.name
        qubits = [circuit.find_bit(bit).index for bit in item.qubits]
        if name == "barrier":
            continue
        if name != "measure":
            branches = [(bits, state.evolve(item.operation, qargs=qubits)) for bits, state in branches]
            continue

        target = 1 << circuit.find_bit(item.clbits[0]).index
        mask = (indices >> qubits[0]) & 1
        measured = []
        for bits, state in branches:
            for outcome in (0, 1):
                projected = np.where(mask == outcome, state.data, 0)
                if np.any(projected):
                    measured.append(((bits & ~target) | (outcome * target), Statevector(projected)))
        branches = measured

    distribution = defaultdict(float)
    for bits, state in branches:
        distribution[format(bits, f"0{circuit.num_clbits}b")] += float(np.vdot(state.data, state.data).real)
    return dict(distribution)


def _conditional(distribution, entry):
    selection = {int(bit): value for bit, value in entry["post_selection"].items()}
    output, = entry["open_bits"]
    probabilities = [0.0, 0.0]
    for bits, probability in distribution.items():
        if all(int(bits[-1 - bit]) == value for bit, value in selection.items()):
            probabilities[int(bits[-1 - output])] += probability
    total = sum(probabilities)
    return ([p / total for p in probabilities] if total else None), total


def _histogram(pair, logical, entries, shots):
    fig = Figure(figsize=(9, 3.7), layout="constrained")
    axes = fig.subplots(1, 2, sharey=True)
    for item, ax in zip(pair, axes, strict=True):
        item_id = item["item_id"]
        entry = entries[item_id]
        counts = evaluate_postselected_counts(
            item["raw_counts"], n_clbits=entry["n_clbits"],
            post_selection=entry["post_selection"], open_bits=entry["open_bits"], shots=shots,
        )
        valid = counts["valid_shots"]
        hardware = [counts["class_counts"][str(i)] / valid for i in range(2)] if valid else None
        ideal, survival = _conditional(ideal_probabilities(logical[item_id]), entry)
        for offset, values, color, label in (
            (-0.19, hardware, ORANGE, "Hardware IBM"), (0.19, ideal, BLUE, "Simulação ideal"),
        ):
            if values is not None:
                ax.bar(np.arange(2) + offset, values, width=0.34, color=color, label=label)
        ax.set_title(item["frase"])
        ax.set_xticks([0, 1], ["Falsa (0)", "Verdadeira (1)"])
        ax.set_ylim(0, 1.1)
        ax.set_xlabel(f"Pós-seleção: IBM {valid}/{shots} · ideal {survival:.1%}")
        if ax.get_legend_handles_labels()[0]:
            ax.legend(loc="upper center", fontsize=8)
    axes[0].set_ylabel("Probabilidade após pós-seleção")
    return fig


def _circuit_columns(circuit):
    """Place operations in order, keeping wires spanned by multi-qubit gates free."""
    used = sorted(physical_qubits(circuit))
    rows = {bit: index for index, bit in enumerate(used)}
    next_column = [0] * len(used)
    classical_columns = {}
    operations = []
    for item in circuit.data:
        if item.operation.name == "barrier":
            continue
        wires = [rows[circuit.find_bit(bit).index] for bit in item.qubits]
        positions = range(min(wires), max(wires) + 1)
        classical = [circuit.find_bit(bit).index for bit in item.clbits]
        col = max([next_column[i] for i in positions]
                  + [classical_columns.get(bit, 0) for bit in classical])
        for row in positions:
            next_column[row] = col + 1
        for bit in classical:
            classical_columns[bit] = col + 1
        operations.append((col, wires, item.operation, classical))
    return used, operations, max(next_column)


def _circuit_figure(logical, transpiled, sentence):
    panels = [_circuit_columns(circuit) for circuit in (logical, transpiled)]
    fig = Figure(figsize=(sum(panel[2] for panel in panels) * 0.54 + 2, 4.2),
                 layout="constrained")
    fig.suptitle(sentence)
    axes = fig.subplots(1, 2, gridspec_kw={"width_ratios": [panel[2] for panel in panels]})
    for ax, (used, operations, width), prefix, title, color in zip(
        axes, panels, ("q", "físico"), ("Circuito lógico", "Circuito transpilado"),
        (BLUE, ORANGE), strict=True,
    ):
        ax.set_title(title)
        for row, bit in enumerate(used):
            ax.hlines(row, -0.5, width - 0.5, color="#999999", linewidth=0.8)
            ax.text(-0.6, row, f"{prefix} {bit}", va="center", ha="right", fontsize=8)
        for col, wires, operation, classical in operations:
            if len(wires) > 1:
                ax.vlines(col, min(wires), max(wires), colors=color, linewidth=1.5)
                ax.scatter([col] * len(wires), wires, color=color, s=12, zorder=3)
            name = operation.name
            if classical:
                name = f"med. c{classical[0]}"
            elif operation.params:
                name += "\n" + ", ".join(f"{float(value):.2f}" for value in operation.params)
            ax.text(col, wires[-1], name, ha="center", va="center", fontsize=6,
                    color="white", bbox={"boxstyle": "round,pad=0.2", "fc": color, "ec": "none"})
        ax.set_xlim(-1.7, width - 0.4)
        ax.set_ylim(len(used) - 0.5, -0.5)
        ax.axis("off")
    return fig


def _map(data):
    topology = data["topology"]
    graph = rx.PyGraph(multigraph=False)
    graph.add_nodes_from(range(topology["num_qubits"]))
    edges = sorted({tuple(sorted(edge)) for edge in topology["coupling_map"]})
    graph.add_edges_from_no_data(edges)
    position = rx.spring_layout(graph, seed=42, num_iter=250)
    fig = Figure(figsize=(9, 7), layout="constrained")
    ax = fig.subplots()
    for a, b in edges:
        ax.plot(*zip(position[a], position[b]), color="#b4b4b4", lw=0.8, zorder=1)
    used = set(data["physical_qubits"])
    for index, (x, y) in position.items():
        active = index in used
        ax.scatter(x, y, color=ORANGE if active else "#dddddd", s=95 if active else 20, zorder=2)
        if active:
            ax.text(x, y, str(index), ha="center", va="center", fontsize=7, color="white", zorder=3)
    ax.set_title(f"{data['backend']} · esquema de acoplamentos")
    ax.set_aspect("equal")
    ax.axis("off")
    return fig


def _panel(data):
    calibration = data["calibration"] if data["fonte"] == "api" else None
    qubits = calibration["qubits"] if calibration else {}
    fig = Figure(figsize=(10, max(3.5, 2.2 + len(qubits) * 0.25)), layout="constrained")
    ax = fig.subplots()
    ax.axis("off")
    ax.set_title(f"{data['backend']} · {data['job_id']} · {data['status']}")
    rows = [[label, data[key]] for label, key in (
        ("Criação", "created"), ("Início", "in_progress"), ("Fim", "completed"),
    ) if data.get(key)]
    for label, key, unit in (
        ("Fila", "pending_seconds", "s"), ("Execução (tempo decorrido)", "execution_seconds", "s"),
        ("Tempo de QPU", "qpu_seconds", "s"), ("Uso", "usage_ru", "RU"),
        ("Tempo total", "total_seconds", "s"),
    ):
        if data.get(key) is not None:
            rows.append([label, f"{data[key]:.3f} {unit}"])
    if rows:
        ax.table(cellText=rows, colLabels=["Medida", data["fonte"]], cellLoc="center",
                 colWidths=[0.45, 0.55], bbox=(0.02, 0.04, 0.48, 0.84))
    if qubits:
        calibration_rows = []
        for bit, values in sorted(qubits.items(), key=lambda row: int(row[0])):
            props = {prop["name"]: prop for prop in values}
            formatted = []
            for name in ("T1", "T2", "readout_error"):
                prop = props.get(name)
                formatted.append(f"{prop['value']:.3g} {prop['unit']}".strip() if prop else "—")
            calibration_rows.append([bit, *formatted])
        ax.text(0.75, 0.91, f"Calibração: {calibration['last_update_date'] or 'data indisponível'}",
                ha="center", fontsize=8, transform=ax.transAxes)
        ax.table(cellText=calibration_rows, colLabels=["Qubit", "T1", "T2", "Erro de leitura"],
                 cellLoc="center", bbox=(0.53, 0.04, 0.46, 0.84))
    return fig


def _svg(fig, title, description):
    target = StringIO()
    with rc_context({"svg.hashsalt": "qnlp-ptbr-jobs", "svg.fonttype": "none"}):
        fig.savefig(target, format="svg", metadata={"Date": None})
    svg = "\n".join(line.rstrip() for line in target.getvalue().splitlines()) + "\n"
    end_tag = svg.index(">", svg.index("<svg"))
    return (svg[:end_tag] + ' role="img" aria-labelledby="titulo descricao">'
            + f'<title id="titulo">{escape(title)}</title>'
            + f'<desc id="descricao">{escape(description)}</desc>' + svg[end_tag + 1:])


def _load_run(run_dir, frozen_root, run):
    frozen_dir = next(
        (path.parent for path in sorted(frozen_root.glob("frozen*/manifest.json"))
         if sha256_file(path) == run["frozen_manifest_sha256"]),
        None,
    )
    if frozen_dir is None:
        raise ValueError(f"{run_dir.name}: manifesto congelado correspondente ausente.")
    entries = {item["item_id"]: item for item in read_json(frozen_dir / "manifest.json")["circuits"]}
    groups = defaultdict(list)
    for item in read_json(run_dir / "raw_counts.json")["items"]:
        groups[item["par_id"]].append(item)
    # Prefer a test pair for partitioned runs; historical v1 has no partition field.
    pairs = [items for items in groups.values() if len(items) == 2
             and {item["rotulo"] for item in items} == {0, 1}]
    if not pairs:
        raise ValueError(f"{run_dir.name}: nenhum par mínimo completo.")
    pair = min(pairs, key=lambda items: (items[0].get("particao") != "test", items[0]["par_id"]))
    pair = sorted(pair, key=lambda item: item["rotulo"], reverse=True)
    logical = {item["item_id"]: read_circuit(frozen_dir, entries[item["item_id"]]) for item in pair}
    return pair, logical, entries


def _run_figures(run_dir, frozen_root, run):
    pair, logical, entries = _load_run(run_dir, frozen_root, run)
    first = pair[0]
    item_id = first["item_id"]
    transpiled = next(record for record in run["transpiled_circuits"] if record["item_id"] == item_id)
    physical = read_circuit(run_dir, transpiled)
    identity = f"{run['backend']} · {run['job_id']}"
    yield "histograma.svg", _svg(
        _histogram(pair, logical, entries, run["shots"]), f"Par mínimo · {identity}",
        "Probabilidades das classes após pós-seleção, em hardware e simulação ideal, para as duas frases.",
    )
    yield "circuitos.svg", _svg(
        _circuit_figure(logical[item_id], physical, first["frase"]), f"Circuitos · {identity}",
        "Circuito lógico à esquerda e QPY transpilado à direita, com índices físicos e medições. Ângulos arredondados em radianos.",
    )

    path = run_dir / "ibm_job_metadata.json"
    if not path.is_file():
        print(f"Aviso: {run_dir.name} sem ibm_job_metadata.json. Mapa e painel omitidos.", file=sys.stderr)
        return
    metadata = validate_job_metadata(read_json(path))
    if (metadata["job_id"], metadata["backend"]) != (run["job_id"], run["backend"]):
        raise ValueError(f"{run_dir.name}: os metadados da IBM pertencem a outro job.")
    if metadata["fonte"] != "api":
        print(f"Aviso: {run_dir.name} usa painel_web. Mapa e calibração omitidos.", file=sys.stderr)
    elif metadata["topology"]["coupling_map"] is not None:
        if not physical_qubits(physical) <= set(metadata["physical_qubits"]):
            raise ValueError(f"{run_dir.name}: os metadados não incluem os qubits do QPY.")
        yield "mapa.svg", _svg(
            _map(metadata), f"Mapa do chip · {identity}",
            "Esquema de conectividade do processador. Qubits físicos usados na rodada destacados e numerados.",
        )
    else:
        print(f"Aviso: {run_dir.name} sem topologia da API. Mapa omitido.", file=sys.stderr)

    if metadata["fonte"] == "api" and metadata["calibration"] is None:
        print(f"Aviso: {run_dir.name} sem calibração histórica. Calibração omitida.", file=sys.stderr)
    if any(metadata.get(key) is not None for key in (
        "created", "in_progress", "completed", "pending_seconds", "execution_seconds",
        "qpu_seconds", "usage_ru", "total_seconds", "calibration",
    )):
        yield "painel.svg", _svg(
            _panel(metadata), f"Tempos e calibração disponíveis · {identity}",
            f"Tempos e uso do job e calibração histórica quando disponível. Fonte: {metadata['fonte']}.",
        )


def generate_job_figures(runs_dir: Path, figures_dir: Path, *, check=False):
    """Write per-job SVGs for recorded real jobs. In check mode only compare."""
    files = []
    outdated = []
    for path in sorted(runs_dir.glob("*/run_metadata.json")):
        run = read_json(path)
        if run["origem"] != "hardware":
            continue
        for name, svg in _run_figures(path.parent, runs_dir.parent, run):
            destination = figures_dir / path.parent.name / name
            files.append(destination)
            expected = svg.encode("utf-8")
            if check:
                if not destination.is_file() or destination.read_bytes() != expected:
                    outdated.append(destination)
            else:
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(expected)
    if not files:
        raise ValueError(f"Nenhuma rodada de hardware encontrada em {runs_dir}.")
    return files, outdated
