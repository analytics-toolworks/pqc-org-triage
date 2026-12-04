from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from pqc_org_triage.cli import build_parser, load_config, main
from pqc_org_triage.rules import PRIORITY_HIGH, PRIORITY_LOW


class TestCLI(unittest.TestCase):
    def test_mutually_exclusive_dry_run_and_write(self) -> None:
        parser = build_parser()
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            parser.parse_args(["my-org", "--dry-run", "--write"])

    def test_load_config_auto_detects_targets_toml_when_no_owners_given(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            toml_file = tmp_path / "targets.toml"
            toml_file.write_text(
                'personal_account = "alice"\norganizations = ["cyber-lab"]\nworkers = 4\n',
                encoding="utf-8",
            )

            prev_cwd = Path.cwd()
            try:
                os.chdir(tmp_path)
                cfg = load_config(config_arg=None, has_cli_owners=False)
                self.assertEqual(cfg["personal_account"], "alice")
                self.assertEqual(cfg["organizations"], ["cyber-lab"])
                self.assertEqual(cfg["workers"], 4)

                # Should not auto-load targets.toml when CLI owners are explicitly provided
                cfg_skipped = load_config(config_arg=None, has_cli_owners=True)
                self.assertEqual(cfg_skipped, {})
            finally:
                os.chdir(prev_cwd)

    @patch("pqc_org_triage.cli.scan_repositories")
    @patch("pqc_org_triage.cli.list_repos")
    def test_main_dry_run_default_writes_no_files(
        self,
        mock_list_repos,
        mock_scan_repos,
    ) -> None:
        mock_list_repos.return_value = [
            {
                "owner": "cyber-org",
                "repo": "cyber-org/app",
                "language": "Python",
                "pushed_at": "2026-12-01T00:00:00Z",
                "url": "https://github.com",
            }
        ]
        mock_scan_repos.return_value = [
            {
                **mock_list_repos.return_value[0],
                "priority": PRIORITY_HIGH,
                "crypto_hits": "RSA",
                "ci_runtimes": "None",
                "status": "OK",
            }
        ]

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            stdout_buf = io.StringIO()
            with (
                patch.object(
                    sys, "argv", ["pqc-org-triage", "cyber-org", "-o", str(tmp_path)]
                ),
                redirect_stdout(stdout_buf),
            ):
                main()

            self.assertEqual(list(tmp_path.iterdir()), [])
            self.assertIn(
                "[Dry Run] No files were written to disk.", stdout_buf.getvalue()
            )

    @patch("pqc_org_triage.cli.scan_repositories")
    @patch("pqc_org_triage.cli.list_repos")
    def test_main_write_creates_prefixed_reports_for_single_owner(
        self,
        mock_list_repos,
        mock_scan_repos,
    ) -> None:
        mock_list_repos.return_value = [
            {
                "owner": "cyber-org",
                "repo": "cyber-org/docs",
                "language": "Markdown",
                "pushed_at": "2026-12-01T00:00:00Z",
                "url": "https://github.com",
            }
        ]
        mock_scan_repos.return_value = [
            {
                **mock_list_repos.return_value[0],
                "priority": PRIORITY_LOW,
                "crypto_hits": "None",
                "ci_runtimes": "None",
                "status": "OK",
            }
        ]

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            with (
                patch.object(
                    sys,
                    "argv",
                    ["pqc-org-triage", "cyber-org", "--write", "-o", str(tmp_path)],
                ),
                redirect_stdout(io.StringIO()),
            ):
                main()

            expected_csv = tmp_path / "cyber-org_pqc_triage_report.csv"
            expected_json = tmp_path / "cyber-org_pqc_triage_report.json"
            self.assertTrue(expected_csv.exists())
            self.assertTrue(expected_json.exists())

    @patch("pqc_org_triage.cli.scan_repositories")
    @patch("pqc_org_triage.cli.list_repos")
    def test_main_stdout_json_emits_pure_json_to_stdout(
        self,
        mock_list_repos,
        mock_scan_repos,
    ) -> None:
        mock_list_repos.return_value = [
            {
                "owner": "cyber-org",
                "repo": "cyber-org/api",
                "language": "Rust",
                "pushed_at": "2026-12-01T00:00:00Z",
                "url": "https://github.com",
            }
        ]
        mock_scan_repos.return_value = [
            {
                **mock_list_repos.return_value[0],
                "priority": PRIORITY_HIGH,
                "crypto_hits": "X25519",
                "ci_runtimes": "None",
                "status": "OK",
            }
        ]

        stdout_buf = io.StringIO()
        stderr_buf = io.StringIO()
        with (
            patch.object(sys, "argv", ["pqc-org-triage", "cyber-org", "--stdout-json"]),
            redirect_stdout(stdout_buf),
            redirect_stderr(stderr_buf),
        ):
            main()

        parsed = json.loads(stdout_buf.getvalue())
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["repo"], "cyber-org/api")
        self.assertIn("Fetching repositories for: cyber-org...", stderr_buf.getvalue())


if __name__ == "__main__":
    unittest.main()
