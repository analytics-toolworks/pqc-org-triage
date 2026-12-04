# pqc-org-triage

[![PyPI](https://img.shields.io/pypi/v/pqc-org-triage?logo=pypi&label=pypi)](https://pypi.org/project/pqc-org-triage/)
[![Docs Site](https://img.shields.io/badge/docs-site-blue?logo=github)](https://analytics-toolworks.github.io/pqc-org-triage/)
[![Python](https://img.shields.io/python/required-version-toml?tomlFilePath=https://raw.githubusercontent.com/analytics-toolworks/pqc-org-triage/main/pyproject.toml&logo=python)](https://github.com/analytics-toolworks/pqc-org-triage/blob/main/pyproject.toml)
![uv](https://img.shields.io/badge/uv-managed-DE5FE9)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

[![CI](https://github.com/analytics-toolworks/pqc-org-triage/actions/workflows/ci-python-zensical.yml/badge.svg?branch=main)](https://github.com/analytics-toolworks/pqc-org-triage/actions/workflows/ci-python-zensical.yml)
[![Docs](https://github.com/analytics-toolworks/pqc-org-triage/actions/workflows/deploy-zensical.yml/badge.svg?branch=main)](https://github.com/analytics-toolworks/pqc-org-triage/actions/workflows/deploy-zensical.yml)
[![Links](https://github.com/analytics-toolworks/pqc-org-triage/actions/workflows/links.yml/badge.svg?branch=main)](https://github.com/analytics-toolworks/pqc-org-triage/actions/workflows/links.yml)
[![Dependabot](https://img.shields.io/badge/Dependabot-enabled-brightgreen.svg)](https://github.com/analytics-toolworks/pqc-org-triage/security)

<img
src="https://raw.githubusercontent.com/analytics-toolworks/pqc-org-triage/main/docs/images/profile.png"
alt="profile logo"
width="110">

A fast, zero-dependency command-line tool that
discovers repositories across GitHub accounts and organizations,
performs ephemeral shallow clones in parallel,
and identifies text patterns for
**Post-Quantum Cryptography (PQC)** migration review.
It does **NOT** certify PQC readiness.

## Overview & Purpose

Modern public-key cryptography,
such as **RSA**, **ECDSA**, **ECDH**, **Ed25519**, and **X25519**,
relies on mathematical problems that sufficiently powerful quantum
computers will be able to break.
Because adversaries can intercept and store encrypted traffic today
to decrypt it once quantum hardware matures
(a threat known as **Harvest Now, Decrypt Later** or **HNDL**),
organizations and developers are transitioning toward
NIST-standardized post-quantum algorithms
(**ML-KEM / FIPS 203**, **ML-DSA / FIPS 204**, and
**SLH-DSA / FIPS 205**).

Before generating a formal Cryptographic Bill of Materials (CBOM)
or refactoring source code, teams need visibility
into where vulnerable cryptographic primitives
and outdated language runtimes exist across their repositories.

`pqc-org-triage` automates that initial discovery phase
without hitting GitHub's REST Code Search rate limits and
without leaving cloned repositories behind on disk.

## Scope, Access Control & Responsible Use

### Authorization & Visibility

`pqc-org-triage` executes strictly under the permissions
of the authenticated local GitHub CLI (`gh`) session.
It cannot bypass GitHub access controls or
inspect private repositories to which the authenticated user
has not already been granted read access.

### Authorized Assessments Only

Users should run this tool only against personal accounts,
university organizations, or enterprise repositories
they own or have explicit authorization to audit.

### Safe-by-Default Execution

By default, the tool runs in **dry-run mode**,
printing a summary to the terminal
without writing any files to disk.
Local report generation requires passing `--write` explicitly,
and generated reports should be stored securely
(never committed to public repositories)
as they inventory cryptographic surface areas.

## Prerequisites & Installation

### 1. Install `uv`

`uv` allows you to execute `pqc-org-triage` directly
in an isolated environment without manually
managing Python virtual environments or global packages.

### macOS and Linux

```bash
curl -LsSf https://astral.sh | sh
```

### Windows (PowerShell)

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh | iex"
```

Ensure Python 3.15 is available;
`uv` will automatically download a compatible Python runtime
if one is not already installed.

### 2. Install and Authenticate the GitHub CLI (`gh`)

`pqc-org-triage` relies on your local `gh` session
to list repositories and perform shallow clones.

1. Install `gh` from [GitHub CLI](https://cli.github.com/)
   (or via `brew install gh`, `winget install GitHub.cli`,
   or your Linux package manager).

2. Authenticate your account:

```shell
gh auth login
```

If scanning private organization repositories,
ensure your token includes the `repo` and `read:org` scopes.

<details>
<summary>Finding Your Account or Organization Name</summary>

Pass the exact GitHub **handle (slug)**
(not the display name) as the target argument:

- **Personal GitHub Account:** Your handle is the username shown
  in your profile URL (`https://github.com/<username>`),
  or found by running:

```shell
gh api user --jq .login
```

- **GitHub Organization:** Your organization's slug is the identifier
  in its GitHub URL (`https://github.com/<organization-slug>`),
  or listed via:

```shell
gh org list
```

</details>

## Usage

### 1. Preview Results (Safe Dry Run, the Default)

Running the tool with one or more handles prints progress and
a triage summary to the terminal without creating any files on disk:

```shell
# Scan a single personal account or organization
uvx pqc-org-triage <target-handle>

# Scan multiple accounts and organizations in a single run
uvx pqc-org-triage <username> <org-one> <org-two>
```

### 2. Save CSV and JSON Reports (`--write`)

Pass `--write` to export sorted CSV and JSON reports
into your **current working directory**:

```bash
uvx pqc-org-triage <target-handle> --write
```

**Single-target runs** write `<target-handle>_pqc_triage_report.csv`
and `.json` so sequential scans of different organizations
do not overwrite earlier results.

**Multi-target runs** write `pqc_triage_report.csv` and `.json`.

Reports default to the current working directory.
If that directory is inside a Git repository, add these patterns
to the repository's `.gitignore` before generating reports:

```gitignore
# Local PQC triage reports
*_pqc_triage_report.csv
*_pqc_triage_report.json
pqc_triage_report.csv
pqc_triage_report.json
```

These patterns cover default single-target and multi-target filenames.
If you use custom output filenames, add matching ignore entries
or save reports outside the repository with `--out-dir`.

`.gitignore` will not affect files already staged or tracked.

### 3. Pipe JSON Directly to Other Tools (`--stdout-json`)

For automated pipelines or `jq` filtering without writing files to disk:

```shell
uvx pqc-org-triage <target-handle> --stdout-json | jq '.[] | select(.priority | startswith("HIGH"))'
```

## Command-Line Reference

```text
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
```

## Match Evidence

Reports include `crypto_hits` and `crypto_locations`.
Each location contains a repository-relative file path,
a one-based line number, and the matched text.

Use these locations to distinguish application code from
documentation, comments, detection rules, and test fixtures.
Locations identify matches in the scanned checkout;
line numbers may change in later revisions.

`status: OK` means the scan completed without a reported error.
It does **NOT** certify full coverage, security, or PQC readiness.

## Interpreting Results & Recommended Next Steps

Repositories are automatically sorted into three actionable tiers:

### 1. `HIGH (Crypto Found)`

### HIGH Signifies

Inspected files contain text matching configured algorithm names
or private-key headers.

**HIGH is a review signal**, NOT confirmation of vulnerable cryptography
or an exposed private key.
Matches may occur in application code,
documentation, comments, detection rules, or test fixtures.
Verify the context before deciding on remediation.

The scanner's own repository is included by default and can receive
HIGH because its rules, documentation, and tests contain these patterns.
After reviewing those matches, you can explicitly omit it,
for example:

```shell
uvx pqc-org-triage analytics-toolworks --exclude analytics-toolworks/pqc-org-triage
```

### What to do next for HIGH

1. **Generate a formal CBOM:** Run a deeper AST/dependency scanner
   such as [IBM CBOMkit](https://github.com/cbomkit/cbomkit)
   (`cbomkit-hyperion`) on these specific repositories
   to produce a standardized
   **CycloneDX 1.6 Cryptographic Bill of Materials**.
2. **Prioritize by data confidentiality lifespan:**
   Address key establishment and encryption used
   for long-lived sensitive data first
   (to mitigate Harvest Now, Decrypt Later exposure),
   adopting hybrid key exchanges
   such as **`X25519MLKEM768`**
   for TLS 1.3 and OpenSSH 10.0+.
3. **Remove hardcoded keys:** Rotate and purge any
   committed private key files immediately.

### 2. `MEDIUM (Review CI Runtime)`

### MEDIUM Signifies

No direct asymmetric cryptographic primitives were matched
in source files, but `.github/workflows/*.yml`
pins language runtimes that may lack native PQC support or
hybrid TLS 1.3 defaults.

### What to do next for MEDIUM

Upgrade CI workflows and base container images to PQC-capable runtime baselines:

- **Java / JDK:** JDK 24+ (or JDK 25 LTS) for built-in
  `ML-KEM` and `ML-DSA` providers
- **Python:** Python 3.12+ with `cryptography >= 48.0`
  (and OpenSSL 3.5+ for `ssl`)
- **Node.js / TypeScript:** Node.js 24.7+ (bundles OpenSSL 3.5+)
- **C# / .NET:** .NET 10 (`System.Security.Cryptography` PQC classes)
- **Rust:** Rust 1.89+ with `rustls >= 0.23.27`
  (`aws-lc-rs` crypto provider)

### 3. `LOW (No Patterns Matched)`

### LOW Signifies

The configured crypto and CI runtime patterns produced no matches
in the files inspected.

LOW does **NOT establish PQC readiness**, **absence of cryptography**,
or **absence of vulnerabilities**.
Matches can be missed because of unsupported syntax, excluded directories,
file-size limits, unreadable files, or cryptography supplied by dependencies
and external services.

### What to do next for LOW

Review the application's dependencies, deployed runtimes,
and external services before drawing conclusions about PQC readiness.

Use deeper analysis where cryptography is expected,
and maintain routine dependency updates for example,
via Dependabot or Renovate.

---

## Annotations

[.annotations/annotations.md](https://github.com/analytics-toolworks/pqc-org-triage/blob/main/.annotations/annotations.md)

## Citation

[CITATION.cff](https://github.com/analytics-toolworks/pqc-org-triage/blob/main/CITATION.cff)

## Documentation

- [Documentation](https://analytics-toolworks.github.io/pqc-org-triage)

## License

[MIT](https://github.com/analytics-toolworks/pqc-org-triage/blob/main/LICENSE)

## Releases

- [GitHub Releases](https://github.com) (includes `.whl`, `.tar.gz`, `sbom.spdx.json`, and `sbom.cdx.json`)
- [PyPI](https://pypi.org)

## Resources

- [NIST PQC Transition Guidance](https://www.nist.gov/publications/transition-post-quantum-cryptography-standards):
  Guidance for planning migration from quantum-vulnerable cryptography
  to post-quantum standards.
- [NSA Post-Quantum Cryptography Resource Hub](https://www.nsa.gov/Cybersecurity/Post-Quantum-Cryptography-Resource-Hub/):
  Advisories, vendor questions, and Commercial National Security
  Algorithm (CNSA) Suite 2.0 guidance, with a focus on
  National Security Systems and defense organizations.
- [Post-Quantum Cryptography Alliance (PQCA)](https://pqca.org/):
  Open-source projects and community resources supporting PQC adoption.
- [PQCA CBOMkit](https://github.com/cbomkit):
  Tools for cryptographic inventory and further assessment
  after initial repository triage.
- [NIST Statement on Recent Cryptographic Security Research
  (December 3, 2026)](https://www.nist.gov/pqc/nist-statement-implications-recent-research-cryptographic-security):
  NIST's assessment of recent research and its call to accelerate
  PQC migration, prioritizing high-risk and critical systems.

These resources support further investigation and migration planning.
This scanner does not verify compliance with their guidance.
