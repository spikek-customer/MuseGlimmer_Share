import unittest

from network_policy import audit_offline_environment, offline_environment


class OfflineEnvironmentTests(unittest.TestCase):
    """FR-NET-001..005."""

    def test_enforces_offline_defaults(self):
        env = offline_environment({"ENABLE_OPENAI_API": "True", "TOKEN": "keep"})
        expected = {
            "OFFLINE_MODE": "true",
            "HF_HUB_OFFLINE": "1",
            "RAG_EMBEDDING_MODEL_AUTO_UPDATE": "False",
            "RAG_RERANKING_MODEL_AUTO_UPDATE": "False",
            "WHISPER_MODEL_AUTO_UPDATE": "False",
            "ENABLE_OPENAI_API": "False",
            "ENABLE_WEB_SEARCH": "False",
            "OLLAMA_BASE_URL": "http://127.0.0.1:11434",
        }
        for key, value in expected.items():
            self.assertEqual(env[key], value)
        self.assertEqual(env["TOKEN"], "keep")

    def test_audit_reports_unsafe_override(self):
        env = offline_environment()
        env["ENABLE_OPENAI_API"] = "True"
        findings = audit_offline_environment(env)
        self.assertTrue(any(f.key == "ENABLE_OPENAI_API" for f in findings))

    def test_audit_passes_generated_environment(self):
        self.assertEqual(audit_offline_environment(offline_environment()), [])


if __name__ == "__main__":
    unittest.main()
