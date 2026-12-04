# Changelog

<!-- markdownlint-disable MD024 -->

All notable changes to this project will be documented in this file.

The format is based on **[Keep a Changelog](https://keepachangelog.com/en/1.1.0/)**
and this project adheres to **[Semantic Versioning](https://semver.org/spec/v2.0.0.html)**.

---

## [Unreleased]

---

## [0.3.0] - 2026-12-04

### Added

- Evidence categories to distinguish vendored code, dependency metadata,
  documentation, tests, fixtures, project configuration, and other files.
- Clone error classification and attempt counts in CSV and JSON reports.
- Bounded retries with exponential backoff for transient network failures.
- `--retry-errors` option to rescan failed repositories from a previous JSON
  report without repeating successful scans.
- Separate output filenames for retry reports to preserve original results.
- Regression tests based on observations from a 405-repository assessment.
- Classification of incompatible checkout paths, including filenames
  that cannot be checked out on Windows filesystems.
- Actionable terminal recovery guidance for failed repository scans.

### Changed

- Improved text file filtering to exclude known binary formats,
  invalid UTF-8 content, and unexpected control characters.
- Improved clone failure handling without exposing potentially sensitive
  subprocess error messages.

### Fixed

- Prevented raw-text crypto matching in recognized binary formats
  and content rejected by the text filters, reducing irrelevant
  matches from images, documents, databases, and compiled artifacts.
- Applied repository exclusions when retrying failed repositories.

### Security

- Classify clone failures without exposing raw subprocess diagnostics.

### Compatibility

- CSV and JSON reports now include `evidence_categories`,
  `error_category`, and `clone_attempts`.
- CSV consumers should read columns by header name.
- Binary and text-encoding filters can reduce matches compared
  with earlier releases. Fewer matches do not establish improved
  PQC readiness.
- Retry reports contain only retried repositories; they do not
  merge with the original report.

### Notes

- Evidence categories are heuristic and do not establish actual cryptographic use.
- Existing triage priority classifications remain unchanged.
- Rate-limit detection is heuristic.
- The scanner remains dependency-free and dry-run by default.
- Repositories containing Windows-incompatible filenames (e.g. containing colons)
  may require scanning from Linux or WSL using its Linux filesystem.

---

## [0.2.0] - 2026-12-04

### Added

- Added `crypto_locations` to CSV and JSON reports, recording
  repository-relative file paths, one-based line numbers,
  and matched text.
- Added match locations to terminal summaries to help distinguish
  application code from documentation, comments, and test fixtures.
- Added an explanation of the ERROR tier and steps for resolving
  reported clone or scan failures.
- Added NIST, NSA, PQCA, and CBOMkit resource links for further
  assessment and migration planning.
- Added guidance for excluding generated reports from Git using
  `.gitignore`.

### Changed

- Renamed `MEDIUM (Update CI Runtime)` to
  `MEDIUM (Review CI Runtime)` because detecting a runtime version
  does not establish that an upgrade is required.
- Renamed `LOW (No Crypto/CI Found)` to
  `LOW (No Patterns Matched)` to describe the scan result accurately.
- Clarified that LOW does not establish PQC readiness,
  absence of cryptography, or absence of vulnerabilities.
- Clarified that HIGH indicates matching text rather than
  confirmed vulnerable usage or an exposed private key.
- Documented expected matches in the scanner's own repository
  and the existing option to exclude it explicitly.
- Updated README and documentation examples to use the published
  PyPI package through `uvx pqc-org-triage`.
- Reworked triage guidance to distinguish text matches from
  confirmed cryptographic usage, vulnerabilities, and PQC readiness.
- Replaced blanket runtime upgrade thresholds with language-specific
  review suggestions covering libraries, providers, TLS configuration,
  and deployed environments.
- Added guidance for other languages and platforms, including
  external TLS termination points and detection limitations.

### Fixed

- Made crypto pattern matching case-insensitive to detect lowercase
  algorithm names such as `rsa`, `ed25519`, and `x25519`.
- Added detection of generic `BEGIN PRIVATE KEY` and
  `BEGIN ENCRYPTED PRIVATE KEY` headers.
- Prevented workflow read errors from aborting the entire scan;
  affected repositories now receive a `SCAN_ERROR` status.
- Skipped directories matching workflow filename patterns.
- Applied directory exclusions relative to each repository,
  preventing matching ancestor directory names from suppressing scans.
- Corrected installation links, repository URL examples,
  and the report-export command.

### Compatibility

- Consumers comparing complete priority strings must adopt
  the renamed MEDIUM and LOW labels.
- CSV and JSON reports now include the `crypto_locations` field.
  CSV consumers should read columns by header name.

---

## [0.1.0] - 2026-12-04

### Added

- **Parallel Repository Discovery & Scanning (`scanner.py`):**
  Enumerates repositories across one or more GitHub user accounts
  and organizations via the authenticated GitHub CLI (`gh`)
  and runs concurrent ephemeral shallow clones (`--depth=1`)
  inside a self-cleaning temporary directory.
- **PQC & CI Runtime Detection Rules (`rules.py`):**
  Scans source files for quantum-vulnerable asymmetric cryptographic primitives
  (`RSA`, `ECDSA`, `ECDH`, `Ed25519`, `X25519`) and
  embedded PEM private key headers (`RSA`, `EC`, `OPENSSH`), and
  extracts pinned language runtime versions
  (`python`, `java`, `node`, `dotnet`, `rust`) from `.github/workflows/*.yml`.
- **Priority Triage Classification (`rules.py`, `reports.py`):**
  Automatically categorizes and sorts repositories into
  `HIGH`, `MEDIUM`, `LOW`, and `ERROR` tiers.
- **Safe-by-Default CLI & Configuration (`cli.py`):**
  Defaults to non-destructive dry-run terminal summaries
  (`--dry-run`), requires explicit `--write` to export CSV and JSON reports
  to the current working directory,
  supports `--stdout-json` for clean `jq` piping, and
  allows optional TOML configuration (`targets.toml`).
- **Zero-Dependency Standard-Library Test Suite (`tests/`):**
  Unit tests covering detection rules, directory filtering,
  report serialization, and CLI argument/config behavior using `unittest`.
- **Project Metadata & Documentation:**
  Added `README.md`, `CITATION.cff`, `targets.example.toml`, MIT `LICENSE`, etc.

---

## Notes on Versioning and Releases

- We use **SemVer**:
  - **MAJOR** - breaking changes
  - **MINOR** - backward-compatible
  - **PATCH** - fixes, documentation, tooling
- Versions are driven by git tags.
- Push `vX.Y.Z` to start the release workflow.
- Documentation deploys to GitHub Pages on pushes to `main`
  and can also be deployed manually.
- Each GitHub Release includes four attached assets:
  - Python wheel (`.whl`)
  - Source distribution (`.tar.gz`)
  - SPDX SBOM (`sbom.spdx.json`)
  - CycloneDX SBOM (`sbom.cdx.json`)
- PyPI receives the wheel and source distribution through Trusted Publishing.
  The publishing action generates and uploads a PEP 740 attestation for each
  distribution file by default.

## Release Procedure (Required)

Follow these steps exactly when creating a new release.

### Task 1. Update release metadata (manual edits)

1. Update `CITATION.cff`: change `version` and `date-released`
2. Update `CHANGELOG.md`: move from unreleased, add entry, update links
3. Update `pyproject.toml`: update `[tool.hatch.version] fallback-version`

### Task 2. Validate

Recommended. Cleanup, update, validate,
lint Markdown (requires additional tooling),
update deps and check with zizmor.

```shell
uvx pup-clean@latest
uvx pup-clean@latest --delete

uv self update

uvx cffconvert --validate
npx markdownlint-cli2 --fix

uvx gha-tools@latest autoupdate --pin=all --write .github/workflows
uvx zizmor@latest .github/ --fix
# 1 informational or suppressed are still okay
```

Required. First if using PowerShell, or individual commands.

```pwsh
./sit.ps1
```

Alternatively:

```shell
uv python install
uv lock --upgrade
uv sync
uv audit

# set up git hooks
uvx prek install --force
uvx prek update

# run git hooks
git add -A
uvx prek run --all-files

# repeat if changes were made
git add -A
uvx prek run --all-files

# run common chores
uv run ruff format .
uv run ruff check . --fix
uv run ty check
uv run python -m pytest
uv run python -m zensical build
```

Final prep.

```shell
uv run python -c "import shutil; from pathlib import Path; shutil.rmtree(Path('dist'), ignore_errors=True)"

uv build
uvx twine check dist/*
```

### Task 3. Commit, push, tag

```shell
git add -A
git commit -m "Prepare X.Y.Z"
git push -u origin main
```

Verify actions run on GitHub. After success:

```shell
git tag vX.Y.Z -m "X.Y.Z"
git push origin vX.Y.Z
```

## Only As Needed (delete a tag)

```shell
git tag -d vX.Y.Z
git push origin :refs/tags/vX.Y.Z
```

And delete the associated GitHub Release if available.

## Links

[Unreleased]: https://github.com/analytics-toolworks/pqc-org-triage/compare/v0.3.0...HEAD
[0.3.0]: https://github.com/analytics-toolworks/pqc-org-triage/releases/tag/v0.3.0
[0.2.0]: https://github.com/analytics-toolworks/pqc-org-triage/releases/tag/v0.2.0
[0.1.0]: https://github.com/analytics-toolworks/pqc-org-triage/releases/tag/v0.1.0

<!-- markdownlint-enable MD024 -->
