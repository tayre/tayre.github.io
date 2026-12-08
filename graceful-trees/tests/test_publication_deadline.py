"""Protect audited publication from late archive delays without relaxing evidence."""

import ast
import json
import re
from pathlib import Path

import pytest
import yaml

PROJECT = Path(__file__).resolve().parents[1]
WORKFLOW_PATH = PROJECT.parent / ".github/workflows/graceful-research.yml"
if not WORKFLOW_PATH.exists():
    WORKFLOW_PATH = PROJECT / "workflows/graceful-research.yml"
WORKFLOW = yaml.load(WORKFLOW_PATH.read_text(), Loader=yaml.BaseLoader)


def publication_enabled(
    result="success",
    audit="success",
    full="123",
    compact="456",
    campaign="nightly-v1",
    ref="refs/heads/master",
):
    """Evaluate the workflow's actual narrow boolean gate, including late failures.

    An explicit status function is necessary to override GitHub's implicit
    success() gate after an unsuccessful prerequisite job.
    """
    condition = WORKFLOW["jobs"]["dashboard"]["if"]
    assert "always()" in condition
    values = {
        "needs.research.result": result,
        "needs.research.outputs.audit_outcome": audit,
        "needs.research.outputs.artifact_id": full,
        "needs.research.outputs.publication_artifact_id": compact,
        "needs.research.outputs.campaign": campaign,
        "github.ref": ref,
    }
    expression = condition.replace("always()", "True").replace("&&", " and ").replace("||", " or ")
    expression = re.sub(
        r"needs\.research\.(?:outputs\.[a-z_]+|result)|github\.ref",
        lambda match: repr(values[match.group(0)]),
        expression,
    )
    tree = ast.parse(expression, mode="eval")
    allowed = (
        ast.Expression,
        ast.BoolOp,
        ast.And,
        ast.Or,
        ast.Compare,
        ast.Eq,
        ast.NotEq,
        ast.Constant,
    )
    assert all(isinstance(node, allowed) for node in ast.walk(tree))
    return eval(compile(tree, "<workflow-publication-gate>", "eval"), {"__builtins__": {}})


def test_checkpoint_stays_first_and_compact_metadata_precedes_bulk_archive():
    steps = WORKFLOW["jobs"]["research"]["steps"]
    positions = {step.get("id", step.get("name")): i for i, step in enumerate(steps)}
    assert positions["audit"] < positions["Preserve cumulative checkpoint"]
    assert positions["Preserve cumulative checkpoint"] < positions["publication_bundle"]
    assert positions["publication_bundle"] < positions["publication"] < positions["results"]
    bundle = steps[positions["publication_bundle"]]
    compact = steps[positions["publication"]]
    assert "steps.audit.outcome == 'success'" in bundle["if"]
    assert "steps.publication_bundle.outcome == 'success'" in compact["if"]
    assert compact["with"]["if-no-files-found"] == "error"


@pytest.mark.parametrize("result", ["success", "failure", "cancelled"])
def test_completed_audited_artifacts_survive_late_job_failure(result):
    assert publication_enabled(result=result)


@pytest.mark.parametrize("result", ["success", "failure", "cancelled"])
@pytest.mark.parametrize("audit", ["failure", "cancelled", "skipped", ""])
def test_failed_or_absent_audit_never_publishes_even_with_artifacts(result, audit):
    assert not publication_enabled(result=result, audit=audit)


@pytest.mark.parametrize(
    "change", [{"full": ""}, {"compact": ""}, {"campaign": "smoke"}, {"ref": "refs/heads/other"}]
)
def test_publication_requires_complete_evidence_and_correct_scope(change):
    assert not publication_enabled(result="cancelled", **change)


def test_repair_preserves_compute_limits_retention_and_checkpoint_compression():
    research = WORKFLOW["jobs"]["research"]
    assert research["timeout-minutes"] == "75"
    assert json.loads((PROJECT / "configs/nightly.json").read_text())["budget_seconds"] == 3600
    assert WORKFLOW["on"]["workflow_dispatch"]["inputs"]["budget_minutes"]["default"] == "60"
    uploads = [step for step in research["steps"] if "upload-artifact@" in step.get("uses", "")]
    assert len(uploads) == 3
    assert all(step["with"]["retention-days"] == "14" for step in uploads)
    full = next(step for step in uploads if step.get("id") == "results")
    checkpoint = next(step for step in uploads if step["name"] == "Preserve cumulative checkpoint")
    assert full["if"] == "always()" and full["with"]["compression-level"] == "1"
    assert checkpoint["with"]["compression-level"] == "9"
