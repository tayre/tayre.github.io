"""Restore an audited same-branch checkpoint without abandoning published history.

No third-party action, personal access token or paid service is required. Network
failures fail closed; they must not silently reset an established campaign.
"""

import argparse
import base64
import hashlib
import io
import json
import os
import re
import shutil
import sqlite3
import stat
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from contextlib import closing
from pathlib import Path

MAX_ARCHIVE_BYTES = 1024 * 1024 * 1024
MAX_DATABASE_BYTES = 8 * 1024 * 1024 * 1024
MAX_MEMORY_DOWNLOAD_BYTES = 256 * 1024 * 1024
DISK_RESERVE_BYTES = 256 * 1024 * 1024
CHUNK_BYTES = 1024 * 1024
DOWNLOAD_SECONDS = 600
MAX_FEED_BYTES = 4 * 1024 * 1024
MAX_RUN_MANIFEST_BYTES = 4 * 1024 * 1024
MAX_LINEAGE_CANDIDATES = 3


class RestoreError(ValueError):
    """A safe diagnostic whose details contain locally measured sizes only."""

    def __init__(self, code, message, **details):
        super().__init__(message)
        self.code, self.details = code, details


def require_space(directory, needed):
    free = shutil.disk_usage(directory).free
    if free < needed + DISK_RESERVE_BYTES:
        raise RestoreError(
            "insufficient_disk_space",
            "insufficient disk space for checkpoint restoration and reserve",
            available_bytes=free,
            needed_bytes=needed,
            reserve_bytes=DISK_RESERVE_BYTES,
        )


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urllib.parse.urlparse(newurl).scheme != "https":
            raise ValueError("refusing non-HTTPS artifact redirect")
        redirected = super().redirect_request(req, fp, code, msg, headers, newurl)
        if urllib.parse.urlparse(req.full_url).hostname != urllib.parse.urlparse(newurl).hostname:
            redirected.remove_header("Authorization")
        return redirected


def authenticated_request(url, token):
    return urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "graceful-tree-research",
        },
    )


def get(url, token, *, binary=False):
    """Small API/publication fetches; checkpoint downloads use download_archive."""
    limit = MAX_MEMORY_DOWNLOAD_BYTES if binary else 10 * 1024 * 1024
    with urllib.request.build_opener(SafeRedirect()).open(
        authenticated_request(url, token), timeout=30
    ) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise RestoreError("response_size_limit", "response exceeds its bounded memory limit")
    return data if binary else json.loads(data)


def download_archive(url, token, destination):
    """Stream authenticated artifact bytes to a private temporary path.

    Limits apply to actual bytes, not only Content-Length. The total deadline is
    checked between reads; the socket timeout bounds inactivity, not a trickling
    response's wall time. The enclosing workflow supplies the hard outer limit.
    """
    destination = Path(destination)
    created = False
    started = time.monotonic()
    try:
        with urllib.request.build_opener(SafeRedirect()).open(
            authenticated_request(url, token), timeout=30
        ) as response:
            declared = response.headers.get("Content-Length")
            declared = int(declared) if declared is not None else None
            if declared is not None and not 0 <= declared <= MAX_ARCHIVE_BYTES:
                raise RestoreError(
                    "archive_size_limit",
                    "checkpoint archive exceeds download bound",
                    archive_bytes=declared,
                    limit_bytes=MAX_ARCHIVE_BYTES,
                )
            require_space(destination.parent, declared or CHUNK_BYTES)
            total = 0
            with destination.open("xb") as handle:
                created = True
                while True:
                    if time.monotonic() - started > DOWNLOAD_SECONDS:
                        raise RestoreError("download_time_limit", "checkpoint download timed out")
                    chunk = response.read(CHUNK_BYTES)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > MAX_ARCHIVE_BYTES:
                        raise RestoreError(
                            "archive_size_limit",
                            "checkpoint archive exceeds download bound",
                            archive_bytes=total,
                            limit_bytes=MAX_ARCHIVE_BYTES,
                        )
                    require_space(destination.parent, len(chunk))
                    handle.write(chunk)
            if declared is not None and total != declared:
                raise RestoreError("incomplete_download", "checkpoint download length mismatch")
        return total
    except BaseException:
        if created:
            destination.unlink(missing_ok=True)
        raise


