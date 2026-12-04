import unittest

from pqc_org_triage.rules import (
    CI_VERSION_PATTERNS,
    CRYPTO_PATTERN,
    PRIORITY_ERROR,
    PRIORITY_HIGH,
    PRIORITY_LOW,
    PRIORITY_MEDIUM,
    classify_repo,
)


class TestRules(unittest.TestCase):
    def test_crypto_pattern_matches_asymmetric_primitives(self) -> None:
        sample = """
        from cryptography.hazmat.primitives.asymmetric import rsa, ec, ed25519, x25519
        alg = "ECDSA"
        kex = "ECDH"
        key_type = "RSA"
        """
        hits = {m.group(0) for m in CRYPTO_PATTERN.finditer(sample)}
        self.assertEqual(
            hits,
            {"rsa", "ed25519", "x25519", "ECDSA", "ECDH", "RSA"},
        )

    def test_crypto_pattern_matches_private_key_headers(self) -> None:
        pem = "-----BEGIN RSA PRIVATE KEY-----\nMIIEpAIBAAKCAQEA..."
        ec_pem = "-----BEGIN EC PRIVATE KEY-----\nMHcCAQEEI..."
        ssh_pem = "-----BEGIN OPENSSH PRIVATE KEY-----\nb3BlbnNzaC1rZXktdjE..."

        self.assertIsNotNone(CRYPTO_PATTERN.search(pem))
        self.assertIsNotNone(CRYPTO_PATTERN.search(ec_pem))
        self.assertIsNotNone(CRYPTO_PATTERN.search(ssh_pem))

    def test_crypto_pattern_ignores_substrings_in_unrelated_words(self) -> None:
        benign = "def parse_universal_data(): return 'rehearsal'"
        self.assertIsNone(CRYPTO_PATTERN.search(benign))

    def test_ci_version_patterns(self) -> None:
        workflow = """
        steps:
          - uses: actions/setup-python@v5
            with:
              python-version: '3.11'
          - uses: actions/setup-java@v4
            with:
              java-version: '17'
          - uses: actions/setup-node@v4
            with:
              node-version: 20
          - uses: actions/setup-dotnet@v4
            with:
              dotnet-version: '8.0'
          - uses: dtolnay/rust-toolchain@stable
            with:
              toolchain: 1.82.0
        """
        detected = set()
        for runtime, pattern in CI_VERSION_PATTERNS.items():
            for match in pattern.findall(workflow):
                detected.add(f"{runtime}:{match}")

        self.assertEqual(
            detected,
            {"python:3.11", "java:17", "node:20", "dotnet:8.0", "rust:1.82.0"},
        )

    def test_classify_repo_precedence(self) -> None:
        self.assertEqual(
            classify_repo("CLONE_ERROR (128)", {"RSA"}, {"python:3.11"}),
            PRIORITY_ERROR,
        )
        self.assertEqual(
            classify_repo("OK", {"RSA"}, {"python:3.11"}),
            PRIORITY_HIGH,
        )
        self.assertEqual(
            classify_repo("OK", set(), {"python:3.11"}),
            PRIORITY_MEDIUM,
        )
        self.assertEqual(
            classify_repo("OK", set(), set()),
            PRIORITY_LOW,
        )


if __name__ == "__main__":
    unittest.main()
