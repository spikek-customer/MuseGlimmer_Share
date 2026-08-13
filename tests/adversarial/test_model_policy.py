"""Model-tag command-injection attacks.

Requirements: FR-MOD-001, NFR-SEC-003, NFR-SEC-007, T-ADV.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from model_policy import validate_model_tag  # noqa: E402


class ModelTagAdversarialTests(unittest.TestCase):
    """T-ADV-MODEL: model tags are data, never shell syntax or URLs."""

    def test_accepts_the_approved_model_tag_without_rewriting_it(self) -> None:
        tag = "muse-glimmer:30b-q4_K_M"
        self.assertEqual(tag, validate_model_tag(tag))

    def test_rejects_empty_or_whitespace_only_tags(self) -> None:
        for tag in ("", " ", "\t", "\n"):
            with self.subTest(tag=repr(tag)), self.assertRaises(ValueError):
                validate_model_tag(tag)

    def test_rejects_shell_metacharacters_and_command_substitution(self) -> None:
        malicious_tags = (
            "muse-glimmer:30b; touch PWNED",
            "muse-glimmer:30b && whoami",
            "muse-glimmer:30b | sh",
            "muse-glimmer:$(id)",
            "muse-glimmer:`id`",
            "muse-glimmer:30b\nwhoami",
            "%COMSPEC% /c whoami",
            "muse-glimmer:30b & calc.exe",
        )
        for tag in malicious_tags:
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                validate_model_tag(tag)

    def test_rejects_urls_options_and_path_traversal(self) -> None:
        malicious_tags = (
            "https://evil.invalid/model",
            "--insecure",
            "../private/model",
            "muse-glimmer/../../private:latest",
            "muse glimmer:30b",
        )
        for tag in malicious_tags:
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                validate_model_tag(tag)

    def test_rejects_syntactically_safe_but_unapproved_models(self) -> None:
        for tag in ("llama3:latest", "muse-glimmer:latest", "muse-glimmer:30b-q8_0"):
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                validate_model_tag(tag)

    def test_rejects_non_string_input(self) -> None:
        for tag in (None, 30, b"model:tag"):
            with self.subTest(tag=tag), self.assertRaises((TypeError, ValueError)):
                validate_model_tag(tag)  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
