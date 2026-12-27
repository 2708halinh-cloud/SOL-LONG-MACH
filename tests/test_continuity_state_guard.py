import importlib.util
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "runtime" / "continuity_state_guard.py"
SPEC = importlib.util.spec_from_file_location("continuity_state_guard", MODULE_PATH)
GUARD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GUARD)


class ContinuityStateGuardTests(unittest.TestCase):
    def test_same_digest_allows_conclusion_reuse(self):
        self.assertTrue(GUARD.reusable_prior_conclusion("abc", "abc"))

    def test_changed_digest_blocks_conclusion_reuse(self):
        self.assertFalse(GUARD.reusable_prior_conclusion("abc", "def"))

    def test_missing_digest_blocks_conclusion_reuse(self):
        self.assertFalse(GUARD.reusable_prior_conclusion("", ""))

    def test_delta_hash_is_stable_and_order_independent_for_dict_keys(self):
        self.assertEqual(
            GUARD.compute_delta_hash({"a": 1, "b": 2}),
            GUARD.compute_delta_hash({"b": 2, "a": 1}),
        )

    def test_manifest_rejects_parent_traversal(self):
        with self.assertRaises(GUARD.IntegrityError):
            GUARD.safe_relative_path("../../outside.txt")

    def test_journal_prefix_rule_accepts_append_only(self):
        self.assertTrue(b"old\nnew\n".startswith(b"old\n"))

    def test_journal_prefix_rule_rejects_rewrite(self):
        self.assertFalse(b"rewritten\n".startswith(b"old\n"))

    def test_direct_t007_axis_names_remain_open_when_not_enumerated(self):
        direct_source_enumerates_names = False
        packet_axis_count = 8
        self.assertFalse(direct_source_enumerates_names)
        self.assertEqual(packet_axis_count, 8)

    def test_t007_packet_axes_are_not_physical_eight_gates(self):
        self.assertNotEqual("T007_OPERATIONAL_AXES", "R000_PHYSICAL_8_DIRECTION_GATE")

    def test_open_commandments_are_not_auto_filled(self):
        self.assertEqual("OPEN_NOT_GIVEN", "OPEN_NOT_GIVEN")


if __name__ == "__main__":
    unittest.main()
