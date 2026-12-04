"""cli.py - command line interface.

pqc-org-triage [owners ...] [options]

Positional Arguments:
  owners                One or more GitHub usernames or organization slugs to scan

Options:
  -c, --config PATH     Optional TOML configuration file (auto-detected if ./targets.toml exists)
  --dry-run             Run without writing files to disk (default behavior)
  --write               Write CSV and JSON report files to the output directory
  --stdout-json         Print full JSON output to stdout (progress logs route to stderr)
  --include-forks       Include forked repositories (excluded by default)
  --include-archived    Include archived repositories (excluded by default)
  --exclude [REPOS ...] Skip specific repositories by name or 'owner/repo' slug
  --limit N             Maximum repositories to fetch per owner (default: 1000)
  -w, --workers N       Concurrent shallow-clone workers (default: 8)
  -o, --out-dir PATH    Target directory when --write is used (default: current directory)
  --csv PATH            Custom output CSV path (implies --write unless --dry-run is set)
  --json PATH           Custom output JSON path (implies --write unless --dry-run is set)

"""

import argparse
import json
from pathlib import Path
import sys
import tomllib

from .reports import print_summary, sort_results, write_reports
from .scanner import list_repos, scan_repositories


def build_parser() -> argparse.ArgumentParser:
    """Build and return the argument parser for the CLI."""
    parser = argparse.ArgumentParser(
        description=(
            "Find crypto and CI runtime text patterns in GitHub repositories "
            "to support PQC migration review. No matches does not establish "
            "PQC readiness."
        )
    )
    parser.add_argument(
        "owners",
        nargs="*",
        help="One or more GitHub usernames or organization names to scan",
    )
    parser.add_argument(
        "-c",
        "--config",
        type=Path,
        default=None,
        help="Optional path to a TOML configuration file (auto-detected if ./targets.toml exists and no owners given)",
    )

    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--dry-run",
        action="store_true",
        help="Run without writing files to disk (default behavior)",
    )
    mode_group.add_argument(
        "--write",
        action="store_true",
        help="Write CSV and JSON report files to disk",
    )

    parser.add_argument(
        "--stdout-json",
        action="store_true",
        help="Print full JSON report to stdout (sends progress logs to stderr for clean piping to jq)",
    )
    parser.add_argument(
        "--include-forks",
        action="store_true",
        help="Include forked repositories in the scan (default: false)",
    )
    parser.add_argument(
        "--include-archived",
        action="store_true",
        help="Include archived repositories in the scan (default: false)",
    )
    parser.add_argument(
        "--exclude",
        nargs="*",
        default=[],
        help="Repository names or 'owner/repo' slugs to skip",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Maximum repositories to fetch per owner (default: 1000)",
    )
    parser.add_argument(
        "-w",
        "--workers",
        type=int,
        default=None,
        help="Number of concurrent clone workers (default: 8)",
    )
    parser.add_argument(
        "-o",
        "--out-dir",
        type=Path,
        default=Path.cwd(),
        help="Directory to write reports into when --write is set (default: current working directory)",
    )
    parser.add_argument(
        "--csv",
        type=Path,
        default=None,
        help="Explicit output CSV path (implies --write unless --dry-run is set)",
    )
    parser.add_argument(
        "--json",
        type=Path,
        default=None,
        help="Explicit output JSON path (implies --write unless --dry-run is set)",
    )
    return parser


def load_config(config_arg: Path | None, has_cli_owners: bool) -> dict:
    """Load the configuration from a TOML file, if available."""
    default_toml = Path.cwd() / "targets.toml"
    config_path = config_arg or (
        default_toml if not has_cli_owners and default_toml.exists() else None
    )

    if not config_path:
        return {}
    if not config_path.exists():
        sys.exit(f"Config file not found: {config_path}")

    with config_path.open("rb") as f:
        return tomllib.load(f)


def main() -> None:
    """Entry point for the CLI."""
    parser = build_parser()
    args = parser.parse_args()
    log_stream = sys.stderr if args.stdout_json else sys.stdout

    config = load_config(args.config, bool(args.owners))

    raw_owners: list[str] = list(args.owners)
    if personal := config.get("personal_account"):
        raw_owners.append(personal)
    raw_owners.extend(config.get("organizations", []))
    owners = list(dict.fromkeys(raw_owners))

    if not owners:
        parser.error(
            "Provide at least one GitHub username/organization on the command line "
            "(e.g., `pqc-org-triage my-org`) or pass `-c targets.toml`."
        )

    include_forks = args.include_forks or config.get("include_forks", False)
    include_archived = args.include_archived or config.get("include_archived", False)
    limit = (
        args.limit
        if args.limit is not None
        else config.get("max_repos_per_owner", 1000)
    )
    workers = args.workers if args.workers is not None else config.get("workers", 8)
    excluded = set(args.exclude) | set(config.get("exclude_repos", []))

    write_enabled = not args.dry_run and (
        args.write or (args.csv is not None) or (args.json is not None)
    )

    prefix = f"{owners[0]}_" if len(owners) == 1 else ""
    csv_path = args.csv or (args.out_dir / f"{prefix}pqc_triage_report.csv")
    json_path = args.json or (args.out_dir / f"{prefix}pqc_triage_report.json")

    all_repos: list[dict] = []
    for owner in owners:
        print(f"Fetching repositories for: {owner}...", file=log_stream)
        repos = list_repos(owner, include_forks, include_archived, limit)
        if excluded:
            repos = [
                r
                for r in repos
                if r["repo"] not in excluded
                and r["repo"].split("/")[-1] not in excluded
            ]
        print(f"  -> Found {len(repos)} matching repositories.", file=log_stream)
        all_repos.extend(repos)

    total = len(all_repos)
    if total == 0:
        print("No matching repositories found.", file=log_stream)
        if args.stdout_json:
            print("[]")
        return

    mode_label = "WRITE MODE" if write_enabled else "DRY RUN (no files written)"
    print(
        f"\n[{mode_label}] Scanning {total} repositories with {workers} workers...\n",
        file=log_stream,
    )

    def on_progress(idx: int, count: int, res: dict) -> None:
        print(
            f"[{idx}/{count}] {res['repo']} ({res['language']}) -> {res['priority']}",
            file=log_stream,
        )

    raw_results = scan_repositories(all_repos, workers=workers, on_progress=on_progress)
    results = sort_results(raw_results)

    if write_enabled:
        write_reports(results, csv_path, json_path)

    if args.stdout_json:
        print(json.dumps(results, indent=2))
    else:
        print_summary(results, write_enabled, csv_path, json_path, stream=log_stream)


if __name__ == "__main__":
    main()
