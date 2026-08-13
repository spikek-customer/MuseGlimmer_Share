"""Log data-loss-prevention attacks.

Requirements: FR-PRE-007, FR-RAG-004, FR-LOG-004, NFR-SEC-006,
NFR-PRI-002, T-ADV.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from logging_config import redact_text  # noqa: E402


class LogRedactionAdversarialTests(unittest.TestCase):
    """T-ADV-LOG: labeled secrets and private content must not reach logs."""

    def assert_redacted(self, text: str, secrets: tuple[str, ...]) -> str:
        result = redact_text(text)
        for secret in secrets:
            self.assertNotIn(secret, result)
        self.assertIn("[REDACTED]", result)
        return result

    def test_redacts_common_secret_labels_case_insensitively(self) -> None:
        text = (
            "password=hunter2\n"
            "API_KEY: sk-live-very-secret\n"
            "token=github_pat_private\n"
            "correlation_id=evt-123"
        )

        result = self.assert_redacted(
            text,
            ("hunter2", "sk-live-very-secret", "github_pat_private"),
        )

        self.assertIn("correlation_id=evt-123", result)

    def test_redacts_bearer_authorization_header(self) -> None:
        text = "Authorization: Bearer eyJhbGciOiJIUzI1Ni.secret.signature"
        self.assert_redacted(text, ("eyJhbGciOiJIUzI1Ni.secret.signature",))

    def test_redacts_prompt_and_document_body(self) -> None:
        prompt = "未発表製品コードNEBULA-719"
        document = "顧客番号12345の契約は極秘"
        text = f'prompt="{prompt}"\ndocument_body="{document}"\nevent=rag_indexed'

        result = self.assert_redacted(text, (prompt, document))

        self.assertIn("event=rag_indexed", result)

    def test_redacts_unquoted_private_content_to_end_of_line(self) -> None:
        text = "prompt=未発表計画NEBULA-719\nevent=complete"
        result = self.assert_redacted(text, ("未発表計画NEBULA-719",))
        self.assertIn("event=complete", result)

    def test_redacts_json_secret_values_without_destroying_safe_metadata(self) -> None:
        text = (
            '{"event":"startup","password":"p@ss word",'
            '"access_token":"tok-123","correlation_id":"evt-9"}'
        )

        result = self.assert_redacted(text, ("p@ss word", "tok-123"))

        self.assertIn("startup", result)
        self.assertIn("evt-9", result)

    def test_redacts_token_in_url_query_but_keeps_nonsecret_parameters(self) -> None:
        text = "url=https://example.invalid/callback?token=query-secret&mode=offline"

        result = self.assert_redacted(text, ("query-secret",))

        self.assertIn("mode=offline", result)


if __name__ == "__main__":
    unittest.main()
