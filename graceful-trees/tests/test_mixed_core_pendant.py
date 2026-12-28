"""Independent checks of the mixed-core pendant witnesses and their provenance."""

import copy
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT = Path(__file__).resolve().parents[1]
SCRIPT = PROJECT / "scripts/check_mixed_core_pendant.py"
SPEC = importlib.util.spec_from_file_location("mixed_core_pendant", SCRIPT)
CHECKER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECKER)


@pytest.mark.parametrize("ell", [1, 2, 3, 4, 5, 10, 100, 1000])
def test_family_stages_matching_bound_and_complement(ell):
    record = CHECKER.construct(ell)
    stages = CHECKER.verify_stages(record)
    assert stages["checked_stages"] == 4
    assert stages["old_attachment_differences"] == [1, 2 * ell + 8]
    assert stages["new_attachment_differences"] == [2 * ell + 8, 1]
    result = CHECKER.verify(record)
    assert result["branch_leaf_counts"] == [2, 3, 2 * ell, 2 * ell + 1]
    assert result["matching_number"] == 5
    assert result["matching_deficiency"] == 4 * ell + 2
    assert record["labels"][record["roles"]["D"]] == 4 * ell + 11
    complemented = {**record, "labels": [4 * ell + 11 - x for x in record["labels"]]}
    assert CHECKER.verify(complemented)["pendant_maximum"]


def test_saved_evidence_rechecks_without_reconstruction():
    evidence = json.loads((PROJECT / "examples/mixed-core-pendant.json").read_text())
    assert evidence["source_sha256"] == hashlib.sha256(SCRIPT.read_bytes()).hexdigest()
    assert {sample["parameter_l"] for sample in evidence["samples"]} == {1, 5}
    for sample in evidence["samples"]:
        assert CHECKER.verify(sample) == sample["verification"]
        assert CHECKER.verify_stages(sample) == sample["stage_verification"]
    assert evidence["verified_final_witnesses"] == 16
    assert evidence["verified_construction_stages"] == 32
    assert evidence["seed"] is None and evidence["solver_used"] is False
    assert evidence["novelty_claimed"] is False and evidence["lean_verified"] is False
    assert evidence["universal_proof_machine_verified"] is False


@pytest.mark.parametrize("ell", [True, False, 0, -1, 1.0, "1"])
def test_invalid_family_parameter(ell):
    with pytest.raises(ValueError, match="integer l>=1"):
        CHECKER.construct(ell)


@pytest.mark.parametrize(
    "change",
    ["missing_edge", "duplicate_edge", "self_loop", "label", "difference", "role", "disconnected"],
)
def test_rejects_corrupted_final_witness(change):
    record = copy.deepcopy(CHECKER.construct(3))
    edges, labels, roles = record["input"]["edges"], record["labels"], record["roles"]
    if change == "missing_edge":
        edges.pop()
    elif change == "duplicate_edge":
        edges[-1] = edges[0][:]
    elif change == "self_loop":
        edges[-1] = [0, 0]
    elif change == "label":
        labels[0] = labels[1]
    elif change == "difference":
        labels[roles["A"]], labels[roles["B"]] = labels[roles["B"]], labels[roles["A"]]
    elif change == "role":
        roles["A"] = roles["C"]
    else:
        central = next(e for e in edges if set(e) == {roles["c"], roles["d"]})
        edges.remove(central)
        leaves = [v for u, v in edges if u == roles["A"]]
        edges.append(leaves)
    with pytest.raises(ValueError):
        CHECKER.verify(record)


def test_graceful_star_is_rejected_as_wrong_family():
    record = copy.deepcopy(CHECKER.construct(1))
    record["input"]["edges"] = [[0, v] for v in range(1, 16)]
    record["labels"] = list(range(16))
    with pytest.raises(ValueError, match="core adjacency"):
        CHECKER.verify(record)


@pytest.mark.parametrize(
    "change", ["matching_overlap", "matching_nonedge", "cover_missing", "cover_repeat"]
)
def test_matching_certificate_is_checked(change):
    record = copy.deepcopy(CHECKER.construct(2))
    if change == "matching_overlap":
        record["matching"][1] = record["matching"][0][:]
    elif change == "matching_nonedge":
        record["matching"][0] = [record["roles"]["A"], record["roles"]["D"]]
    elif change == "cover_missing":
        record["vertex_cover"][0] = record["matching"][1][1]
    else:
        record["vertex_cover"][1] = record["vertex_cover"][0]
    with pytest.raises(ValueError):
        CHECKER.verify(record)


@pytest.mark.parametrize("change", ["origin", "destination", "roots", "seed_labels", "seed_edge"])
def test_valid_final_witness_does_not_validate_false_trace(change):
    record = copy.deepcopy(CHECKER.construct(3))
    if change == "origin":
        record["component_move"]["from"] = record["roles"]["A"]
    elif change == "destination":
        record["component_move"]["to"] = record["roles"]["B"]
    elif change == "roots":
        record["component_move"]["roots"] = [record["roles"]["A"], record["roles"]["C"]]
    elif change == "seed_labels":
        record["source"]["labels"][0] = record["source"]["labels"][1]
    else:
        record["source"]["input"]["edges"].pop()
    assert CHECKER.verify(record)["graceful"]
    with pytest.raises(ValueError):
        CHECKER.verify_stages(record)


@pytest.mark.parametrize("seconds", [0, -1, float("inf"), float("nan")])
def test_invalid_budgets(seconds):
    with pytest.raises(ValueError, match="finite and positive"):
        CHECKER.finite_checks(seconds)


def test_exhausted_budget_is_unknown_not_negative(monkeypatch):
    ticks = iter([0.0, 2.0])
    monkeypatch.setattr(CHECKER.time, "monotonic", lambda: next(ticks))
    with pytest.raises(TimeoutError, match="no negative conclusion"):
        CHECKER.finite_checks(1.0)


def test_cli_has_parent_limit_and_protects_existing_evidence(tmp_path):
    output = tmp_path / "evidence.json"
    command = [sys.executable, "-S", str(SCRIPT), "--seconds", "10", "--output", str(output)]
    run = subprocess.run(command, capture_output=True, text=True, timeout=20, check=True)
    assert json.loads(run.stdout)["verified_final_witnesses"] == 16
    original = output.read_bytes()
    again = subprocess.run(command, capture_output=True, text=True, timeout=20)
    assert again.returncode != 0 and "overwrite" in again.stderr
    assert output.read_bytes() == original
