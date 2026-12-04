import csv
import io
import json
from pathlib import Path
import tempfile
import unittest

from pqc_org_triage.reports import print_summary, sort_results, write_reports
from pqc_org_triage.rules import (
    PRIORITY_ERROR,
    PRIORITY_HIGH,
    PRIORITY_LOW,
    PRIORITY_MEDIUM,
)


class TestReports(unittest.TestCase):
    def setUp(self) -> None:
        self.sample_results = [
            {
                "priority": PRIORITY_LOW,
                "owner": "org",
                "repo": "org/docs",
                "language": "Markdown",
                "crypto_hits": "None",
                "ci_runtimes": "None",
                "pushed_at": "2026-11-01T00:00:00Z",
                "url": "https://github.com",
                "status": "OK",
            },
            {
                "priority": PRIORITY_HIGH,
                "owner": "org",
                "repo": "org/vpn-gateway",
                "language": "Rust",
                "crypto_hits": "Ed25519, X25519",
                "ci_runtimes": "rust:1.85.0",
                "pushed_at": "2026-12-01T00:00:00Z",
                "url": "https://github.com",
                "status": "OK",
            },
            {
                "priority": PRIORITY_MEDIUM,
                "owner": "org",
                "repo": "org/web-api",
                "language": "Python",
                "crypto_hits": "None",
                "ci_runtimes": "python:3.11",
                "pushed_at": "2026-10-15T00:00:00Z",
                "url": "https://github.com",
                "status": "OK",
            },
            {
                "priority": PRIORITY_ERROR,
                "owner": "org",
                "repo": "org/broken",
                "language": "Java",
                "crypto_hits": "None",
                "ci_runtimes": "None",
                "pushed_at": "2026-09-01T00:00:00Z",
                "url": "https://github.com",
                "status": "CLONE_ERROR (128)",
            },
        ]

    def test_sort_results_orders_by_priority_then_repo(self) -> None:
        ordered = sort_results(self.sample_results)
        self.assertEqual(
            [r["priority"] for r in ordered],
            [PRIORITY_HIGH, PRIORITY_MEDIUM, PRIORITY_LOW, PRIORITY_ERROR],
        )

    def test_write_reports_creates_valid_csv_and_json(self) -> None:
        ordered = sort_results(self.sample_results)
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "out.csv"
            json_path = Path(tmp) / "out.json"
            write_reports(ordered, csv_path, json_path)

            loaded_json = json.loads(json_path.read_text(encoding="utf-8"))
            self.assertEqual(len(loaded_json), 4)
            self.assertEqual(loaded_json[0]["repo"], "org/vpn-gateway")

            with csv_path.open("r", encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 4)
            self.assertEqual(rows[0]["crypto_hits"], "Ed25519, X25519")

    def test_print_summary_dry_run_notice(self) -> None:
        buf = io.StringIO()
        print_summary(
            self.sample_results,
            write_enabled=False,
            csv_path=Path("out.csv"),
            json_path=Path("out.json"),
            stream=buf,
        )
        output = buf.getvalue()
        self.assertIn("[Dry Run] No files were written to disk.", output)
        self.assertIn("org/vpn-gateway (Rust): Ed25519, X25519", output)


if __name__ == "__main__":
    unittest.main()
