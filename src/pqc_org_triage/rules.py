"""Detection patterns, file filtering rules, and triage priority classification."""

from pathlib import PurePosixPath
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

# Build and virtual environment directories skipped during scans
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

# Maximum size of inspected files (512 KB cap)
MAX_FILE_BYTES: int = 512 * 1024

# Binary formats are not suitable for raw text-pattern inspection.
BINARY_SUFFIXES = frozenset(
    {
        ".png",
        ".jpg",
        ".jpeg",
        ".gif",
        ".webp",
        ".ico",
        ".pdf",
        ".docx",
        ".xlsx",
        ".pptx",
        ".wasm",
        ".db",
        ".sqlite",
        ".sqlite3",
        ".exe",
        ".dll",
        ".so",
        ".dylib",
        ".zip",
        ".gz",
        ".jar",
        ".pyc",
        ".o",
        ".a",
    }
)


def evidence_category(relative_path: str) -> str:
    """Describe path-based provenance, not verified cryptographic use."""
    path = PurePosixPath(relative_path.lower())
    parts = set(path.parts[:-1])
    if parts & {"vendor", "vendored", "third_party", "third-party"}:
        return "vendored"
    if path.name in {
        "package-lock.json",
        "pnpm-lock.yaml",
        "yarn.lock",
        "uv.lock",
        "cargo.lock",
        "poetry.lock",
        "go.sum",
        "pom.xml",
        "go.mod",
        "pyproject.toml",
        "package.json",
        "cargo.toml",
        "requirements.txt",
    }:
        return "dependency_metadata"
    if parts & {"test", "tests", "fixtures", "testdata"} or path.name.startswith(
        "test_"
    ):
        return "test_or_fixture"
    if parts & {"docs", "documentation"} or path.suffix in {".md", ".rst"}:
        return "documentation"
    if parts & {".github", ".security"}:
        return "project_configuration"
    return "other"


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
