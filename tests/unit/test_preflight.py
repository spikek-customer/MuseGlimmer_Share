import unittest

from preflight import (
    Compatibility,
    estimate_required_bytes,
    evaluate_hardware,
    is_supported_python,
)


class PreflightTests(unittest.TestCase):
    """FR-PRE-001..006 / NFR-PER-004."""

    def test_python_support_is_exact(self):
        self.assertTrue(is_supported_python((3, 11, 9)))
        self.assertTrue(is_supported_python((3, 12, 4)))
        self.assertFalse(is_supported_python((3, 10, 14)))
        self.assertFalse(is_supported_python((3, 13, 0)))

    def test_16_gib_is_not_recommended_for_30b(self):
        result = evaluate_hardware(memory_bytes=16 * 1024**3, free_bytes=100 * 1024**3)
        self.assertEqual(result.compatibility, Compatibility.LIMITED)
        self.assertIn("30B", result.message)

    def test_unknown_memory_is_reported_as_unknown_not_as_small(self):
        result = evaluate_hardware(memory_bytes=0, free_bytes=100 * 1024**3)
        self.assertEqual(result.compatibility, Compatibility.LIMITED)
        self.assertIn("検出できません", result.message)

    def test_32_gib_and_enough_disk_is_recommended(self):
        result = evaluate_hardware(memory_bytes=32 * 1024**3, free_bytes=80 * 1024**3)
        self.assertEqual(result.compatibility, Compatibility.RECOMMENDED)

    def test_low_disk_is_unsupported(self):
        result = evaluate_hardware(memory_bytes=32 * 1024**3, free_bytes=10 * 1024**3)
        self.assertEqual(result.compatibility, Compatibility.UNSUPPORTED)

    def test_estimate_has_component_breakdown(self):
        estimate = estimate_required_bytes()
        self.assertGreater(estimate.total, 0)
        self.assertEqual(estimate.total, sum(estimate.components.values()))
        for name in ("model", "python", "rag", "working_space"):
            self.assertIn(name, estimate.components)


if __name__ == "__main__":
    unittest.main()
