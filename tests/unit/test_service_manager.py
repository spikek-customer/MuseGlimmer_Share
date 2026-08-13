import tempfile
import unittest
from pathlib import Path

from service_manager import OpenWebUIService


class FakeProcess:
    pid = 4321


class ServiceManagerTests(unittest.TestCase):
    """FR-RUN-001..007 / FR-STP-001."""

    def test_starts_loopback_waits_for_health_and_writes_process_ledger(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            executable = root / ".venv" / "bin" / "open-webui"
            executable.parent.mkdir(parents=True)
            executable.write_text("safe placeholder", encoding="utf-8")
            executable.chmod(0o700)
            calls = {}

            def launcher(command, **kwargs):
                calls["command"] = command
                calls["environment"] = kwargs["environment"]
                return FakeProcess()

            service = OpenWebUIService(
                root,
                launcher=launcher,
                port_checker=lambda port: False,
                health_checker=lambda url: True,
                process_identity=lambda pid: {"start_time": 123.5},
                browser_opener=lambda url: calls.setdefault("browser", url),
            )
            result = service.start(executable, open_browser=True)
            self.assertEqual(calls["command"][3:5], ["127.0.0.1", "--port"])
            self.assertEqual(calls["environment"]["ENABLE_WEB_SEARCH"], "False")
            self.assertEqual(calls["browser"], "http://127.0.0.1:8080")
            self.assertTrue(result.ledger_path.exists())

    def test_refuses_to_start_when_port_is_already_in_use(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            executable = root / ".venv" / "bin" / "open-webui"
            executable.parent.mkdir(parents=True)
            executable.write_text("safe placeholder", encoding="utf-8")
            executable.chmod(0o700)
            service = OpenWebUIService(root, port_checker=lambda port: True)
            with self.assertRaises(RuntimeError):
                service.start(executable)


if __name__ == "__main__":
    unittest.main()
