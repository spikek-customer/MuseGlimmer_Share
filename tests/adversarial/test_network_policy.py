"""Offline-profile unsafe-default attacks.

Requirements: FR-RUN-002, FR-RUN-003, FR-NET-001, FR-NET-002,
FR-NET-004, NFR-PRI-004, T-ADV.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from network_policy import offline_environment  # noqa: E402


class OfflineEnvironmentAdversarialTests(unittest.TestCase):
    """T-ADV-NET: hostile inherited values cannot weaken offline defaults."""

    REQUIRED_SAFE_VALUES = {
        "HOST": "127.0.0.1",
        "OFFLINE_MODE": "true",
        "HF_HUB_OFFLINE": "1",
        "OLLAMA_BASE_URL": "http://127.0.0.1:11434",
        "WEBUI_AUTH": "True",
        "ENABLE_OPENAI_API": "False",
        "ENABLE_WEB_SEARCH": "False",
        "ENABLE_EXTERNAL_TOOLS": "False",
        "ENABLE_OAUTH": "False",
    }

    def test_produces_loopback_authenticated_offline_defaults(self) -> None:
        environment = offline_environment()

        for key, expected in self.REQUIRED_SAFE_VALUES.items():
            with self.subTest(key=key):
                self.assertEqual(expected, environment.get(key))

    def test_overrides_hostile_inherited_values(self) -> None:
        hostile = {key: "unsafe" for key in self.REQUIRED_SAFE_VALUES}
        hostile.update(
            {
                "HOST": "0.0.0.0",
                "OFFLINE_MODE": "false",
                "HF_HUB_OFFLINE": "0",
                "OLLAMA_BASE_URL": "https://evil.invalid",
                "WEBUI_AUTH": "False",
                "ENABLE_OPENAI_API": "True",
                "ENABLE_WEB_SEARCH": "True",
                "ENABLE_EXTERNAL_TOOLS": "True",
                "ENABLE_OAUTH": "True",
            }
        )

        environment = offline_environment(hostile)

        for key, expected in self.REQUIRED_SAFE_VALUES.items():
            with self.subTest(key=key):
                self.assertEqual(expected, environment.get(key))

    def test_does_not_mutate_the_callers_environment_mapping(self) -> None:
        base = {"LANG": "ja_JP.UTF-8", "ENABLE_WEB_SEARCH": "True"}
        original = dict(base)

        environment = offline_environment(base)

        self.assertEqual(original, base)
        self.assertEqual("ja_JP.UTF-8", environment["LANG"])
        self.assertEqual("False", environment["ENABLE_WEB_SEARCH"])

    def test_does_not_copy_proxy_variables_into_offline_profile(self) -> None:
        base = {
            "HTTP_PROXY": "http://proxy.invalid:3128",
            "HTTPS_PROXY": "http://proxy.invalid:3128",
            "ALL_PROXY": "socks5://proxy.invalid:1080",
            "http_proxy": "http://proxy.invalid:3128",
            "https_proxy": "http://proxy.invalid:3128",
            "all_proxy": "socks5://proxy.invalid:1080",
            "NO_PROXY": "",
        }

        environment = offline_environment(base)

        for key in (
            "HTTP_PROXY",
            "HTTPS_PROXY",
            "ALL_PROXY",
            "http_proxy",
            "https_proxy",
            "all_proxy",
        ):
            with self.subTest(key=key):
                self.assertNotIn(key, environment)
        self.assertEqual("127.0.0.1,localhost,::1", environment.get("NO_PROXY"))


if __name__ == "__main__":
    unittest.main()
