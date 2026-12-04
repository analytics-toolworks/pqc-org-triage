import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from pqc_org_triage import cli, scanner
from pqc_org_triage.rules import evidence_category


class ObservedFailures(unittest.TestCase):
    def test_binary_and_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "image.png").write_bytes(b"RSA")
            (p / "unknown").write_bytes(b"\x00RSA")
            (p / "invalid").write_bytes(b"\xffRSA")
            (p / "source.py").write_text("RSA", encoding="utf-8")
            locations = []
            self.assertEqual(scanner._inspect_source_files(p, locations), {"RSA"})
            self.assertEqual(locations, ["source.py:1: RSA"])

    def test_evidence(self):
        self.assertEqual(evidence_category("vendor/x.go"), "vendored")
        self.assertEqual(evidence_category("package-lock.json"), "dependency_metadata")
        self.assertEqual(evidence_category("docs/guide.md"), "documentation")

    def test_transient_retry(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(
                scanner,
                "run_cmd",
                side_effect=[
                    subprocess.CalledProcessError(1, "gh", stderr="connection reset"),
                    "",
                ],
            ),
            patch.object(scanner.time, "sleep") as sleep,
        ):
            result = scanner.scan_single_repo({"repo": "org/repo"}, Path(tmp))
            self.assertEqual(result["status"], "OK")
            self.assertEqual(result["clone_attempts"], 2)
            sleep.assert_called_once_with(2)

    def test_rate_limit(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(
                scanner,
                "run_cmd",
                side_effect=subprocess.CalledProcessError(
                    1, "gh", stderr="rate limit token=secret"
                ),
            ) as run,
        ):
            result = scanner.scan_single_repo({"repo": "org/repo"}, Path(tmp))
            self.assertEqual(result["error_category"], "rate_limit")
            self.assertEqual(result["priority"], "ERROR")
            self.assertNotIn("secret", str(result))
            self.assertEqual(run.call_count, 1)

    def test_checkout_incompatible_path(self) -> None:
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(
                scanner,
                "run_cmd",
                side_effect=subprocess.CalledProcessError(
                    1,
                    "gh",
                    stderr=(
                        "error: invalid path 'docs/init(resource:).json'\n"
                        "fatal: unable to checkout working tree\n"
                        "warning: Clone succeeded, but checkout failed.\n"
                    ),
                ),
            ) as run,
        ):
            result = scanner.scan_single_repo({"repo": "org/repo"}, Path(tmp))
            self.assertEqual(result["error_category"], "checkout_incompatible_path")
            self.assertEqual(result["priority"], "ERROR")
            self.assertEqual(result["clone_attempts"], 1)
            self.assertEqual(run.call_count, 1)

    def test_retry_excludes_repository_by_name_or_slug(self):
        for excluded in ("skip", "org/skip", "SKIP", "ORG/SKIP"):
            with (
                self.subTest(excluded=excluded),
                tempfile.TemporaryDirectory() as tmp,
            ):
                report_path = Path(tmp) / "previous.json"
                base = {
                    "owner": "org",
                    "language": "Python",
                    "pushed_at": "",
                    "url": "",
                }
                report_path.write_text(
                    json.dumps(
                        [
                            {
                                **base,
                                "repo": "org/skip",
                                "priority": "ERROR",
                            },
                            {
                                **base,
                                "repo": "org/keep",
                                "priority": "ERROR",
                            },
                            {
                                **base,
                                "repo": "org/success",
                                "priority": "LOW (No Patterns Matched)",
                            },
                        ]
                    ),
                    encoding="utf-8",
                )

                with (
                    patch(
                        "sys.argv",
                        [
                            "pqc-org-triage",
                            "--retry-errors",
                            str(report_path),
                            "--exclude",
                            excluded,
                        ],
                    ),
                    patch.object(cli, "scan_repositories", return_value=[]) as scan,
                    patch.object(cli, "list_repos") as discover,
                    patch("builtins.print"),
                ):
                    cli.main()

                discover.assert_not_called()
                scan.assert_called_once()
                self.assertEqual(
                    scan.call_args.args[0],
                    [{**base, "repo": "org/keep"}],
                )

    def test_retry_excluding_all_repositories_skips_scan(self):
        with tempfile.TemporaryDirectory() as tmp:
            report_path = Path(tmp) / "previous.json"
            report_path.write_text(
                json.dumps(
                    [
                        {
                            "owner": "org",
                            "repo": "org/skip",
                            "language": "Python",
                            "pushed_at": "",
                            "url": "",
                            "priority": "ERROR",
                        }
                    ]
                ),
                encoding="utf-8",
            )

            with (
                patch(
                    "sys.argv",
                    [
                        "pqc-org-triage",
                        "--retry-errors",
                        str(report_path),
                        "--exclude",
                        "org/skip",
                    ],
                ),
                patch.object(cli, "scan_repositories") as scan,
                patch.object(cli, "write_reports") as write,
                patch("builtins.print"),
            ):
                cli.main()

            scan.assert_not_called()
            write.assert_not_called()

    def test_normal_scan_still_applies_exclusions(self):
        repos = [
            {
                "owner": "org",
                "repo": f"org/{name}",
                "language": "Python",
                "pushed_at": "",
                "url": "",
            }
            for name in ("skip", "keep")
        ]

        with (
            patch(
                "sys.argv",
                ["pqc-org-triage", "org", "--exclude", "ORG/SKIP"],
            ),
            patch.object(cli, "list_repos", return_value=repos),
            patch.object(cli, "scan_repositories", return_value=[]) as scan,
            patch("builtins.print"),
        ):
            cli.main()

        scan.assert_called_once()
        self.assertEqual(scan.call_args.args[0], [repos[1]])

    def test_retry_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "previous.json"
            row = {
                "owner": "org",
                "repo": "org/failed",
                "language": "Python",
                "pushed_at": "",
                "url": "",
            }
            p.write_text(
                json.dumps(
                    [
                        {**row, "priority": "ERROR"},
                        {**row, "repo": "org/success", "priority": "LOW"},
                    ]
                )
            )
            with (
                patch("sys.argv", ["pqc-org-triage", "--retry-errors", str(p)]),
                patch.object(cli, "scan_repositories", return_value=[]) as scan,
            ):
                cli.main()
                self.assertEqual(scan.call_args.args[0], [row])