def published_anchor(repository, campaign, token, *, fetch=None):
    """Read an immutable public-feed snapshot through the authenticated Git API.

    Only a genuinely absent branch/feed means no published lineage yet. Other
    access errors or malformed snapshots stop restoration rather than reset it.
    """
    fetch = get if fetch is None else fetch
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
        raise ValueError("invalid repository")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", campaign):
        raise ValueError("invalid campaign")
    base = f"https://api.github.com/repos/{repository}"
    try:
        ref = fetch(f"{base}/git/ref/heads/graceful-progress", token)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None
        raise
    commit_id = ref["object"]["sha"]
    if not re.fullmatch(r"[a-f0-9]{40}", commit_id):
        raise RestoreError("published_feed_invalid", "invalid published commit identity")
    commit = fetch(f"{base}/git/commits/{commit_id}", token)
    tree_id = commit["tree"]["sha"]
    if not re.fullmatch(r"[a-f0-9]{40}", tree_id):
        raise RestoreError("published_feed_invalid", "invalid published tree identity")
    tree = fetch(f"{base}/git/trees/{tree_id}?recursive=1", token)
    if tree.get("truncated"):
        raise RestoreError("published_feed_invalid", "published tree is truncated")
    entries = [row for row in tree["tree"] if row["path"] == f"campaigns/{campaign}.json"]
    if not entries:
        return None
    if len(entries) != 1 or entries[0].get("type") != "blob" or entries[0].get("mode") != "100644":
        raise RestoreError("published_feed_invalid", "invalid published feed entry")
    blob_id = entries[0]["sha"]
    if not re.fullmatch(r"[a-f0-9]{40}", blob_id):
        raise RestoreError("published_feed_invalid", "invalid published blob identity")
    blob = fetch(f"{base}/git/blobs/{blob_id}", token)
    size = blob.get("size")
    if blob.get("encoding") != "base64" or type(size) is not int or not 0 < size <= MAX_FEED_BYTES:
        raise RestoreError("published_feed_invalid", "published feed exceeds format or size bound")
    raw = base64.b64decode("".join(blob["content"].split()), validate=True)
    if len(raw) != size:
        raise RestoreError("published_feed_invalid", "published blob length mismatch")
    feed = json.loads(raw)
    history = feed.get("history")
    if (
        feed.get("schema_version") != 1
        or feed.get("source") != "github-actions"
        or feed.get("repository") != repository
        or feed.get("campaign") != campaign
        or feed.get("audit", {}).get("passed") is not True
        or not isinstance(history, list)
        or not history
        or len(history) > 10000
        or type(feed.get("workflow", {}).get("run_id")) is not int
    ):
        raise RestoreError("published_feed_invalid", "invalid published feed identity or audit")
    seen = set()
    for i, row in enumerate(history, 1):
        if (
            not isinstance(row, dict)
            or row.get("run") != i
            or any(
                not isinstance(row.get(k), str) or not 0 < len(row[k]) <= 256
                for k in ("run_id", "started_at", "stop_reason")
            )
            or row["run_id"] in seen
        ):
            raise RestoreError("published_feed_invalid", "invalid published history")
        seen.add(row["run_id"])
    if history[-1]["run_id"] != feed.get("run_id"):
        raise RestoreError("published_feed_invalid", "published history identity mismatch")
    return {
        "workflow_run": feed["workflow"]["run_id"],
        "run_id": feed["run_id"],
        "feed_sha256": hashlib.sha256(raw).hexdigest(),
        "history": [
            {k: row[k] for k in ("run_id", "started_at", "stop_reason")} for row in history
        ],
    }


