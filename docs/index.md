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
without writing any files to disk:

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

| Priority Tier                    | Trigger Condition                                                                                                                                                                     | Recommended Next Action                                                                                                                              |
| :------------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | :--------------------------------------------------------------------------------------------------------------------------------------------------- |
| **`HIGH (Crypto Found)`**        | Inspected files contain matching algorithm names or private-key headers, including possible documentation and test fixtures. Matches do not confirm vulnerable usage or exposed keys. | Generate a formal CycloneDX 1.6 CBOM (e.g., via IBM CBOMkit) and prioritize hybrid key exchange (`X25519MLKEM768`) for long-lived confidential data. |
| **`MEDIUM (Review CI Runtime)`** | No direct asymmetric primitives matched, but `.github/workflows/*.yml` pins language runtimes.                                                                                        | Verify CI workflows and base containers target PQC-ready runtimes (Python 3.12+ / `cryptography >= 48`, Node 24.7+, JDK 24+, .NET 10, Rust 1.89+).   |
| **`LOW (No Patterns Matched)`**  | No configured crypto or CI runtime patterns matched in the inspected files. This does not establish PQC readiness or absence of cryptography.                                         | Review dependencies, deployed runtimes, external services, and scan limitations; use deeper analysis where cryptography is expected.                 |

---

## Architecture & Module Map

- **`pqc_org_triage.cli`**: Argument parsing, optional TOML configuration loading (`targets.toml`), and execution orchestration.
- **`pqc_org_triage.scanner`**: GitHub CLI repository enumeration, ephemeral shallow cloning, and `ThreadPoolExecutor` scanning.
- **`pqc_org_triage.rules`**: Compiled regex patterns, directory exclusions, and priority classification logic.
- **`pqc_org_triage.reports`**: Priority sorting, CSV/JSON file serialization, and terminal summary output.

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
