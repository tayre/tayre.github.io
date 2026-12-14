"""Independent witness and transfer-certificate checks for G(2,l)."""

import copy
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT = Path(__file__).resolve().parents[1]
SCRIPT = PROJECT / "scripts/check_mixed_core_transfer.py"
SPEC = importlib.util.spec_from_file_location("mixed_core_transfer", SCRIPT)
CHECKER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECKER)


@pytest.mark.parametrize("ell", [2, 3, 4, 5, 10, 100, 1000])
def test_transfer_hypotheses_final_family_and_both_central_zeros(ell):
    record = CHECKER.construct(ell)
    q = 4 * ell + 15
    moves = CHECKER.verify_transfers(record)
    assert len(moves) == 3
    assert [move["leaf_labels"] for move in moves] == [[6, q - 8], [7, q - 6], [9, q - 10]]
    result = CHECKER.verify(record)
    assert result["branch_leaf_counts"] == [4, 5, 2 * ell, 2 * ell + 1]
    complement = {**record, "labels": [q - x for x in record["labels"]]}
    assert CHECKER.verify(complement, zero_center=0)["central_edge_maximum"]


def test_saved_small_witnesses_and_evidence_boundaries():
    evidence = json.loads((PROJECT / "examples/mixed-core-transfer.json").read_text())
    assert {sample["parameter_l"] for sample in evidence["samples"]} == {2, 3}
    for sample in evidence["samples"]:
        assert CHECKER.verify(sample) == sample["verification"]
        assert CHECKER.verify_transfers(sample) == sample["transfer_verification"]
    assert len(evidence["checks"]) == 14
    assert evidence["seed"] is None
    assert not evidence["novelty_claimed"]
    assert not evidence["lean_verified"]
    assert not evidence["universal_proof_machine_verified"]


@pytest.mark.parametrize("ell", [True, False, 1, 0, -1, 2.0])
def test_parameters_outside_the_claim_are_rejected(ell):
    with pytest.raises(ValueError):
        CHECKER.construct(ell)


@pytest.mark.parametrize(
    "change", ["missing_edge", "duplicate_edge", "label", "difference", "root"]
)
def test_verifier_rejects_tampered_final_witness(change):
    record = copy.deepcopy(CHECKER.construct(3))
    if change == "missing_edge":
        record["input"]["edges"].pop()
    elif change == "duplicate_edge":
        record["input"]["edges"][-1] = record["input"]["edges"][0][:]
    elif change == "label":
        record["labels"][3] = record["labels"][4]
    elif change == "difference":
        record["labels"][3], record["labels"][6] = record["labels"][6], record["labels"][3]
    else:
        record["labels"] = [27 - x for x in record["labels"]]
    with pytest.raises(ValueError):
        CHECKER.verify(record)


def test_graceful_source_is_not_mistaken_for_the_target_family():
    source = CHECKER.SOURCE.construct(4)
    source["parameter_l"] = 3
    with pytest.raises(ValueError, match="branch counts"):
        CHECKER.verify(source)


@pytest.mark.parametrize(
    "change", ["origin", "receiver", "repeat_leaf", "non_leaf", "source", "order"]
)
def test_rejects_invalid_transfer_trace_even_with_valid_final_witness(change):
    record = copy.deepcopy(CHECKER.construct(3))
    if change == "origin":
        record["transfers"][0]["from"] = 0
    elif change == "receiver":
        record["transfers"][0]["to"] = 1
    elif change == "repeat_leaf":
        record["transfers"][0]["leaves"][1] = record["transfers"][0]["leaves"][0]
    elif change == "non_leaf":
        record["transfers"][0]["leaves"][0] = 0
    elif change == "source":
        record["source"]["labels"][3], record["source"]["labels"][4] = (
            record["source"]["labels"][4],
            record["source"]["labels"][3],
        )
    else:
        record["transfers"] = record["transfers"][1:]
    assert CHECKER.verify(record)["graceful"]
    with pytest.raises(ValueError):
        CHECKER.verify_transfers(record)


def test_standalone_cli_and_existing_evidence_protection(tmp_path):
    output = tmp_path / "evidence.json"
    args = [sys.executable, "-S", str(SCRIPT), "--seconds", "10", "--output", str(output)]
    run = subprocess.run(args, capture_output=True, text=True, timeout=30, check=True)
    assert json.loads(run.stdout)["verified_witnesses"] == 14
    original = output.read_bytes()
    repeat = subprocess.run(args, capture_output=True, text=True, timeout=30)
    assert repeat.returncode != 0 and "overwrite" in repeat.stderr
    assert output.read_bytes() == original


@pytest.mark.parametrize("seconds", [0, -1, float("inf"), float("nan")])
def test_bad_validation_budgets_are_rejected(seconds):
    with pytest.raises(ValueError, match="finite and positive"):
        CHECKER.finite_checks(seconds)
