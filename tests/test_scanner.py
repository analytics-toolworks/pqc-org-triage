from pathlib import Path
import tempfile
import unittest

from pqc_org_triage.scanner import _inspect_source_files, _inspect_workflows


class TestScanner(unittest.TestCase):
    def test_inspect_workflows_extracts_versions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_dir = Path(tmp)
            wf_dir = repo_dir / ".github" / "workflows"
            wf_dir.mkdir(parents=True)
            (wf_dir / "test.yml").write_text(
                "jobs:\n  build:\n    steps:\n      - with:\n          python-version: '3.12'\n",
                encoding="utf-8",
            )

            hits = _inspect_workflows(repo_dir)
            self.assertEqual(hits, {"python:3.12"})

    def test_inspect_source_files_skips_ignored_directories(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_dir = Path(tmp)

            # Ignored directory containing RSA reference should not be flagged
            ignored = repo_dir / "node_modules" / "some-pkg"
            ignored.mkdir(parents=True)
            (ignored / "index.js").write_text("const algo = 'RSA';", encoding="utf-8")

            # Active source file containing ECDSA should be flagged
            src = repo_dir / "src"
            src.mkdir()
            (src / "auth.py").write_text("SIGNING_ALG = 'ECDSA'", encoding="utf-8")

            hits = _inspect_source_files(repo_dir)
            self.assertEqual(hits, {"ECDSA"})


if __name__ == "__main__":
    unittest.main()
