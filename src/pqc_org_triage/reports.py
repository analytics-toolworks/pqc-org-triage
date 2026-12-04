"""Report sorting, CSV/JSON serialization, and terminal summary formatting."""

from collections import Counter
import csv
import json
from pathlib import Path
import sys
from typing import TextIO

from .rules import (
    PRIORITY_ERROR,
    PRIORITY_HIGH,
    PRIORITY_LOW,
    PRIORITY_MEDIUM,
    PRIORITY_ORDER,
)

CSV_FIELDNAMES: list[str] = [
    "priority",
    "owner",
    "repo",
    "language",
    "crypto_hits",
    "crypto_locations",
    "ci_runtimes",
    "pushed_at",
    "url",
    "status",
    "error_category",
    "clone_attempts",
    "evidence_categories",
]


def sort_results(results: list[dict]) -> list[dict]:
    """Return results sorted by triage priority tier, then repository slug."""
    return sorted(
        results,
        key=lambda r: (PRIORITY_ORDER.get(r["priority"], 9), r["repo"]),
    )


def write_reports(results: list[dict], csv_path: Path, json_path: Path) -> None:
    """Serialize sorted triage results to JSON and CSV files."""
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.parent.mkdir(parents=True, exist_ok=True)

    json_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDNAMES)
        writer.writeheader()
        writer.writerows(results)


def print_summary(
    results: list[dict],
    write_enabled: bool,
    csv_path: Path,
    json_path: Path,
    stream: TextIO = sys.stdout,
) -> None:
    """Print human-readable category counts and high-priority targets."""
    counts = Counter(r["priority"] for r in results)
    print("\n=== Triage Summary ===", file=stream)
    for label in [PRIORITY_HIGH, PRIORITY_MEDIUM, PRIORITY_LOW, PRIORITY_ERROR]:
        if counts[label]:
            print(f"  {label:<28} {counts[label]}", file=stream)

    error_repos = [r for r in results if r["priority"] == PRIORITY_ERROR]
    if error_repos:
        print("\n=== Repositories Requiring Scan Recovery ===", file=stream)
        for r in error_repos:
            category = r.get("error_category", "unknown")
            print(f"  - {r['repo']}: {category}", file=stream)

        if any(
            r.get("error_category") == "checkout_incompatible_path" for r in error_repos
        ):
            print(
                "\nSome repository paths are incompatible with the local filesystem.\n"
                "On Windows, retry using Linux or Windows Subsystem for Linux (WSL).\n"
                "Use the WSL Linux filesystem, not a mounted Windows drive.\n"
                "Repeating the scan on the same filesystem may not resolve the error.",
                file=stream,
            )

    high_repos = [r for r in results if r["priority"] == PRIORITY_HIGH]
    if high_repos:
        print("\n=== High-Priority Repositories ===", file=stream)
        for r in high_repos:
            print(f"  - {r['repo']} ({r['language']}): {r['crypto_hits']}", file=stream)
            locations = r.get("crypto_locations", "None")
            if locations != "None":
                for location in locations.splitlines():
                    print(f"      {location}", file=stream)

    if write_enabled:
        print(
            f"\nReports written to:\n  CSV:  {csv_path.resolve()}\n  JSON: {json_path.resolve()}",
            file=stream,
        )
    else:
        print(
            "\n[Dry Run] No files were written to disk. "
            "Re-run with `--write` to save CSV and JSON reports.",
            file=stream,
        )
