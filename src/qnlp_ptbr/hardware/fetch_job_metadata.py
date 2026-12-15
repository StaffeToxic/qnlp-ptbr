"""Read metadata for an existing IBM job without submitting a circuit."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import sys
from typing import Any
from tempfile import NamedTemporaryFile

from qiskit import QuantumCircuit, qpy

from .freeze import sha256_file


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_circuit(directory: Path, record: dict) -> QuantumCircuit:
    path = directory / record["qpy_path"]
    if sha256_file(path) != record["qpy_sha256"]:
        raise ValueError(f"QPY divergente do registro: {path.name}")
    with path.open("rb") as stream:
        circuit, = qpy.load(stream)
    return circuit


def physical_qubits(circuit: QuantumCircuit) -> set[int]:
    """QPY circuit wire indices are physical after backend transpilation."""
    return {
        circuit.find_bit(bit).index
        for item in circuit.data
        if item.operation.name != "barrier"
        for bit in item.qubits
    }


def _elapsed(timestamps, start, end):
    if not timestamps.get(start) or not timestamps.get(end):
        return None
    first, last = (datetime.fromisoformat(timestamps[key]) for key in (start, end))
    return (last - first).total_seconds()


def _calibration(properties, used):
    if properties is None:
        return None
    data = properties.to_dict()
    return {
        "last_update_date": data["last_update_date"],
        "qubits": {str(index): data["qubits"][index] for index in sorted(used)},
        "gates": [gate for gate in data["gates"] if set(gate["qubits"]) <= used],
    }


def validate_job_metadata(data: Any) -> dict:
    """Validate the common IBM job schema and source-specific extensions."""
    if not isinstance(data, dict) or data.get("fonte") not in ("api", "painel_web"):
        raise ValueError("Metadados precisam de fonte api ou painel_web.")
    if data.get("schema_version", 1) != 1:
        raise ValueError("Versão dos metadados IBM desconhecida.")
    for key in ("job_id", "backend", "status", "lido_em"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            raise ValueError(f"Campo obrigatório inválido: {key}")
    for key in ("created", "in_progress", "completed"):
        if key not in data or (data[key] is not None and not isinstance(data[key], str)):
            raise ValueError(f"Horário inválido: {key}")
    for key in ("pending_seconds", "qpu_seconds", "usage_ru", "total_seconds"):
        value = data.get(key)
        if key not in data or (value is not None and (
            type(value) not in (float, int) or not math.isfinite(value) or value < 0
        )):
            raise ValueError(f"Medida inválida: {key}")
    for key in ("n_items", "shots"):
        if type(data.get(key)) is not int or data[key] <= 0:
            raise ValueError(f"Contagem inválida: {key}")

    api_fields = ("metrics", "physical_qubits", "topology", "calibration")
    if data["fonte"] == "painel_web":
        if any(data.get(key) is not None for key in api_fields):
            raise ValueError("Metadados do painel web não incluem topologia ou calibração.")
        return data

    used = data.get("physical_qubits")
    topology = data.get("topology")
    if not isinstance(topology, dict) or type(topology.get("num_qubits")) is not int:
        raise ValueError("Topologia do backend inválida.")
    size = topology["num_qubits"]
    if not isinstance(used, list) or not used or any(
        type(q) is not int or not 0 <= q < size for q in used
    ) or len(set(used)) != len(used):
        raise ValueError("Qubits físicos inválidos.")
    edges = topology.get("coupling_map")
    if edges is not None and (not isinstance(edges, list) or any(
        not isinstance(edge, list) or len(edge) != 2
        or any(type(q) is not int or not 0 <= q < size for q in edge)
        for edge in edges
    )):
        raise ValueError("Mapa de acoplamentos inválido.")
    calibration = data.get("calibration")
    if calibration is not None and (
        not isinstance(calibration, dict)
        or not isinstance(calibration.get("qubits"), dict)
        or set(calibration["qubits"]) != set(map(str, used))
        or not isinstance(calibration.get("gates"), list)
        or any(not isinstance(gate, dict) or not isinstance(gate.get("qubits"), list)
               or not set(gate["qubits"]) <= set(used) for gate in calibration["gates"])
    ):
        raise ValueError("Calibração deve pertencer aos qubits usados.")
    if not isinstance(data.get("metrics"), dict):
        raise ValueError("Métricas da API inválidas.")
    return data


def fetch_job_metadata(run_dir: Path) -> Path:
    """Fetch the job and persist only its metrics, topology and relevant calibration."""
    token = os.environ.get("QISKIT_IBM_TOKEN", "").strip()
    if not token:
        raise ValueError("Defina QISKIT_IBM_TOKEN no ambiente.")
    run = read_json(run_dir / "run_metadata.json")
    if run["origem"] != "hardware" or not run["job_id"]:
        raise ValueError("A rodada precisa identificar um job de hardware da IBM.")

    used = set().union(*(
        physical_qubits(read_circuit(run_dir, record))
        for record in run["transpiled_circuits"]
    ))
    if not used:
        raise ValueError("Nenhum qubit físico encontrado nos QPY da rodada.")

    from qiskit_ibm_runtime import QiskitRuntimeService
    from qiskit_ibm_runtime.exceptions import IBMRuntimeError

    service = QiskitRuntimeService(channel="ibm_quantum_platform", token=token)
    job = service.job(run["job_id"])
    backend = job.backend()
    if backend is None or backend.name != run["backend"]:
        raise ValueError("O backend retornado diverge do registro da rodada.")

    metrics = job.metrics()
    timestamps = metrics.get("timestamps") or {}
    # Runtime 0.52.1 falls back to the creation date when "running" is missing.
    try:
        properties = job.properties() if timestamps.get("running") else None
    except IBMRuntimeError:
        properties = None
    calibration = _calibration(properties, used)
    unverified = []
    if calibration is None:
        unverified.append("Calibração no início da execução indisponível.")
    queue_seconds = _elapsed(timestamps, "created", "running")
    execution_seconds = _elapsed(timestamps, "running", "finished")
    if queue_seconds is None or execution_seconds is None:
        unverified.append("Horários de fila ou execução incompletos.")

    # Runtime 0.52.1 maps value to RU and qpu_charge_time_seconds to charged seconds.
    usage = metrics.get("usage") or {}
    if usage.get("value") is None or usage.get("qpu_charge_time_seconds") is None:
        unverified.append("Uso em RU ou tempo de QPU indisponível.")
    payload = {
        "schema_version": 1,
        "job_id": run["job_id"],
        "backend": backend.name,
        "status": job.status(),
        "fonte": "api",
        "lido_em": datetime.now(timezone.utc).isoformat(),
        "created": timestamps.get("created"),
        "in_progress": timestamps.get("running"),
        "completed": timestamps.get("finished"),
        "pending_seconds": queue_seconds,
        "execution_seconds": execution_seconds,
        "total_seconds": _elapsed(timestamps, "created", "finished"),
        "qpu_seconds": usage.get("qpu_charge_time_seconds"),
        "usage_ru": usage.get("value"),
        "n_items": len(run["transpiled_circuits"]),
        "shots": run["shots"],
        "metrics": metrics,
        "physical_qubits": sorted(used),
        "topology": {
            "num_qubits": backend.num_qubits,
            "coupling_map": sorted(map(list, backend.coupling_map.get_edges()))
            if backend.coupling_map is not None else None,
        },
        "calibration": calibration,
        "unverified": unverified,
    }
    content = json.dumps(validate_job_metadata(payload), ensure_ascii=False, indent=2, allow_nan=False,
                         default=datetime.isoformat) + "\n"
    if token in content:
        raise ValueError("A resposta inclui a credencial e não será gravada.")

    destination = run_dir / "ibm_job_metadata.json"
    pending = None
    try:
        with NamedTemporaryFile(dir=run_dir, delete=False) as stream:
            pending = Path(stream.name)
            stream.write(content.encode("utf-8"))
        pending.replace(destination)
    finally:
        if pending is not None:
            pending.unlink(missing_ok=True)
    return destination


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Consulta metadados de um job existente da IBM.")
    parser.add_argument("--run-dir", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        destination = fetch_job_metadata(args.run_dir)
    except Exception:
        # Runtime exceptions can include request details. Keep credentials out of stderr.
        print("Falha na consulta. Confira QISKIT_IBM_TOKEN, acesso ao job e arquivos da rodada.",
              file=sys.stderr)
        return 1
    print(f"Metadados gravados em {destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
