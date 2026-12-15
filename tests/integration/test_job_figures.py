"""Offline tests of both IBM metadata sources and saved hardware job figures."""

import json
from pathlib import Path
from shutil import copytree
from types import SimpleNamespace
from unittest.mock import Mock
from xml.etree import ElementTree

import pytest
from qiskit import QuantumCircuit

from qnlp_ptbr.hardware.fetch_job_metadata import fetch_job_metadata, validate_job_metadata
from qnlp_ptbr.hardware.job_figures import generate_job_figures, ideal_probabilities


ROOT = Path(__file__).resolve().parents[2]
RUN_ID = "2026-12-15-hardware"
JOB = "dcgn180o52fc73849gf0"
SVG = "{http://www.w3.org/2000/svg}"


@pytest.fixture
def local_run(tmp_path):
    hardware = tmp_path / "hardware"
    run_dir = hardware / "runs" / RUN_ID
    copytree(ROOT / "hardware" / "runs" / RUN_ID, run_dir)
    (run_dir / "ibm_job_metadata.json").unlink(missing_ok=True)
    copytree(ROOT / "hardware" / "frozen", hardware / "frozen")
    return run_dir


def _mock_service(monkeypatch):
    job = Mock()
    job.backend.return_value = SimpleNamespace(
        name="ibm_fez", num_qubits=156, coupling_map=SimpleNamespace(get_edges=lambda: [(0, 1), (1, 2)]),
    )
    job.status.return_value = "DONE"
    job.metrics.return_value = {
        "timestamps": {
            "created": "2026-12-15T12:00:00Z", "running": "2026-12-15T12:00:10Z",
            "finished": "2026-12-15T12:00:15Z",
        },
        "usage": {"value": 0.2, "qpu_charge_time_seconds": 1.2, "status": "completed"},
    }
    job.properties.return_value.to_dict.return_value = {
        "last_update_date": "2026-12-15T11:00:00Z",
        "qubits": [[{"name": "T1", "value": 72, "unit": "us"}] for _ in range(156)],
        "gates": [{"gate": "cz", "qubits": [0, 1]}, {"gate": "cz", "qubits": [150, 151]}],
    }
    service = Mock()
    service.return_value.job.return_value = job
    monkeypatch.setenv("QISKIT_IBM_TOKEN", "test-only-credential")
    monkeypatch.setattr("qiskit_ibm_runtime.QiskitRuntimeService", service)
    return service, job


def test_api_fetch_uses_historical_properties_and_filters_qubits(local_run, monkeypatch, tmp_path):
    service, job = _mock_service(monkeypatch)
    path = fetch_job_metadata(local_run)
    data = validate_job_metadata(json.loads(path.read_bytes()))
    service.assert_called_once_with(channel="ibm_quantum_platform", token="test-only-credential")
    service.return_value.job.assert_called_once_with(JOB)
    job.properties.assert_called_once_with()
    assert not job.result.called
    assert data["fonte"] == "api"
    assert data["pending_seconds"] == 10 and data["execution_seconds"] == 5
    assert data["total_seconds"] == 15 and data["qpu_seconds"] == 1.2 and data["usage_ru"] == 0.2
    assert "test-only-credential" not in path.read_text(encoding="utf-8")
    assert set(data["calibration"]["qubits"]) == set(map(str, data["physical_qubits"]))
    assert data["calibration"]["gates"] == [{"gate": "cz", "qubits": [0, 1]}]

    destination = tmp_path / "figures"
    files, outdated = generate_job_figures(local_run.parent, destination)
    assert not outdated
    assert {path.name for path in files} == {"circuitos.svg", "histograma.svg", "mapa.svg", "painel.svg"}
    for file in files:
        svg = ElementTree.parse(file).getroot()
        assert svg.find(f"{SVG}title").text and svg.find(f"{SVG}desc").text


def test_historical_calibration_is_unverified_without_running_timestamp(local_run, monkeypatch):
    _, job = _mock_service(monkeypatch)
    del job.metrics.return_value["timestamps"]["running"]
    data = json.loads(fetch_job_metadata(local_run).read_bytes())
    job.properties.assert_not_called()
    assert data["calibration"] is None and data["pending_seconds"] is None
    assert data["unverified"]


