# `pqc-org-triage`

**Parallel GitHub repository discovery and triage**
for **Post-Quantum Cryptography (PQC) migration readiness.**

`pqc-org-triage` enumerates repositories across GitHub
personal accounts and organizations
via the authenticated GitHub CLI (`gh`),
performs concurrent ephemeral shallow clones inside a
self-cleaning temporary directory, and
classifies repositories by cryptographic exposure and CI runtime readiness.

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
that require immediate attention.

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

## Triage Tiers

| Priority Tier                    | Trigger Condition                                                                                                      | Recommended Next Action                                                                                                                              |
| :------------------------------- | :--------------------------------------------------------------------------------------------------------------------- | :--------------------------------------------------------------------------------------------------------------------------------------------------- |
| **`HIGH (Crypto Found)`**        | Source files contain asymmetric primitives (`RSA`, `ECDSA`, `ECDH`, `Ed25519`, `X25519`) or embedded PEM private keys. | Generate a formal CycloneDX 1.6 CBOM (e.g., via IBM CBOMkit) and prioritize hybrid key exchange (`X25519MLKEM768`) for long-lived confidential data. |
| **`MEDIUM (Update CI Runtime)`** | No direct asymmetric primitives matched, but `.github/workflows/*.yml` pins language runtimes.                         | Verify CI workflows and base containers target PQC-ready runtimes (Python 3.12+ / `cryptography >= 48`, Node 24.7+, JDK 24+, .NET 10, Rust 1.89+).   |
| **`LOW (No Crypto/CI Found)`**   | No direct asymmetric primitives or pinned CI runtimes detected.                                                        | Maintain standard automated dependency updates.                                                                                                      |

---

## Architecture & Module Map

- **`pqc_org_triage.cli`**: Argument parsing, optional TOML configuration loading (`targets.toml`), and execution orchestration.
- **`pqc_org_triage.scanner`**: GitHub CLI repository enumeration, ephemeral shallow cloning, and `ThreadPoolExecutor` scanning.
- **`pqc_org_triage.rules`**: Compiled regex patterns, directory exclusions, and priority classification logic.
- **`pqc_org_triage.reports`**: Priority sorting, CSV/JSON file serialization, and terminal summary output.

See the [API Reference](api.md) for auto-generated module and function documentation.
