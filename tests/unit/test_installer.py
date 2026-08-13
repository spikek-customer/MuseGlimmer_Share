import tempfile
import unittest
from pathlib import Path

from errors import ApprovalError
from installer import Installer


class FakeRunner:
    def __init__(self):
        self.commands = []

    def run(self, command, **kwargs):
        self.commands.append(list(command))
        return type("Result", (), {"returncode": 0, "stdout": "", "stderr": ""})()


class InstallerTests(unittest.TestCase):
    """FR-INS-001..006."""

    def test_plan_is_read_only_and_exact_approval_is_required(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            runner = FakeRunner()
            installer = Installer(root, runner=runner)
            plan = installer.plan("/approved/python3.12")
            self.assertFalse((root / ".venv").exists())
            self.assertEqual(runner.commands, [])
            with self.assertRaises(ApprovalError):
                installer.execute(plan, "yes")
            self.assertEqual(runner.commands, [])

    def test_approved_plan_uses_argument_lists(self):
        with tempfile.TemporaryDirectory() as tmp:
            runner = FakeRunner()
            installer = Installer(Path(tmp), runner=runner)
            plan = installer.plan("/approved/python3.12")
            installer.execute(plan, plan.approval_token)
            self.assertEqual(runner.commands[0], ["/approved/python3.12", "-m", "venv", str(Path(tmp) / ".venv")])
            self.assertTrue(all(isinstance(command, list) for command in runner.commands))


if __name__ == "__main__":
    unittest.main()
