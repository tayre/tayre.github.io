"""Public checkpoint diagnostics must be useful without exposing exception data."""

import importlib.util
import io
import json
import os
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location(
    "restore_annotations_script",
    Path(__file__).resolve().parents[1] / "scripts" / "restore_checkpoint.py",
)
restore = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(restore)
PREFIX = "::error title=Checkpoint restoration failed::"


class RestoreAnnotationTests(unittest.TestCase):
    def test_size_failure_includes_stage_measurements_and_unchanged_limits(self):
        status = restore.failure_status(
            restore.RestoreError(
                "database_size_limit",
                "ignored reason",
                database_bytes=9 * 1024**3,
                limit_bytes=8 * 1024**3,
            ),
            {"stage": "unpack", "artifact_id": 7, "workflow_run": 8},
        )
        annotation = restore.failure_annotation(status)
        public = json.loads(annotation.removeprefix(PREFIX))
        self.assertEqual(public["error_code"], "database_size_limit")
        self.assertEqual(public["stage"], "unpack")
        self.assertEqual(public["artifact_id"], 7)
        self.assertEqual(public["workflow_run"], 8)
        self.assertEqual(public["details"]["database_bytes"], 9 * 1024**3)
        self.assertEqual(public["limits"]["archive_bytes"], 1024**3)
        self.assertEqual(public["limits"]["database_bytes"], 8 * 1024**3)

    def test_http_error_only_exposes_numeric_status_not_url_or_message(self):
        error = urllib.error.HTTPError(
            "https://private.invalid?token=SECRET",
            401,
            "SECRET",
            {},
            None,
        )
        annotation = restore.failure_annotation(
            restore.failure_status(error, {"stage": "download"})
        )
        public = json.loads(annotation.removeprefix(PREFIX))
        self.assertEqual(public["http_status"], 401)
        self.assertEqual(public["error_type"], "HTTPError")
        self.assertNotIn("SECRET", annotation)
        self.assertNotIn("private.invalid", annotation)

    def test_untrusted_fields_and_workflow_commands_are_excluded(self):
        secret = "SECRET%0A\r\n::error::injected"
        status = {
            "error_code": secret,
            "reason": secret,
            "stage": secret,
            "error_type": secret,
            "url": secret,
            "traceback": secret,
            "artifact_id": secret,
            "workflow_run": True,
            "archive_bytes": -1,
            "database_bytes": 2**100,
            "limits": {"archive_bytes": 1024, "database_bytes": secret, "secret": secret},
            "details": {"available_bytes": 99, "limit_bytes": secret, "url": secret},
        }
        annotation = restore.failure_annotation(status)
        public = json.loads(annotation.removeprefix(PREFIX))
        self.assertEqual(public["error_code"], "restore_failed")
        self.assertEqual(public["limits"], {"archive_bytes": 1024})
        self.assertEqual(public["details"], {"available_bytes": 99})
        self.assertNotIn("SECRET", annotation)
        self.assertEqual(annotation.count("::error"), 1)
        self.assertNotIn("\n", annotation)
        for key in ("stage", "error_type", "artifact_id", "workflow_run", "database_bytes"):
            self.assertNotIn(key, public)

    def test_cli_failure_keeps_json_and_nonzero_exit_and_emits_once_in_actions(self):
        for actions in ("true", "false"):
            with self.subTest(actions=actions), tempfile.TemporaryDirectory() as directory:
                destination = Path(directory) / "previous.sqlite"
                env = dict.fromkeys(
                    ("GITHUB_REPOSITORY", "GITHUB_REF_NAME", "GITHUB_RUN_ID", "GITHUB_TOKEN"),
                    "SECRET",
                )
                env["GITHUB_ACTIONS"] = actions
                output = io.StringIO()
                with (
                    patch.dict(os.environ, env),
                    patch.object(
                        restore,
                        "restore",
                        side_effect=RuntimeError("SECRET"),
                    ),
                    redirect_stdout(output),
                ):
                    result = restore.main(["--campaign", "test", "--destination", str(destination)])
                self.assertEqual(result, 1)
                self.assertFalse(destination.exists())
                status = json.loads((destination.parent / "restore-status.json").read_text())
                self.assertEqual(status["status"], "failed")
                self.assertEqual(status["error_code"], "restore_failed")
                self.assertEqual(output.getvalue().count(PREFIX), int(actions == "true"))
                self.assertNotIn("SECRET", output.getvalue())

    def test_cli_success_does_not_emit_error_annotation(self):
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "previous.sqlite"
            env = dict.fromkeys(
                ("GITHUB_REPOSITORY", "GITHUB_REF_NAME", "GITHUB_RUN_ID", "GITHUB_TOKEN"),
                "test",
            )
            env["GITHUB_ACTIONS"] = "true"
            output = io.StringIO()
            with (
                patch.dict(os.environ, env),
                patch.object(
                    restore,
                    "restore",
                    return_value={"restored": True},
                ),
                redirect_stdout(output),
            ):
                result = restore.main(["--campaign", "test", "--destination", str(destination)])
            self.assertEqual(result, 0)
            self.assertNotIn(PREFIX, output.getvalue())


if __name__ == "__main__":
    unittest.main()
