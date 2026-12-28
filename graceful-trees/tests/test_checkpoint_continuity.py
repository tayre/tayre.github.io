"""A late-cancelled published run must survive subsequent checkpoint selection."""

import base64
import copy
import hashlib
import importlib.util
import io
import json
import sqlite3
import urllib.error
import zipfile
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/restore_checkpoint.py"
SPEC = importlib.util.spec_from_file_location("restore_continuity", SCRIPT)
restore = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(restore)


def manifest(run_id):
    return {
        "run_id": run_id,
        "started_at": "2026-12-26T12:00:00+00:00",
        "stop_reason": "case_limit",
    }


def anchor():
    return {
        "workflow_run": 2,
        "run_id": "published",
        "history": [manifest("old"), manifest("published")],
    }


def archive(tmp_path, name, run_ids, *, alter=None):
    database = tmp_path / f"{name}.sqlite"
    with sqlite3.connect(database) as db:
        db.execute("CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT)")
        db.execute("INSERT INTO metadata VALUES ('campaign',?)", (json.dumps("nightly-v1"),))
        db.execute("CREATE TABLE runs(run_id TEXT PRIMARY KEY,manifest TEXT)")
        for run_id in run_ids:
            row = manifest(run_id)
            if alter:
                alter(row)
            db.execute("INSERT INTO runs VALUES (?,?)", (run_id, json.dumps(row)))
    raw = database.read_bytes()
    metadata = {
        "schema_version": 1,
        "campaign": "nightly-v1",
        "run_id": run_ids[-1],
        "sha256": hashlib.sha256(raw).hexdigest(),
    }
    result = io.BytesIO()
    with zipfile.ZipFile(result, "w") as zf:
        zf.writestr("research.sqlite", raw)
        zf.writestr("checkpoint.json", json.dumps(metadata))
    return result.getvalue()


def run(run_id, conclusion="success"):
    return {
        "id": run_id,
        "head_branch": "master",
        "status": "completed",
        "conclusion": conclusion,
        "event": "schedule",
        "run_attempt": 1,
    }


def jobs(**conclusions):
    names = [
        "Run bounded research",
        "Independently audit results",
        "Preserve cumulative checkpoint",
    ]
    return {
        "total_count": 1,
        "jobs": [
            {
                "name": "research",
                "steps": [
                    {"name": name, "conclusion": conclusions.get(name, "success")} for name in names
                ],
            }
        ],
    }


def fetcher(runs, archives, *, job_response=None):
    calls = []

    def fetch(url, token, *, binary=False):
        calls.append(url)
        if "/workflows/" in url:
            return {"workflow_runs": runs}
        if "/attempts/" in url and "/jobs?" in url:
            return jobs() if job_response is None else job_response
        if "/runs/" in url and "/artifacts?" in url:
            rid = int(url.split("/runs/")[1].split("/")[0])
            return {
                "artifacts": [
                    {"name": "graceful-checkpoint-nightly-v1", "expired": False, "id": rid}
                ]
            }
        assert binary
        rid = int(url.split("/artifacts/")[1].split("/")[0])
        return archives[rid]

    return fetch, calls


def test_diverged_success_is_rejected_then_published_cancelled_checkpoint_restored(tmp_path):
    data = {
        3: archive(tmp_path, "diverged", ["old", "diverged"]),
        2: archive(tmp_path, "published", ["old", "published"]),
    }
    fetch, calls = fetcher([run(3), run(2, "cancelled"), run(1)], data)
    destination = tmp_path / "restored.sqlite"
    diagnostics = {}
    result = restore.restore(
        "owner/repo",
        "master",
        "nightly-v1",
        4,
        "token",
        destination,
        fetch,
        published_history=anchor(),
        diagnostics=diagnostics,
    )
    assert result["workflow_run"] == 2 and result["checkpoint_run"] == "published"
    assert diagnostics["rejected_lineages"] == 1
    with sqlite3.connect(destination) as db:
        assert db.execute("SELECT run_id FROM runs ORDER BY rowid").fetchall() == [
            ("old",),
            ("published",),
        ]
    assert any("/runs/2/attempts/1/jobs?" in url for url in calls)
    assert not list(tmp_path.glob(".checkpoint-*"))


