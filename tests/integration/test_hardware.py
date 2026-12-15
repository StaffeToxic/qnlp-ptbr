"""Integration tests for hardware freezing, offline noisy simulation, and IBM dry-run (Q009)."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET

import pytest
from qiskit import qpy
from qiskit_ibm_runtime.fake_provider import FakeManilaV2

from qnlp_ptbr.dataset import load_dataset
from qnlp_ptbr.grammar import load_lexicon
from qnlp_ptbr.hardware import (
    HARDWARE_ALLOWED_FAMILIES,
    HARDWARE_MAX_QUBITS,
    HARDWARE_V3_ALLOWED_FAMILIES,
    IBM_TOKEN_ENV_VAR,
    HardwareFreezeError,
    ManifestIntegrityError,
    MissingIBMTokenError,
    evaluate_postselected_counts,
    freeze_circuits,
    generate_hardware_qubits_report,
    is_manifest_committed,
    load_frozen_bundle,
    run_noisy_simulation,
    select_hardware_items,
    submit_frozen_circuits,
    verify_frozen_bundle,
    verify_inconclusive_marks,
)
from qnlp_ptbr.hardware import submit_ibm
from qnlp_ptbr.results import ResultValidationError, read_result, validate_result

REPO_ROOT = Path(__file__).resolve().parents[2]
FROZEN_DIR = REPO_ROOT / "hardware" / "frozen"
FROZEN_V2_DIR = REPO_ROOT / "hardware" / "frozen-v2"
FROZEN_V3_DIR = REPO_ROOT / "hardware" / "frozen-v3"
NOISY_RUN_DIR = REPO_ROOT / "hardware" / "runs" / "2026-12-15-noisy"
NOISY_V2_RUN_DIR = REPO_ROOT / "hardware" / "runs" / "2026-12-15-noisy-v2"
NOISY_V3_RUN_DIR = REPO_ROOT / "hardware" / "runs" / "2026-12-15-noisy-v3"
HARDWARE_V1_RUN_DIR = REPO_ROOT / "hardware" / "runs" / "2026-12-15-hardware"
HARDWARE_V2_RUN_DIR = REPO_ROOT / "hardware" / "runs" / "hw-v2"
FIG_HARDWARE_QUBITS = REPO_ROOT / "docs" / "figures" / "fig_hardware_qubits.svg"
REPORT_HARDWARE_V3 = REPO_ROOT / "docs" / "hardware_v3_report.md"


def test_committed_frozen_bundle_integrity_and_svo_budget() -> None:
    manifest, pairs = load_frozen_bundle(FROZEN_DIR)

    assert 4 <= len(pairs) <= 8
    assert manifest["max_qubits"] <= HARDWARE_MAX_QUBITS
    assert set(manifest["allowed_families"]) == set(HARDWARE_ALLOWED_FAMILIES)
    assert manifest["shots"] > 0
    assert manifest["frozen_at"]
    assert manifest["trained_parameters"]

    for entry, qc in pairs:
        assert entry["familia"] == "svo"
        assert entry["n_qubits"] <= HARDWARE_MAX_QUBITS
        assert qc.num_qubits <= HARDWARE_MAX_QUBITS
        assert (FROZEN_DIR / entry["qpy_path"]).is_file()

    committed, commit_sha = is_manifest_committed(FROZEN_DIR, repo_root=REPO_ROOT)
    assert committed is True
    assert commit_sha is not None and len(commit_sha) >= 7


def test_committed_noisy_run_artifacts_and_schema() -> None:
    assert NOISY_RUN_DIR.is_dir()
    result = read_result(NOISY_RUN_DIR / "result.json")

    assert result["origem"] == "ruidoso"
    assert result["backend"].startswith("aer_noisy:")
    assert result["shots"] == 4096
    assert result["job_id"]
    assert 0.0 < result["taxa_pos_selecao"] <= 1.0
    assert result["n"] == 8
    assert result["metadata"]["frozen_manifest_committed"] is True
    assert result["metadata"]["frozen_manifest_commit"]
    assert "SC-005" in result["metadata"]["sc005_hardware_status"]

    raw_counts = json.loads((NOISY_RUN_DIR / "raw_counts.json").read_text(encoding="utf-8"))
    run_meta = json.loads((NOISY_RUN_DIR / "run_metadata.json").read_text(encoding="utf-8"))
    assert len(raw_counts["items"]) == 8
    assert len(run_meta["transpiled_circuits"]) == 8

    for t_rec in run_meta["transpiled_circuits"]:
        t_path = NOISY_RUN_DIR / t_rec["qpy_path"]
        assert t_path.is_file()
        with t_path.open("rb") as fh:
            loaded = qpy.load(fh)
        assert len(loaded) == 1


def test_freeze_rejects_non_svo_and_over_budget_sabotage(tmp_path: Path) -> None:
    items = load_dataset(REPO_ROOT / "data" / "dataset.jsonl")
    lexicon = load_lexicon(REPO_ROOT / "data" / "lexicon.yaml")

    svo_items = [it for it in items if it.familia == "svo"][:4]
    neg_item = next(it for it in items if it.familia == "negacao")

    # Sabotage 1: mixing a negation item (7 qubits, non-SVO) into hardware freeze must fail.
    with pytest.raises(HardwareFreezeError, match="negacao"):
        freeze_circuits(
            [*svo_items[:3], neg_item],
            trained=None,  # type: ignore[arg-type]
            lexicon=lexicon,
            out_dir=tmp_path / "bad_family",
        )

    # Sabotage 2: requesting max_qubits > 3 must fail.
    with pytest.raises(HardwareFreezeError, match="max_qubits"):
        freeze_circuits(
            svo_items,
            trained=None,  # type: ignore[arg-type]
            lexicon=lexicon,
            out_dir=tmp_path / "bad_qubits",
            max_qubits=4,
        )

    # Sabotage 3: fewer than 4 circuits must fail.
    with pytest.raises(HardwareFreezeError, match="between 4 and 8"):
        freeze_circuits(
            svo_items[:2],
            trained=None,  # type: ignore[arg-type]
            lexicon=lexicon,
            out_dir=tmp_path / "too_few",
        )

    # Sabotage 4: select_hardware_items refuses disallowed families.
    with pytest.raises(HardwareFreezeError, match="restricted"):
        select_hardware_items(items, allowed_families=frozenset({"svo", "negacao"}))


def test_verify_frozen_bundle_rejects_corrupted_qpy_and_tampered_manifest(
    tmp_path: Path,
) -> None:
    # Sabotage A: corrupt a frozen QPY file -> SHA-256 mismatch must fail verification.
    corrupted_dir = tmp_path / "corrupted_qpy"
    shutil.copytree(FROZEN_DIR, corrupted_dir)
    first_qpy = sorted((corrupted_dir / "circuits").glob("*.qpy"))[0]
    first_qpy.write_bytes(first_qpy.read_bytes() + b"\x00")

    with pytest.raises(ManifestIntegrityError, match="SHA-256 mismatch"):
        verify_frozen_bundle(corrupted_dir)

    # Sabotage B: tamper family in manifest.json to a non-SVO family -> must fail.
    tampered_dir = tmp_path / "tampered_manifest"
    shutil.copytree(FROZEN_DIR, tampered_dir)
    m_path = tampered_dir / "manifest.json"
    data = json.loads(m_path.read_text(encoding="utf-8"))
    data["circuits"][0]["familia"] = "negacao"
    m_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    with pytest.raises(ManifestIntegrityError, match="disallowed family"):
        verify_frozen_bundle(tampered_dir)


def test_run_noisy_simulation_end_to_end_offline(tmp_path: Path) -> None:
    summary = run_noisy_simulation(
        frozen_dir=FROZEN_DIR,
        runs_dir=tmp_path / "runs",
        backend=FakeManilaV2(),
        run_id="test-noisy-run",
        shots_override=256,
        seed_transpiler=42,
        seed_simulator=42,
        min_valid_shots=10,
        bootstrap_resamples=100,
    )
    res = read_result(summary["result_path"])
    assert res["origem"] == "ruidoso"
    assert res["shots"] == 256
    assert res["backend"] == "aer_noisy:fake_manila"
    assert res["n"] == 8
    assert 0.0 <= res["taxa_pos_selecao"] <= 1.0
    assert summary["raw_counts_path"].is_file()
    assert summary["run_metadata_path"].is_file()
    assert len(list(summary["transpiled_dir"].glob("*.qpy"))) == 8


def test_submit_ibm_dry_run_uses_fake_backend_without_token(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(IBM_TOKEN_ENV_VAR, raising=False)

    rc = submit_ibm.main(
        [
            "--frozen-dir",
            str(FROZEN_DIR),
            "--runs-dir",
            str(tmp_path / "runs"),
            "--dry-run",
            "--shots",
            "256",
            "--run-id",
            "test-dryrun",
        ]
    )
    assert rc == 0

    run_dir = tmp_path / "runs" / "test-dryrun"
    res = read_result(run_dir / "result.json")
    assert res["origem"] == "ruidoso"
    assert res["backend"].startswith("dry_run:")
    assert res["metadata"]["dry_run"] is True
    assert res["shots"] == 256
    assert (run_dir / "raw_counts.json").is_file()
    assert (run_dir / "run_metadata.json").is_file()
    assert len(list((run_dir / "transpiled").glob("*.qpy"))) == 8


def test_submit_ibm_without_token_exits_clearly_without_network(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.delenv(IBM_TOKEN_ENV_VAR, raising=False)

    with pytest.raises(MissingIBMTokenError, match=IBM_TOKEN_ENV_VAR):
        submit_frozen_circuits(
            frozen_dir=FROZEN_DIR,
            runs_dir=tmp_path / "runs",
            dry_run=False,
        )

    rc = submit_ibm.main(
        [
            "--frozen-dir",
            str(FROZEN_DIR),
            "--runs-dir",
            str(tmp_path / "runs"),
        ]
    )
    captured = capsys.readouterr()
    assert rc == 2
    assert IBM_TOKEN_ENV_VAR in captured.err
    assert "--dry-run" in captured.err


def test_postselection_marks_inconclusive_with_explicit_denominator() -> None:
    # Only 20 valid shots out of 1000 (< min_valid_shots=100) -> inconclusive=True.
    summary = evaluate_postselected_counts(
        {"000": 12, "010": 8, "111": 980},
        n_clbits=3,
        post_selection={0: 0, 2: 0},
        open_bits=[1],
        shots=1000,
        min_valid_shots=100,
    )
    assert summary["valid_shots"] == 20
    assert summary["shots"] == 1000
    assert summary["post_selection_rate"] == pytest.approx(0.02)
    assert summary["p1"] == pytest.approx(8 / 20)
    assert summary["inconclusive"] is True


def test_hardware_origin_without_job_id_rejected_by_result_schema() -> None:
    result = read_result(NOISY_RUN_DIR / "result.json")
    sabotaged = copy.deepcopy(result)
    sabotaged["origem"] = "hardware"
    sabotaged["job_id"] = None

    with pytest.raises(ResultValidationError, match="job_id"):
        validate_result(sabotaged)


def test_committed_frozen_v2_bundle_integrity_and_partitions() -> None:
    manifest, pairs = load_frozen_bundle(FROZEN_V2_DIR)

    assert len(pairs) == 40
    assert manifest["seed"] == 0
    assert manifest["shots"] == 4096
    assert manifest["max_qubits"] <= HARDWARE_MAX_QUBITS
    assert set(manifest["allowed_families"]) == set(HARDWARE_ALLOWED_FAMILIES)
    assert manifest["training_config"]["epochs"] == 80
    assert manifest["training_config"]["lr"] == pytest.approx(0.1)
    assert manifest["training_config"]["batch_size"] == 16
    assert manifest["partition_counts"] == {"test": 8, "train": 24, "val": 8}

    for entry, qc in pairs:
        assert entry["familia"] == "svo"
        assert entry["particao"] in {"train", "val", "test"}
        assert entry["n_qubits"] <= HARDWARE_MAX_QUBITS
        assert qc.num_qubits <= HARDWARE_MAX_QUBITS

    committed, commit_sha = is_manifest_committed(FROZEN_V2_DIR, repo_root=REPO_ROOT)
    assert committed is True
    assert commit_sha is not None and len(commit_sha) >= 7


def test_committed_noisy_v2_run_artifacts_and_partition_cis() -> None:
    assert NOISY_V2_RUN_DIR.is_dir()
    result = read_result(NOISY_V2_RUN_DIR / "result.json")

    assert result["origem"] == "ruidoso"
    assert result["backend"].startswith("aer_noisy:")
    assert result["shots"] == 4096
    assert result["n"] == 40
    assert result["git_dirty"] is False
    assert result["metadata"]["frozen_manifest_committed"] is True
    assert result["metadata"]["frozen_manifest_commit"]

    by_part = result["metadata"]["metricas_por_particao"]
    assert set(by_part.keys()) == {"train", "val", "test"}
    assert by_part["train"]["n"] == 24
    assert by_part["train"]["n_pairs"] == 12
    assert by_part["val"]["n"] == 8
    assert by_part["val"]["n_pairs"] == 4
    assert by_part["test"]["n"] == 8
    assert by_part["test"]["n_pairs"] == 4
    for part_data in by_part.values():
        assert 0.0 <= part_data["balanced_accuracy"] <= 1.0
        assert 0.0 < part_data["taxa_pos_selecao"] <= 1.0
        assert "balanced_accuracy" in part_data["ic"]
        assert "pair_accuracy" in part_data["ic"]

    raw_counts = json.loads((NOISY_V2_RUN_DIR / "raw_counts.json").read_text(encoding="utf-8"))
    run_meta = json.loads((NOISY_V2_RUN_DIR / "run_metadata.json").read_text(encoding="utf-8"))
    assert len(raw_counts["items"]) == 40
    assert all(it.get("particao") in {"train", "val", "test"} for it in raw_counts["items"])
    assert len(run_meta["transpiled_circuits"]) == 40

    # Rodada v1 real hardware run remains intact and recorded.
    v1_hw = read_result(HARDWARE_V1_RUN_DIR / "result.json")
    assert v1_hw["origem"] == "hardware"
    assert v1_hw["n"] == 8


def test_partition_sabotage_rejected_by_freeze_and_verify(tmp_path: Path) -> None:
    items = load_dataset(REPO_ROOT / "data" / "dataset.jsonl")
    lexicon = load_lexicon(REPO_ROOT / "data" / "lexicon.yaml")
    svo_items = [it for it in items if it.familia == "svo"][:4]

    # Sabotage 1: invalid partition name in freeze_circuits must fail.
    bad_parts = {it.id: "train" for it in svo_items}
    bad_parts[svo_items[0].id] = "leakage"
    with pytest.raises(HardwareFreezeError, match="invalid or missing partition"):
        freeze_circuits(
            svo_items,
            trained=None,  # type: ignore[arg-type]
            lexicon=lexicon,
            out_dir=tmp_path / "bad_part",
            partition_by_item_id=bad_parts,
        )

    # Sabotage 2: tampered particao in frozen-v2 manifest must fail verify_frozen_bundle.
    tampered_dir = tmp_path / "tampered_v2"
    shutil.copytree(FROZEN_V2_DIR, tampered_dir)
    m_path = tampered_dir / "manifest.json"
    data = json.loads(m_path.read_text(encoding="utf-8"))
    data["circuits"][0]["particao"] = "leakage"
    m_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    with pytest.raises(ManifestIntegrityError, match="invalid or missing particao"):
        verify_frozen_bundle(tampered_dir)


def test_submit_ibm_dry_run_frozen_v2_reports_by_partition(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.delenv(IBM_TOKEN_ENV_VAR, raising=False)

    rc = submit_ibm.main(
        [
            "--frozen-dir",
            str(FROZEN_V2_DIR),
            "--runs-dir",
            str(tmp_path / "runs"),
            "--dry-run",
            "--shots",
            "128",
            "--run-id",
            "test-dryrun-v2",
        ]
    )
    captured = capsys.readouterr()
    assert rc == 0
    assert "[train | n=24 | pairs=12]" in captured.out
    assert "[val | n=8 | pairs=4]" in captured.out
    assert "[test | n=8 | pairs=4]" in captured.out

    run_dir = tmp_path / "runs" / "test-dryrun-v2"
    res = read_result(run_dir / "result.json")
    assert res["origem"] == "ruidoso"
    assert res["n"] == 40
    assert set(res["metadata"]["metricas_por_particao"].keys()) == {"train", "val", "test"}
    assert len(list((run_dir / "transpiled").glob("*.qpy"))) == 40


def test_committed_frozen_v3_bundle_integrity_families_and_partitions() -> None:
    manifest, pairs = load_frozen_bundle(FROZEN_V3_DIR)

    assert len(pairs) == 100
    assert manifest["seed"] == 0
    assert manifest["shots"] == 4096
    assert manifest["max_qubits"] == 9
    assert set(manifest["allowed_families"]) == set(HARDWARE_V3_ALLOWED_FAMILIES)
    assert manifest["partition_counts"] == {"test": 40, "train": 40, "val": 20}
    assert manifest["family_counts"] == {
        "adjetivo": 20,
        "adjetivo+negacao": 20,
        "locativo": 20,
        "locativo+negacao": 20,
        "negacao": 20,
    }
    assert manifest["v2_symbol_match_max_abs_diff"] < 1e-9

    pair_counts: dict[str, int] = {}
    for entry, qc in pairs:
        assert entry["familia"] in HARDWARE_V3_ALLOWED_FAMILIES
        assert entry["particao"] in {"train", "val", "test"}
        assert entry["n_qubits"] <= 9
        assert qc.num_qubits <= 9
        pair_counts[entry["par_id"]] = pair_counts.get(entry["par_id"], 0) + 1
    assert all(cnt == 2 for cnt in pair_counts.values())

    committed, commit_sha = is_manifest_committed(FROZEN_V3_DIR, repo_root=REPO_ROOT)
    assert committed is True
    assert commit_sha is not None and len(commit_sha) >= 7


def test_committed_noisy_v3_run_artifacts_family_and_partition_cis() -> None:
    assert NOISY_V3_RUN_DIR.is_dir()
    result = read_result(NOISY_V3_RUN_DIR / "result.json")

    assert result["origem"] == "ruidoso"
    assert result["backend"].startswith("aer_noisy:")
    assert result["shots"] == 4096
    assert result["n"] == 100
    assert result["git_dirty"] is False
    assert result["metadata"]["frozen_manifest_committed"] is True
    assert result["metadata"]["frozen_manifest_commit"]

    by_fam = result["metadata"]["detalhes_por_familia"]
    assert set(by_fam.keys()) == set(HARDWARE_V3_ALLOWED_FAMILIES)
    for fdata in by_fam.values():
        assert fdata["n"] == 20
        assert fdata["n_pairs"] == 10
        assert fdata["n_qubits"] in {4, 5, 7, 8, 9}
        assert "balanced_accuracy" in fdata["ic"]
        assert "pair_accuracy" in fdata["ic"]
        assert "inconclusive_count" in fdata

    by_part = result["metadata"]["metricas_por_particao"]
    assert set(by_part.keys()) == {"train", "val", "test"}
    assert by_part["train"]["n"] == 40
    assert by_part["val"]["n"] == 20
    assert by_part["test"]["n"] == 40

    run_meta = json.loads((NOISY_V3_RUN_DIR / "run_metadata.json").read_text(encoding="utf-8"))
    assert len(run_meta["transpiled_circuits"]) == 100


def test_v3_over_budget_sabotage_rejected_by_freeze_and_verify(tmp_path: Path) -> None:
    items = load_dataset(REPO_ROOT / "data" / "dataset.jsonl")
    lexicon = load_lexicon(REPO_ROOT / "data" / "lexicon.yaml")
    adj = [it for it in items if it.familia == "adjetivo"][:4]

    with pytest.raises(HardwareFreezeError, match="max_qubits"):
        freeze_circuits(
            adj,
            trained=None,  # type: ignore[arg-type]
            lexicon=lexicon,
            out_dir=tmp_path / "over_9q",
            allowed_families=HARDWARE_V3_ALLOWED_FAMILIES,
            max_qubits=10,
            allow_extended=True,
        )

    tampered = tmp_path / "tampered_v3"
    shutil.copytree(FROZEN_V3_DIR, tampered)
    mp = tampered / "manifest.json"
    data = json.loads(mp.read_text(encoding="utf-8"))
    data["max_qubits"] = 10
    mp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    with pytest.raises(ManifestIntegrityError, match="max_qubits"):
        verify_frozen_bundle(tampered)


def test_submit_ibm_dry_run_frozen_v3_reports_family_and_partition(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.delenv(IBM_TOKEN_ENV_VAR, raising=False)

    rc = submit_ibm.main(
        [
            "--frozen-dir",
            str(FROZEN_V3_DIR),
            "--runs-dir",
            str(tmp_path / "runs"),
            "--dry-run",
            "--shots",
            "64",
            "--run-id",
            "test-dryrun-v3",
        ]
    )
    captured = capsys.readouterr()
    assert rc == 0
    assert "[fam=adjetivo | q=4 | n=20]" in captured.out
    assert "[fam=locativo+negacao | q=9 | n=20]" in captured.out
    assert "[test | n=40 | pairs=20]" in captured.out

    res = read_result(tmp_path / "runs" / "test-dryrun-v3" / "result.json")
    assert res["origem"] == "ruidoso"
    assert res["n"] == 100
    assert set(res["metadata"]["detalhes_por_familia"].keys()) == set(HARDWARE_V3_ALLOWED_FAMILIES)


def test_hardware_qubits_figure_and_multi_backend_comparison_report(tmp_path: Path) -> None:
    # Verify committed figure and report exist and are valid UTF-8 LF SVG/Markdown.
    assert FIG_HARDWARE_QUBITS.is_file()
    raw_svg = FIG_HARDWARE_QUBITS.read_bytes()
    assert b"\r\n" not in raw_svg
    svg_committed = raw_svg.decode("utf-8")
    root = ET.fromstring(svg_committed)
    assert root.tag.endswith("svg")
    assert REPORT_HARDWARE_V3.is_file()
    md_committed = REPORT_HARDWARE_V3.read_text(encoding="utf-8")

    # All 7, 8, 9-qubit families are majority-inconclusive and must be visually marked.
    verify_inconclusive_marks(svg_committed, md_committed, inconclusive_qubits=(7, 8, 9))

    # Sabotage: an SVG drawn without the hatched inconclusive bar for 7q must fail the gate.
    unmarked_svg = svg_committed.replace("inconclusive-bar-7q-", "solid-bar-7q-")
    with pytest.raises(ValueError, match="7-qubit"):
        verify_inconclusive_marks(unmarked_svg, md_committed, inconclusive_qubits=(7, 8, 9))

    # Verify multi-backend comparison with two distinct hw-v3-<backend> runs.
    runs_dir = tmp_path / "runs"
    shutil.copytree(HARDWARE_V2_RUN_DIR, runs_dir / "hw-v2")
    shutil.copytree(NOISY_V2_RUN_DIR, runs_dir / "2026-12-15-noisy-v2")
    shutil.copytree(NOISY_V3_RUN_DIR, runs_dir / "2026-12-15-noisy-v3")

    base_v3 = read_result(NOISY_V3_RUN_DIR / "result.json")
    for backend_name in ("ibm_fez", "ibm_kingston"):
        rdir = runs_dir / f"hw-v3-{backend_name}"
        rdir.mkdir(parents=True, exist_ok=True)
        payload = copy.deepcopy(base_v3)
        payload["origem"] = "hardware"
        payload["backend"] = backend_name
        payload["modelo"] = "quantum_hardware"
        payload["job_id"] = f"synthetic-{backend_name}-job"
        payload["metadata"]["run_id"] = f"hw-v3-{backend_name}"
        (rdir / "result.json").write_text(
            json.dumps(payload, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
            newline="\n",
        )

    fig_out = tmp_path / "fig_hardware_qubits.svg"
    rep_out = tmp_path / "hardware_v3_report.md"
    rep = generate_hardware_qubits_report(
        runs_dir=runs_dir,
        figure_path=fig_out,
        report_path=rep_out,
    )
    assert "IBM ibm_fez (hardware)" in rep.series_names
    assert "IBM ibm_kingston (hardware)" in rep.series_names
    assert "hw-v3-ibm_fez" in rep.run_ids
    assert "hw-v3-ibm_kingston" in rep.run_ids
    assert "Comparação direta entre backends IBM no pacote v3" in rep.markdown
    assert "`ibm_fez`" in rep.markdown
    assert "`ibm_kingston`" in rep.markdown
    assert "[inconclusivo]" in rep.markdown
    svg_text = fig_out.read_text(encoding="utf-8")
    assert "ibm_fez" in svg_text
    assert "ibm_kingston" in svg_text
    verify_inconclusive_marks(svg_text, rep.markdown, inconclusive_qubits=(7, 8, 9))