def verify_published_history(connection, anchor):
    """Check ordered run identity/manifest prefix, not a fresh witness/count audit."""
    expected = anchor["history"]
    rows = connection.execute(
        "SELECT run_id, length(manifest), substr(manifest,1,?) FROM runs ORDER BY rowid LIMIT ?",
        (MAX_RUN_MANIFEST_BYTES + 1, len(expected)),
    )
    for saved in expected:
        row = rows.fetchone()
        if row is None or row[0] != saved["run_id"]:
            raise RestoreError(
                "published_history_mismatch", "checkpoint would abandon published history"
            )
        if row[1] > MAX_RUN_MANIFEST_BYTES:
            raise RestoreError("manifest_size_limit", "oversized run manifest")
        manifest = json.loads(row[2])
        if any(manifest.get(key) != saved[key] for key in ("run_id", "started_at", "stop_reason")):
            raise RestoreError(
                "published_history_mismatch", "checkpoint would rewrite published history"
            )


def completed_checkpoint_steps(run, base, token, fetch):
    """A late job failure cannot invalidate an already uploaded audited checkpoint."""
    attempt = run.get("run_attempt")
    if run.get("status") != "completed" or type(attempt) is not int or attempt < 1:
        return False
    result = fetch(f"{base}/actions/runs/{run['id']}/attempts/{attempt}/jobs?per_page=100", token)
    jobs = result["jobs"]
    if result.get("total_count", len(jobs)) != len(jobs):
        return False  # No inference from a truncated job listing.
    research = [job for job in jobs if job.get("name") == "research"]
    if len(research) != 1:
        return False
    required = {
        "Run bounded research",
        "Independently audit results",
        "Preserve cumulative checkpoint",
    }
    steps = research[0].get("steps", [])
    for name in required:
        matches = [step for step in steps if step.get("name") == name]
        if len(matches) != 1 or matches[0].get("conclusion") != "success":
            return False
    return True