def test_newer_successful_extension_is_retained(tmp_path):
    fetch, _ = fetcher(
        [run(3), run(2, "cancelled")],
        {3: archive(tmp_path, "extended", ["old", "published", "next"])},
    )
    result = restore.restore(
        "owner/repo",
        "master",
        "nightly-v1",
        4,
        "t",
        tmp_path / "result.sqlite",
        fetch,
        published_history=anchor(),
    )
    assert result["workflow_run"] == 3 and result["checkpoint_run"] == "next"


def test_many_newer_diverged_checkpoints_cannot_crowd_out_public_anchor(tmp_path):
    data = {
        20: archive(tmp_path, "diverged", ["old", "diverged"]),
        2: archive(tmp_path, "published", ["old", "published"]),
    }
    fetch, calls = fetcher([*[run(i) for i in range(20, 2, -1)], run(2, "cancelled")], data)
    result = restore.restore(
        "owner/repo",
        "master",
        "nightly-v1",
        21,
        "t",
        tmp_path / "restored.sqlite",
        fetch,
        published_history=anchor(),
    )
    assert result["workflow_run"] == result["published_workflow_run"] == 2
    assert result["rejected_lineages"] == 1
    assert len([url for url in calls if url.endswith("/zip")]) == 2
    assert not any("/runs/19/" in url for url in calls)


@pytest.mark.parametrize("change", ["missing", "reordered", "manifest"])
def test_prefix_mismatch_cannot_publish_destination(tmp_path, change):
    ids = (
        ["old"]
        if change == "missing"
        else ["published", "old"]
        if change == "reordered"
        else ["old", "published"]
    )
    alter = (lambda row: row.update(stop_reason="different")) if change == "manifest" else None
    raw = archive(tmp_path, "source", ids, alter=alter)
    destination = tmp_path / "restored.sqlite"
    with pytest.raises(restore.RestoreError, match="published history") as caught:
        restore.unpack_checkpoint(raw, destination, "nightly-v1", published_history=anchor())
    assert caught.value.code == "published_history_mismatch"
    assert not destination.exists() and not list(tmp_path.glob(".checkpoint-*"))


@pytest.mark.parametrize(
    "name",
    ["Run bounded research", "Independently audit results", "Preserve cumulative checkpoint"],
)
@pytest.mark.parametrize("conclusion", ["failure", "cancelled", "skipped"])
def test_failed_required_step_never_qualifies_checkpoint(tmp_path, name, conclusion):
    fetch, calls = fetcher([run(2, "cancelled")], {}, job_response=jobs(**{name: conclusion}))
    with pytest.raises(restore.RestoreError) as caught:
        restore.restore(
            "owner/repo",
            "master",
            "nightly-v1",
            4,
            "t",
            tmp_path / "result.sqlite",
            fetch,
            published_history=anchor(),
        )
    assert caught.value.code == "published_checkpoint_unavailable"
    assert not any("/artifacts/" in url for url in calls)


def test_jobs_are_attempt_scoped_and_must_be_complete_and_unambiguous():
    candidate = run(2, "cancelled")
    candidate["run_attempt"] = 3
    response = jobs()
    urls = []

    def fetch(url, token):
        urls.append(url)
        return response

    assert restore.completed_checkpoint_steps(
        candidate, "https://api.github.com/repos/o/r", "t", fetch
    )
    assert "/attempts/3/jobs?" in urls[-1]
    response["total_count"] = 2
    assert not restore.completed_checkpoint_steps(candidate, "base", "t", fetch)
    response["jobs"] *= 2
    assert not restore.completed_checkpoint_steps(candidate, "base", "t", fetch)
    candidate["status"] = "in_progress"
    assert not restore.completed_checkpoint_steps(candidate, "base", "t", fetch)


def test_corrupt_candidate_does_not_trigger_lineage_fallback(tmp_path):
    fetch, calls = fetcher([run(3), run(2, "cancelled")], {3: b"not a zip"})
    with pytest.raises(zipfile.BadZipFile):
        restore.restore(
            "owner/repo",
            "master",
            "nightly-v1",
            4,
            "t",
            tmp_path / "result.sqlite",
            fetch,
            published_history=anchor(),
        )
    assert not any("/runs/2/" in url for url in calls)


def test_missing_published_checkpoint_never_initializes_empty_campaign(tmp_path):
    fetch, _ = fetcher([], {})
    with pytest.raises(restore.RestoreError) as caught:
        restore.restore(
            "owner/repo",
            "master",
            "nightly-v1",
            4,
            "t",
            tmp_path / "result.sqlite",
            fetch,
            published_history=anchor(),
        )
    assert caught.value.code == "published_checkpoint_unavailable"


