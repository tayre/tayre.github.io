"""Independent witness checks for the explicit ordinary mixed-core construction."""

import copy
import importlib.util
import json
from pathlib import Path

import pytest

PROJECT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "ordinary_mixed_core", PROJECT / "scripts/check_mixed_core_ordinary.py"
)
CHECKER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECKER)


def test_archived_positive_witnesses():
    evidence = json.loads((PROJECT / "examples/mixed-core-ordinary-center.json").read_text())
    assert {sample["parameter_l"] for sample in evidence["samples"]} == {3, 5}
    for sample in evidence["samples"]:
        assert CHECKER.verify(sample) == sample["verification"]
    assert not evidence["lean_verified"]
    assert not evidence["universal_proof_machine_verified"]


@pytest.mark.parametrize("ell", [3, 4, 5, 6, 20])
def test_root_extremes_and_complement(ell):
    record = CHECKER.construct(ell)
    assert record["input"]["n"] == 4 * ell + 12
    result = CHECKER.verify(record)
    assert result["graceful"] and not result["alpha"]
    complement = {**record, "labels": [4 * ell + 11 - x for x in record["labels"]]}
    result = CHECKER.verify(complement, zero_center=0)
    assert result["central_edge_maximum"] and not result["alpha"]


@pytest.mark.parametrize("ell", [True, 2, 0, -1, 3.0])
def test_parameter_outside_proved_formula(ell):
    with pytest.raises(ValueError):
        CHECKER.construct(ell)


@pytest.mark.parametrize("change", ["edge", "duplicate", "label", "difference", "root"])
def test_rejects_tampered_evidence(change):
    record = copy.deepcopy(CHECKER.construct(5))
    if change == "edge":
        record["input"]["edges"][-1][0] = 9
    elif change == "duplicate":
        record["input"]["edges"][-1] = record["input"]["edges"][0][:]
    elif change == "label":
        record["labels"][3] = record["labels"][4]
    elif change == "difference":
        record["labels"][3], record["labels"][6] = record["labels"][6], record["labels"][3]
    else:
        record["labels"] = [31 - x for x in record["labels"]]
    with pytest.raises(ValueError):
        CHECKER.verify(record)