def unpack_checkpoint(data, destination, campaign, *, diagnostics=None, published_history=None):
    """Verify a file-backed ZIP without materializing its database in memory.

    Bytes remain supported for callers with small fixture archives. A unique
    adjacent temporary file keeps publication on the same filesystem. Linking it
    into place is atomic and fails if any destination appeared during validation.
    """
    destination = Path(destination)
    if os.path.lexists(destination):
        raise RestoreError(
            "destination_exists", "refusing to overwrite an existing restored checkpoint"
        )
    archive_size = len(data) if isinstance(data, bytes) else Path(data).stat().st_size
    if archive_size > MAX_ARCHIVE_BYTES:
        raise RestoreError(
            "archive_size_limit",
            "checkpoint archive exceeds download bound",
            archive_bytes=archive_size,
            limit_bytes=MAX_ARCHIVE_BYTES,
        )
    source = io.BytesIO(data) if isinstance(data, bytes) else data
    temporary = None
    try:
        with zipfile.ZipFile(source) as archive:
            if set(archive.namelist()) != {"research.sqlite", "checkpoint.json"}:
                raise RestoreError(
                    "archive_contents",
                    "unexpected checkpoint contents; refusing arbitrary file extraction",
                )
            if len(archive.namelist()) != 2:
                raise RestoreError("duplicate_entries", "duplicate archive entries")
            for info in archive.infolist():
                if info.is_dir() or stat.S_IFMT(info.external_attr >> 16) not in (0, stat.S_IFREG):
                    raise RestoreError(
                        "archive_contents", "checkpoint entries must be regular files"
                    )
            size = archive.getinfo("research.sqlite").file_size
            if diagnostics is not None:
                diagnostics.update(archive_bytes=archive_size, database_bytes=size)
            if size > MAX_DATABASE_BYTES:
                raise RestoreError(
                    "database_size_limit",
                    "checkpoint database exceeds configured restore bound",
                    database_bytes=size,
                    limit_bytes=MAX_DATABASE_BYTES,
                )
            if archive.getinfo("checkpoint.json").file_size > 10000:
                raise RestoreError("manifest_size_limit", "oversized checkpoint manifest")
            metadata = json.loads(archive.read("checkpoint.json"))
            if (
                not isinstance(metadata, dict)
                or metadata.get("schema_version") != 1
                or metadata.get("campaign") != campaign
            ):
                raise RestoreError("campaign_mismatch", "checkpoint schema or campaign mismatch")
            if not isinstance(metadata.get("run_id"), str) or not re.fullmatch(
                r"[a-f0-9]{64}", metadata.get("sha256", "")
            ):
                raise RestoreError("invalid_manifest", "invalid checkpoint identity or digest")
            destination.parent.mkdir(parents=True, exist_ok=True)
            # The runner immediately backs up this restored database into its
            # new output directory, so reserve that second copy as well.
            require_space(destination.parent, 2 * size)
            digest, total = hashlib.sha256(), 0
            with tempfile.NamedTemporaryFile(
                prefix=".checkpoint-restore-",
                suffix=".sqlite",
                dir=destination.parent,
                delete=False,
            ) as handle:
                temporary = Path(handle.name)
                with archive.open("research.sqlite") as member:
                    while chunk := member.read(CHUNK_BYTES):
                        total += len(chunk)
                        if total > MAX_DATABASE_BYTES or total > size:
                            raise RestoreError(
                                "database_size_limit",
                                "checkpoint database exceeded declared restore bound",
                                database_bytes=total,
                                limit_bytes=min(size, MAX_DATABASE_BYTES),
                            )
                        require_space(destination.parent, size + len(chunk))
                        digest.update(chunk)
                        handle.write(chunk)
                handle.flush()
                os.fsync(handle.fileno())
            if total != size or digest.hexdigest() != metadata["sha256"]:
                raise RestoreError("checksum_mismatch", "checkpoint checksum mismatch")
        if diagnostics is not None:
            diagnostics["stage"] = "verify_database"
        with closing(
            sqlite3.connect(temporary.resolve().as_uri() + "?mode=ro", uri=True)
        ) as connection:
            connection.execute("PRAGMA query_only=ON")
            connection.execute("PRAGMA cache_size=-8192")
            connection.execute("PRAGMA mmap_size=0")
            connection.execute("PRAGMA temp_store=FILE")
            checked = connection.execute("PRAGMA integrity_check")
            if checked.fetchone() != ("ok",) or checked.fetchone() is not None:
                raise RestoreError("sqlite_integrity", "checkpoint SQLite integrity check failed")
            row = connection.execute(
                "SELECT length(value), substr(value,1,1024) FROM metadata WHERE key='campaign'"
            ).fetchone()
            if row is None or row[0] > 1024 or json.loads(row[1]) != campaign:
                raise RestoreError("ledger_campaign_mismatch", "ledger campaign mismatch")
            if published_history is not None:
                verify_published_history(connection, published_history)
        if diagnostics is not None:
            diagnostics["stage"] = "publish"
        os.link(temporary, destination)
        return metadata
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def restore(
    repository,
    branch,
    campaign,
    current_run,
    token,
    destination,
    fetch=None,
    *,
    download=None,
    diagnostics=None,
    published_history=None,
):
    streamed = fetch is None or download is not None
    fetch = get if fetch is None else fetch
    download = download_archive if download is None else download
    diagnostics = {} if diagnostics is None else diagnostics
    diagnostics["stage"] = "lookup"
    destination = Path(destination)
    if os.path.lexists(destination):
        raise RestoreError(
            "destination_exists", "refusing to overwrite an existing restored checkpoint"
        )
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
        raise ValueError("invalid repository")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", campaign):
        raise ValueError("invalid campaign")
    base = f"https://api.github.com/repos/{repository}"
    name = f"graceful-checkpoint-{campaign}"
    expired_match = False
    lineage_candidates = 0
    use_published_checkpoint = False
    for page in range(1, 11):
        query = urllib.parse.urlencode({"branch": branch, "per_page": 100, "page": page})
        runs = fetch(f"{base}/actions/workflows/graceful-research.yml/runs?{query}", token)[
            "workflow_runs"
        ]
        for run in runs:
            # Once a newer checkpoint diverges, recover the exact public anchor.
            # Do not waste bounded downloads on an arbitrary number of newer
            # checkpoints from that same abandoned branch of the ledger.
            if use_published_checkpoint and run["id"] != published_history["workflow_run"]:
                continue
            if (
                str(run["id"]) == str(current_run)
                or run["head_branch"] != branch
                or run["conclusion"] not in {"success", "cancelled", "failure", "timed_out"}
                or run["event"] not in {"schedule", "workflow_dispatch", "push"}
            ):
                continue
            if run["conclusion"] != "success" and not completed_checkpoint_steps(
                run, base, token, fetch
            ):
                continue
            artifacts = fetch(f"{base}/actions/runs/{run['id']}/artifacts?per_page=100", token)[
                "artifacts"
            ]
            for artifact in artifacts:
                if artifact["name"] == name and artifact["expired"]:
                    expired_match = True
                if artifact["name"] == name and not artifact["expired"]:
                    if published_history is not None:
                        lineage_candidates += 1
                        if lineage_candidates > MAX_LINEAGE_CANDIDATES:
                            raise RestoreError(
                                "lineage_lookup_limit",
                                "checkpoint lineage lookup exceeded bounded candidate count",
                            )
                    diagnostics.update(
                        workflow_run=int(run["id"]),
                        artifact_id=int(artifact["id"]),
                        stage="download",
                    )
                    url = f"{base}/actions/artifacts/{int(artifact['id'])}/zip"
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    with tempfile.TemporaryDirectory(
                        prefix=".checkpoint-download-", dir=destination.parent
                    ) as directory:
                        if streamed:
                            data = Path(directory) / "checkpoint.zip"
                            download(url, token, data)
                        else:
                            # Backward-compatible injected test/client fetch API.
                            data = fetch(url, token, binary=True)
                        diagnostics["stage"] = "unpack"
                        try:
                            metadata = unpack_checkpoint(
                                data,
                                destination,
                                campaign,
                                diagnostics=diagnostics,
                                published_history=published_history,
                            )
                        except RestoreError as exc:
                            if exc.code != "published_history_mismatch":
                                raise
                            diagnostics["rejected_lineages"] = (
                                diagnostics.get("rejected_lineages", 0) + 1
                            )
                            use_published_checkpoint = True
                            continue
                    return {
                        "restored": True,
                        "workflow_run": run["id"],
                        "artifact_id": artifact["id"],
                        "checkpoint_run": metadata["run_id"],
                        **(
                            {
                                "published_workflow_run": published_history["workflow_run"],
                                "published_feed_sha256": published_history.get("feed_sha256"),
                                "rejected_lineages": diagnostics.get("rejected_lineages", 0),
                            }
                            if published_history is not None
                            else {}
                        ),
                    }
        if len(runs) < 100:
            if published_history is not None:
                raise RestoreError(
                    "published_checkpoint_unavailable",
                    "no retained audited checkpoint preserves published history",
                )
            if expired_match:
                raise RuntimeError(
                    "campaign checkpoint expired; restore an archive instead of resetting progress"
                )
            return {
                "restored": False,
                "reason": "no retained successful checkpoint for this campaign",
            }
    raise RuntimeError(
        "checkpoint lookup exceeded 1000 runs; restore an archived checkpoint explicitly"
    )


