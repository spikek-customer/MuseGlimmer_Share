import unittest

from command_runner import CommandRunner
from errors import ValidationError


class CommandRunnerTests(unittest.TestCase):
    """NFR-SEC-007 / CWE-78."""

    def test_rejects_string_commands_and_shell_mode(self):
        runner = CommandRunner()
        with self.assertRaises(ValidationError):
            runner.run("python -m venv .venv")
        with self.assertRaises(ValidationError):
            runner.run(["python", "-V"], shell=True)


if __name__ == "__main__":
    unittest.main()