def test_web_panel_and_absent_metadata_generate_only_available_figures(local_run, tmp_path, capsys):
    destination = tmp_path / "figures"
    files, _ = generate_job_figures(local_run.parent, destination)
    assert {path.name for path in files} == {"circuitos.svg", "histograma.svg"}
    assert "Mapa e painel omitidos" in capsys.readouterr().err

    web = {
        "job_id": JOB, "backend": "ibm_fez", "status": "DONE", "fonte": "painel_web",
        "created": "2026-12-15T12:00:00Z", "in_progress": "2026-12-15T12:00:02Z",
        "completed": "2026-12-15T12:00:04Z", "pending_seconds": 2, "total_seconds": 4,
        "qpu_seconds": 1.2, "usage_ru": 0.2, "lido_em": "2026-12-15T12:30:00Z",
        "n_items": 8, "shots": 4096,
    }
    assert validate_job_metadata(web) == web
    with pytest.raises(ValueError, match="painel web"):
        validate_job_metadata({**web, "calibration": {"qubits": {}}})
    with pytest.raises(ValueError, match="pending_seconds"):
        validate_job_metadata({**web, "pending_seconds": -1})

    (local_run / "ibm_job_metadata.json").write_text(json.dumps(web), encoding="utf-8")
    files, _ = generate_job_figures(local_run.parent, destination)
    assert "Mapa e calibra" in capsys.readouterr().err
    assert {path.name for path in files} == {"circuitos.svg", "histograma.svg", "painel.svg"}
    assert "painel_web" in (destination / RUN_ID / "painel.svg").read_text(encoding="utf-8")
    assert generate_job_figures(local_run.parent, destination, check=True)[1] == []
    (destination / RUN_ID / "painel.svg").write_text("stale", encoding="utf-8")
    assert generate_job_figures(local_run.parent, destination, check=True)[1] == [
        destination / RUN_ID / "painel.svg"
    ]


def test_ideal_probabilities_preserve_intermediate_measurements_and_overwrites():
    circuit = QuantumCircuit(1, 2)
    circuit.h(0)
    circuit.measure(0, 0)
    circuit.h(0)
    circuit.measure(0, 1)
    assert ideal_probabilities(circuit) == pytest.approx({
        "00": 0.25, "01": 0.25, "10": 0.25, "11": 0.25,
    })

    circuit = QuantumCircuit(2, 1)
    circuit.h(0)
    circuit.measure(0, 0)
    circuit.measure(1, 0)
    assert ideal_probabilities(circuit) == pytest.approx({"0": 1})

@pytest.mark.parametrize(
    ("backend", "negation_counts"),
    [("ibm_fez", (75, 69)), ("ibm_kingston", (84, 48))],
)
def test_v3_figures_keep_physical_wires_and_label_inconclusive_samples(backend, negation_counts):
    from qnlp_ptbr.hardware.fetch_job_metadata import physical_qubits, read_circuit

    run_id = f"hw-v3-{backend}"
    run_dir = ROOT / "hardware" / "runs" / run_id
    raw = json.loads((run_dir / "raw_counts.json").read_bytes())
    run = json.loads((run_dir / "run_metadata.json").read_bytes())
    figures_dir = ROOT / "docs" / "figures" / "hardware" / run_id
    for family, pair_id in (("adjetivo", "F01"), ("locativo", "F04"), ("negacao", "F06")):
        first = next(item for item in raw["items"]
                     if item["par_id"] == f"{pair_id}-{family}" and item["rotulo"] == 1)
        record = next(item for item in run["transpiled_circuits"] if item["item_id"] == first["item_id"])
        physical = read_circuit(run_dir, record)
        assert min(physical_qubits(physical)) > 2
        svg = ElementTree.parse(figures_dir / family / "circuitos.svg").getroot()
        labels = {text.text for text in svg.iter(f"{SVG}text") if text.text and text.text.startswith("físico ")}
        assert labels == {f"físico {qubit}" for qubit in physical_qubits(physical)}
        assert "radianos" in svg.find(f"{SVG}desc").text

    histogram = (figures_dir / "negacao" / "histograma.svg").read_text(encoding="utf-8")
    for count in negation_counts:
        assert f"{count}/{run['shots']} válidas · Inconclusivo" in histogram
