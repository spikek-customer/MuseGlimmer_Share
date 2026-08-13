import unittest

from errors import ValidationError
from model_policy import validate_model_tag


class ModelTagTests(unittest.TestCase):
    """FR-MOD-001 / NFR-SEC-007 / CWE-78."""

    def test_accepts_default_model(self):
        self.assertEqual(
            validate_model_tag("muse-glimmer:30b-q4_K_M"),
            "muse-glimmer:30b-q4_K_M",
        )

    def test_accepts_explicitly_approved_namespaced_model(self):
        self.assertEqual(
            validate_model_tag("team/model:Q4_K_M", {"team/model:Q4_K_M"}),
            "team/model:Q4_K_M",
        )

    def test_rejects_unapproved_model_by_default(self):
        with self.assertRaises(ValidationError):
            validate_model_tag("team/model:Q4_K_M")

    def test_rejects_shell_metacharacters(self):
        for value in (
            "muse;rm -rf x",
            "muse$(whoami)",
            "muse`id`",
            "muse && echo bad",
            "../muse",
            "muse\nother",
        ):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                validate_model_tag(value)

    def test_rejects_empty_and_overlong(self):
        for value in ("", "a" * 129):
            with self.assertRaises(ValidationError):
                validate_model_tag(value)


if __name__ == "__main__":
    unittest.main()
