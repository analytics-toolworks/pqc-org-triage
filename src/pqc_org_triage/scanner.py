"""GitHub repository discovery, ephemeral shallow cloning, and parallel scanning."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from .rules import (
    CI_VERSION_PATTERNS,
    CRYPTO_PATTERN,
    MAX_FILE_BYTES,
    SKIP_DIRS,
    classify_repo,
)


def run_cmd(args: list[str], cwd: Path | None = None) -> str:
    """Execute a subprocess command and return stdout."""
    result = subprocess.run(
        args,
        cwd=cwd,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout


def list_repos(
    owner: str,
    include_forks: bool,
    include_archived: bool,
    limit: int,
) -> list[dict]:
    """Fetch and filter repositories for a GitHub user or organization via `gh`."""
    fields = "name,nameWithOwner,isArchived,isFork,primaryLanguage,pushedAt,url"
    raw = run_cmd(
        ["gh", "repo", "list", owner, "--limit", str(limit), "--json", fields]
    )
    repos = json.loads(raw)

    filtered = []
    for r in repos:
        if not include_archived and r.get("isArchived"):
            continue
        if not include_forks and r.get("isFork"):
            continue
        lang = (r.get("primaryLanguage") or {}).get("name") or "Unknown"
        filtered.append(
            {
                "owner": owner,
                "repo": r["nameWithOwner"],
                "language": lang,
                "pushed_at": r["pushedAt"],
                "url": r["url"],
            }
        )
    return filtered


def _inspect_workflows(repo_dir: Path) -> set[str]:
    """Extract pinned CI runtime versions from GitHub Actions workflow files."""
    ci_runtimes: set[str] = set()
    workflows_dir = repo_dir / ".github" / "workflows"
    if not workflows_dir.is_dir():
        return ci_runtimes

    # prevent one unreadable workflow from aborting the scan
    for wf in workflows_dir.glob("*.y*ml"):
        if wf.is_dir():
            continue
        content = wf.read_text(encoding="utf-8", errors="ignore")
        for runtime, pattern in CI_VERSION_PATTERNS.items():
            for match in pattern.findall(content):
                ci_runtimes.add(f"{runtime}:{match}")
    return ci_runtimes


def _inspect_source_files(
    repo_dir: Path,
    locations: list[str] | None = None,
) -> set[str]:
    """Find crypto text and optionally collect relative paths and line numbers."""
    crypto_hits: set[str] = set()
    for path in repo_dir.rglob("*"):
        if any(part in SKIP_DIRS for part in path.relative_to(repo_dir).parts):
            continue
        if not path.is_file():
            continue
        try:
            if path.stat().st_size > MAX_FILE_BYTES:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            relative_path = path.relative_to(repo_dir).as_posix()
            for line_number, line in enumerate(text.splitlines(), start=1):
                for match in CRYPTO_PATTERN.finditer(line):
                    hit = match.group(0)
                    crypto_hits.add(hit)
                    if locations is not None:
                        locations.append(f"{relative_path}:{line_number}: {hit}")
        except OSError:
            continue
    return crypto_hits


def scan_single_repo(repo: dict, base_tmp: Path) -> dict:
    """Shallow-clone one repository into `base_tmp`, scan it, and remove the clone."""
    repo_slug = repo["repo"]
    safe_dir = base_tmp / repo_slug.replace("/", "__")
    crypto_hits: set[str] = set()
    crypto_locations: list[str] = []
    ci_runtimes: set[str] = set()
    scan_status = "OK"

    try:
        run_cmd(
            [
                "gh",
                "repo",
                "clone",
                repo_slug,
                str(safe_dir),
                "--",
                "--depth=1",
                "--quiet",
            ]
        )
        ci_runtimes = _inspect_workflows(safe_dir)
        crypto_hits = _inspect_source_files(safe_dir, crypto_locations)
    except subprocess.CalledProcessError as e:
        scan_status = f"CLONE_ERROR ({e.returncode})"
    except OSError as e:
        scan_status = f"SCAN_ERROR ({type(e).__name__})"
    finally:
        shutil.rmtree(safe_dir, ignore_errors=True)

    priority = classify_repo(scan_status, crypto_hits, ci_runtimes)

    return {
        **repo,
        "priority": priority,
        "crypto_hits": ", ".join(sorted(crypto_hits)) if crypto_hits else "None",
        "crypto_locations": "\n".join(sorted(set(crypto_locations)))
        if crypto_locations
        else "None",
        "ci_runtimes": ", ".join(sorted(ci_runtimes)) if ci_runtimes else "None",
        "status": scan_status,
    }


def scan_repositories(
    repos: list[dict],
    workers: int,
    on_progress: Callable[[int, int, dict], None] | None = None,
) -> list[dict]:
    """Scan a list of repositories concurrently inside a self-cleaning temp directory."""
    total = len(repos)
    results: list[dict] = []

    with tempfile.TemporaryDirectory(prefix="pqc_scan_") as tmp_dir:
        tmp_path = Path(tmp_dir)
        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures = {
                executor.submit(scan_single_repo, repo, tmp_path): repo
                for repo in repos
            }
            for idx, future in enumerate(as_completed(futures), start=1):
                res = future.result()
                results.append(res)
                if on_progress:
                    on_progress(idx, total, res)

    return results
