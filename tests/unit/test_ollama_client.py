import io
import json
import unittest

from ollama_client import OllamaClient


class FakeResponse(io.BytesIO):
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


class OllamaClientTests(unittest.TestCase):
    """FR-MOD-001..003 / FR-STP-003."""

    def test_lists_models_through_loopback_json_api(self):
        requests = []

        def opener(request, timeout):
            requests.append(request)
            return FakeResponse(json.dumps({"models": [{"name": "muse-glimmer:30b-q4_K_M"}]}).encode())

        client = OllamaClient(opener=opener)
        self.assertEqual(client.list_models(), ("muse-glimmer:30b-q4_K_M",))
        self.assertTrue(requests[0].full_url.startswith("http://127.0.0.1:11434/"))

    def test_rejects_non_loopback_base_url(self):
        with self.assertRaises(ValueError):
            OllamaClient("https://example.invalid")


if __name__ == "__main__":
    unittest.main()