def test_divergent_downloads_have_a_separate_bounded_limit(tmp_path, monkeypatch):
    monkeypatch.setattr(restore, "MAX_LINEAGE_CANDIDATES", 1)
    fetch, calls = fetcher(
        [run(3), run(2)], {3: archive(tmp_path, "diverged", ["old", "diverged"])}
    )
    with pytest.raises(restore.RestoreError) as caught:
        restore.restore(
            "owner/repo",
            "master",
            "nightly-v1",
            4,
            "t",
            tmp_path / "result.sqlite",
            fetch,
            published_history=anchor(),
        )
    assert caught.value.code == "lineage_lookup_limit"
    assert len([url for url in calls if url.endswith("/zip")]) == 1


def public_feed():
    return {
        "schema_version": 1,
        "source": "github-actions",
        "repository": "owner/repo",
        "campaign": "nightly-v1",
        "audit": {"passed": True},
        "workflow": {"run_id": 2},
        "run_id": "published",
        "history": [{"run": i, **manifest(rid)} for i, rid in enumerate(["old", "published"], 1)],
    }


def git_fetch(feed, *, truncated=False):
    raw = json.dumps(feed).encode()
    responses = {
        "ref": {"object": {"sha": "a" * 40}},
        "commits": {"tree": {"sha": "b" * 40}},
        "trees": {
            "truncated": truncated,
            "tree": [
                {
                    "path": "campaigns/nightly-v1.json",
                    "type": "blob",
                    "mode": "100644",
                    "sha": "c" * 40,
                }
            ],
        },
        "blobs": {
            "encoding": "base64",
            "size": len(raw),
            "content": base64.b64encode(raw).decode(),
        },
    }

    def fetch(url, token):
        return responses[url.split("/git/")[1].split("/")[0]]

    return fetch


def test_published_feed_is_loaded_from_immutable_authenticated_git_objects():
    saved = restore.published_anchor(
        "owner/repo", "nightly-v1", "t", fetch=git_fetch(public_feed())
    )
    assert saved["history"] == anchor()["history"] and saved["workflow_run"] == 2
    assert len(saved["feed_sha256"]) == 64


@pytest.mark.parametrize(
    "change", ["repository", "campaign", "audit", "run_id", "history", "truncated"]
)
def test_invalid_public_feed_fails_closed(change):
    feed = copy.deepcopy(public_feed())
    if change in {"repository", "campaign", "run_id"}:
        feed[change] = "wrong"
    elif change == "audit":
        feed["audit"]["passed"] = False
    elif change == "history":
        feed["history"][1]["run_id"] = "old"
    with pytest.raises(restore.RestoreError) as caught:
        restore.published_anchor(
            "owner/repo", "nightly-v1", "t", fetch=git_fetch(feed, truncated=change == "truncated")
        )
    assert caught.value.code == "published_feed_invalid"


@pytest.mark.parametrize("status", [401, 403, 404, 500])
def test_only_absent_publication_branch_permits_no_anchor(status):
    def fetch(url, token):
        raise urllib.error.HTTPError(url, status, "error", {}, None)

    if status == 404:
        assert restore.published_anchor("owner/repo", "nightly-v1", "t", fetch=fetch) is None
    else:
        with pytest.raises(urllib.error.HTTPError):
            restore.published_anchor("owner/repo", "nightly-v1", "t", fetch=fetch)


def test_cli_supplies_anchor_for_published_nightly_campaign(tmp_path, monkeypatch):
    for key, value in {
        "GITHUB_REPOSITORY": "owner/repo",
        "GITHUB_REF_NAME": "master",
        "GITHUB_RUN_ID": "4",
        "GITHUB_TOKEN": "t",
    }.items():
        monkeypatch.setenv(key, value)
    monkeypatch.setattr(restore, "published_anchor", lambda *args: anchor())

    def recover(*args, **kwargs):
        assert kwargs["published_history"] == anchor()
        return {"restored": True}

    monkeypatch.setattr(restore, "restore", recover)
    assert (
        restore.main(
            ["--campaign", "nightly-v1", "--destination", str(tmp_path / "previous.sqlite")]
        )
        == 0
    )
