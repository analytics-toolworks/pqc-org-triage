# `pqc-org-triage`

**Parallel GitHub repository discovery and triage**
to support **Post-Quantum Cryptography (PQC) migration review.**
It does **NOT** certify PQC readiness.

`pqc-org-triage` enumerates repositories across GitHub
personal accounts and organizations
via the authenticated GitHub CLI (`gh`),
performs concurrent ephemeral shallow clones inside a
self-cleaning temporary directory, and
classifies repositories by matched crypto text and CI runtime patterns.

---

## Why Post-Quantum Triage Matters

Public-key algorithms such as
**RSA**, **ECDSA**, **ECDH**, **Ed25519**, and **X25519**
are vulnerable to cryptographically relevant quantum computers.
Because encrypted network traffic and archives can be captured today
and decrypted later (**Harvest Now, Decrypt Later**),
organizations are migrating toward NIST-standardized post-quantum algorithms
(**ML-KEM / FIPS 203**, **ML-DSA / FIPS 204**, and **SLH-DSA / FIPS 205**).

Before running deep single-repository Cryptographic Bill of Materials (CBOM)
tools across hundreds of repositories,
`pqc-org-triage` narrows the scope to the specific repositories
with matched indicators for further review.

---

## Quick Start

### Prerequisites

1. **[`uv`](https://astral.sh)** installed (`curl -LsSf https://astral.sh | sh`)
2. **[GitHub CLI (`gh`)](https://github.com)** installed and authenticated (`gh auth login`)

### Run a Safe Dry Run (Default)

By default, `pqc-org-triage` prints a terminal summary
without saving report files.
Scanning creates temporary shallow clones and
attempts to remove them afterward:

```shell
uvx pqc-org-triage <target-handle>
```

### Export CSV and JSON Reports (`--write`)

Pass `--write` to save sorted reports into your current working directory:

```shell
uvx pqc-org-triage <target-handle> --write
```

### Example (Using This Tool's GitHub Organization)

```shell
uvx pqc-org-triage analytics-toolworks
uvx pqc-org-triage analytics-toolworks --write
```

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

## Scan Scope and Filtering

Crypto matching inspects eligible UTF-8 text files up to 512 KiB.
It skips configured dependency/build directories, symbolic links,
known binary extensions, files containing NUL bytes,
invalid UTF-8, and certain control characters.

Images, PDFs, Office documents, databases, archives, and compiled
artifacts are not decoded or analyzed. Their exclusion reduces
irrelevant raw-byte matches; it does not establish that they contain
no cryptography or sensitive material.

Eligible vendored code and dependency metadata remain in scope.
For example, `vendor/` is inspected, while `node_modules/` is excluded.
A dependency name, lockfile entry, or documentation example can match
without demonstrating cryptographic use by the application.

These filters apply to crypto matching. CI runtime extraction
separately inspects workflow files.

## Evidence Categories

The `evidence_categories` field summarizes path-based categories
across a repository's crypto matches:

| Category                | Meaning                                                                           |
| :---------------------- | :-------------------------------------------------------------------------------- |
| `vendored`              | Matches under recognized vendor directories.                                      |
| `dependency_metadata`   | Matches in recognized manifests or lockfiles.                                     |
| `test_or_fixture`       | Matches in recognized test or fixture paths.                                      |
| `documentation`         | Matches in recognized documentation paths or formats.                             |
| `project_configuration` | Matches under `.github` or `.security`, unless another category takes precedence. |
| `other`                 | Matches not assigned to the categories above.                                     |
| `None`                  | No crypto match locations were recorded.                                          |

Categories are heuristic, repository-level summaries.
They do not identify verified production usage or change priority:
a match in any category can produce HIGH.
Use `crypto_locations` to inspect individual matches.

## Error Diagnostics

Reports include `error_category` and `clone_attempts`.
The attempt count includes the initial clone attempt.
Recognized clone error categories include `transient_network`,
`rate_limit`, `access_or_authentication`, and `unknown_clone_failure`.
Filesystem errors may use an exception name.

Clone diagnostics omit raw subprocess error messages.
Categories help guide investigation but do not establish a definitive cause.

## Match Evidence

The `crypto_locations` report field records repository-relative paths,
one-based line numbers, and matched text.
Use it to distinguish application code from documentation,
comments, detection rules, and test fixtures.

The scanner itself remains included by default.
Its own patterns and examples can produce HIGH results;
review their context before deciding whether to exclude it.

`status: OK` means the scan completed without a reported error.
It does **NOT** certify full coverage, security, or PQC readiness.

## Triage Tiers

Tiers prioritize manual review based on text matches.
They do not measure vulnerability severity or certify PQC readiness.

| Priority Tier                    | Trigger Condition                                                                                                                                                      | Recommended Next Action                                                                                                                                                                                                                                                                                             |
| :------------------------------- | :--------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **`HIGH (Crypto Found)`**        | A configured crypto pattern matched in an inspected file. Matches may occur in application code, documentation, comments, or test fixtures.                            | Review `crypto_locations` to confirm the context. For actual cryptographic usage, inventory algorithms and dependencies, consider a Cryptographic Bill of Materials (CBOM), and consult current migration guidance. For a confirmed exposed private key, follow your incident-response and key-rotation procedures. |
| **`MEDIUM (Review CI Runtime)`** | No configured crypto patterns matched, but a CI runtime pattern matched in a workflow file. This does not establish that the runtime is outdated or lacks PQC support. | Compare detected CI versions with deployed runtimes. Upgrade unsupported versions, then verify the cryptographic libraries, providers, and protocol settings required by your application against current vendor documentation. A runtime upgrade alone does not establish PQC readiness.                           |
| **`LOW (No Patterns Matched)`**  | No configured crypto or CI runtime patterns matched in the inspected files. This does not establish absence of cryptography or PQC readiness.                          | Review scan limitations, dependencies, and external services. Where cryptography is expected, use deeper code, dependency, or configuration analysis before drawing conclusions.                                                                                                                                    |
| **`ERROR`**                      | A reported clone or scan error prevented assessment of the repository.                                                                                                 | Review `status`, resolve access or filesystem problems, and rerun the scan before interpreting the repository's results.                                                                                                                                                                                            |

## Retry Failed Repositories

To rescan only ERROR entries from a saved JSON report:

```shell
uvx pqc-org-triage --retry-errors previous_report.json --write
```

Do not provide account or organization names with this option.
The new report contains only retried repositories and does not
merge with the original report.

Default retry outputs are `retry_pqc_triage_report.csv`
and `retry_pqc_triage_report.json`.
Use a separate `--out-dir` to preserve outputs from multiple retry runs.

Recognized transient network failures receive up to three clone
attempts.
Rate-limit and authentication failures require review
before another run.

## Architecture & Module Map

- **`pqc_org_triage.cli`**: Argument parsing, optional TOML
  configuration loading (`targets.toml`), and execution orchestration.
- **`pqc_org_triage.scanner`**: GitHub CLI repository enumeration,
  ephemeral shallow cloning, and `ThreadPoolExecutor` scanning.
- **`pqc_org_triage.rules`**: Compiled regex patterns,
  directory exclusions, and priority classification logic.
- **`pqc_org_triage.reports`**: Priority sorting, CSV/JSON file serialization,
  and terminal summary output.

See the [API Reference](api.md) for auto-generated module and function documentation.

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
