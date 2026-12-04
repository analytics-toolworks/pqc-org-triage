"""Detection patterns, file filtering rules, and triage priority classification."""

import re

# Quantum-vulnerable asymmetric algorithms and embedded private key headers
# Upper-case, lower-case, and generic PEM private keys
CRYPTO_PATTERN = re.compile(
    r"\b(?:RSA|ECDSA|ECDH|Ed25519|X25519)\b"
    r"|BEGIN (?:(?:RSA|EC|OPENSSH|ENCRYPTED) )?PRIVATE KEY",
    re.IGNORECASE,
)

# Pinned language runtime versions in .github/workflows/*.yml
CI_VERSION_PATTERNS: dict[str, re.Pattern[str]] = {
    "python": re.compile(r"python-version:\s*['\"]?([0-9]+\.[0-9x]+)"),
    "java": re.compile(r"java-version:\s*['\"]?([0-9]+)"),
    "node": re.compile(r"node-version:\s*['\"]?([0-9]+)"),
    "dotnet": re.compile(r"dotnet-version:\s*['\"]?([0-9]+\.[0-9]+)"),
    "rust": re.compile(r"toolchain:\s*['\"]?([a-zA-Z0-9._-]+)"),
}

# Vendor, build, and virtual environment directories skipped during scans
SKIP_DIRS: set[str] = {
    ".git",
    "node_modules",
    "target",
    "bin",
    "obj",
    "__pycache__",
    ".venv",
    "venv",
}

# Skip large generated or binary-like assets (512 KB cap)
MAX_FILE_BYTES: int = 512 * 1024

PRIORITY_HIGH = "HIGH (Crypto Found)"
PRIORITY_MEDIUM = "MEDIUM (Review CI Runtime)"
PRIORITY_LOW = "LOW (No Patterns Matched)"
PRIORITY_ERROR = "ERROR"

PRIORITY_ORDER: dict[str, int] = {
    PRIORITY_HIGH: 0,
    PRIORITY_MEDIUM: 1,
    PRIORITY_LOW: 2,
    PRIORITY_ERROR: 3,
}


def classify_repo(
    scan_status: str,
    crypto_hits: set[str],
    ci_runtimes: set[str],
) -> str:
    """Assign a triage tier based on scan status and discovered indicators."""
    if scan_status != "OK":
        return PRIORITY_ERROR
    if crypto_hits:
        return PRIORITY_HIGH
    if ci_runtimes:
        return PRIORITY_MEDIUM
    return PRIORITY_LOW