def failure_status(exc, diagnostics):
    """Never serialize exception text, URLs, response bodies, or environment."""
    result = {
        "restored": False,
        "status": "failed",
        "error_type": type(exc).__name__,
        "limits": {
            "archive_bytes": MAX_ARCHIVE_BYTES,
            "database_bytes": MAX_DATABASE_BYTES,
            "disk_reserve_bytes": DISK_RESERVE_BYTES,
        },
        **diagnostics,
    }
    if isinstance(exc, RestoreError):
        result.update(error_code=exc.code, reason=str(exc), details=exc.details)
    else:
        result.update(
            error_code="restore_failed",
            reason="checkpoint restoration failed; prior progress was not reset",
        )
        if isinstance(exc, urllib.error.HTTPError):
            result["http_status"] = exc.code
        elif isinstance(exc, OSError) and isinstance(exc.errno, int):
            result["errno"] = exc.errno
    return result


def failure_annotation(status):
    """Expose bounded diagnostics in public Actions annotations, never raw errors.

    Use a separate allowlist even though failure_status is already sanitized:
    future diagnostic fields or exception messages must not become public here.
    """
    reasons = {
        "archive_contents": "unexpected checkpoint archive contents",
        "archive_size_limit": "checkpoint archive exceeds download bound",
        "campaign_mismatch": "checkpoint schema or campaign mismatch",
        "checksum_mismatch": "checkpoint checksum mismatch",
        "database_size_limit": "checkpoint database exceeds restore bound",
        "destination_exists": "refusing to overwrite an existing checkpoint",
        "download_time_limit": "checkpoint download timed out",
        "duplicate_entries": "duplicate checkpoint archive entries",
        "incomplete_download": "checkpoint download length mismatch",
        "insufficient_disk_space": "insufficient disk space for checkpoint and reserve",
        "invalid_manifest": "invalid checkpoint identity or digest",
        "ledger_campaign_mismatch": "ledger campaign mismatch",
        "manifest_size_limit": "oversized checkpoint manifest",
        "response_size_limit": "response exceeds bounded memory limit",
        "sqlite_integrity": "checkpoint SQLite integrity check failed",
        "restore_failed": "checkpoint restoration failed; prior progress was not reset",
        "published_history_mismatch": "checkpoint would abandon published history",
        "published_checkpoint_unavailable": "no retained checkpoint preserves published history",
        "published_feed_invalid": "published history anchor is invalid",
        "lineage_lookup_limit": "checkpoint lineage lookup exceeded bounded candidate count",
    }
    code = status.get("error_code")
    if code not in reasons:
        code = "restore_failed"
    public = {"error_code": code, "reason": reasons[code]}
    if status.get("stage") in {"lookup", "download", "unpack", "verify_database", "publish"}:
        public["stage"] = status["stage"]
    if status.get("error_type") in {
        "RestoreError",
        "HTTPError",
        "URLError",
        "TimeoutError",
        "OSError",
        "FileNotFoundError",
        "FileExistsError",
        "PermissionError",
        "RuntimeError",
        "ValueError",
        "KeyError",
        "JSONDecodeError",
        "BadZipFile",
        "DatabaseError",
        "OperationalError",
    }:
        public["error_type"] = status["error_type"]

    def numbers(source, keys):
        return {
            key: source[key]
            for key in keys
            if type(source.get(key)) is int and 0 <= source[key] < 2**63
        }

    public.update(
        numbers(
            status,
            (
                "workflow_run",
                "artifact_id",
                "archive_bytes",
                "database_bytes",
                "http_status",
                "errno",
            ),
        )
    )
    for group, keys in (
        ("limits", ("archive_bytes", "database_bytes", "disk_reserve_bytes")),
        (
            "details",
            (
                "archive_bytes",
                "database_bytes",
                "limit_bytes",
                "available_bytes",
                "needed_bytes",
                "reserve_bytes",
            ),
        ),
    ):
        source = status.get(group)
        if isinstance(source, dict):
            public[group] = numbers(source, keys)
    message = json.dumps(public, separators=(",", ":"), sort_keys=True)
    message = message.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    return "::error title=Checkpoint restoration failed::" + message


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--campaign", required=True)
    parser.add_argument("--destination", type=Path, required=True)
    args = parser.parse_args(argv)
    diagnostics = {}
    try:
        anchor = None
        if os.environ["GITHUB_REF_NAME"] == "master" and args.campaign == "nightly-v1":
            anchor = published_anchor(
                os.environ["GITHUB_REPOSITORY"], args.campaign, os.environ["GITHUB_TOKEN"]
            )
        result = restore(
            os.environ["GITHUB_REPOSITORY"],
            os.environ["GITHUB_REF_NAME"],
            args.campaign,
            os.environ["GITHUB_RUN_ID"],
            os.environ["GITHUB_TOKEN"],
            args.destination,
            diagnostics=diagnostics,
            published_history=anchor,
        )
        exit_code = 0
    except Exception as exc:
        result = failure_status(exc, diagnostics)
        exit_code = 1
    status = args.destination.parent / "restore-status.json"
    status.parent.mkdir(parents=True, exist_ok=True)
    status.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    if exit_code and os.environ.get("GITHUB_ACTIONS") == "true":
        print(failure_annotation(result))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
