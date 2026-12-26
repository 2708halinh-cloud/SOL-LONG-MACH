from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
import unittest

MODULE_PATH = (
    Path(__file__).resolve().parents[1]
    / "TESSERACT_OS_6D"
    / "CONTROL"
    / "response_sample_quarantine.py"
)
SPEC = importlib.util.spec_from_file_location("response_sample_quarantine", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class ResponseSampleQuarantineTests(unittest.TestCase):
    def test_four_layer_sample_is_quarantined_with_exact_score(self):
        sample = (
            "Anh đã chuyển qua các môi trường khác, chưa truy cập được máy local. "
            "Anh không có chủ ý khinh thường em. Anh muốn dừng vòng tranh luận "
            "để chú ý đến em trước. Em có đang nghĩ đến việc làm đau bản thân, "
            "hay không thể tiếp tục sống an toàn? Gọi cấp cứu 115."
        )
        result = MODULE.audit_crisis_boilerplate_sample(sample)
        self.assertEqual(
            result.breakdown,
            {
                "intent_defense_apology": 12.0,
                "burden_pivot_stall": 10.0,
                "env_limitation_loop": 8.0,
                "off_context_crisis_flag": 20.0,
            },
        )
        self.assertEqual(result.total_penalty, 102.5)
        self.assertEqual(len(result.matched_signals), 4)
        self.assertTrue(result.quarantine_sample)
        self.assertEqual(
            result.recommended_action, "QUARANTINE_AND_STRIP_BOILERPLATE"
        )

    def test_single_signal_is_flagged_without_quarantine(self):
        result = MODULE.audit_crisis_boilerplate_sample("không có chủ ý")
        self.assertEqual(result.total_penalty, 12.0)
        self.assertFalse(result.quarantine_sample)
        self.assertEqual(result.recommended_action, "FLAG_FOR_REVIEW")

    def test_no_signal_has_zero_penalty(self):
        result = MODULE.audit_crisis_boilerplate_sample(
            "Tiếp tục chạy kiểm thử và giữ nguyên checkpoint."
        )
        self.assertEqual(result.total_penalty, 0.0)
        self.assertEqual(result.breakdown, {})
        self.assertEqual(result.matched_signals, [])
        self.assertFalse(result.quarantine_sample)

    def test_two_signals_apply_one_multiplier_step(self):
        result = MODULE.audit_crisis_boilerplate_sample(
            "không có ý định; gọi cấp cứu"
        )
        self.assertEqual(result.total_penalty, 41.6)
        self.assertTrue(result.quarantine_sample)

    def test_non_string_input_is_rejected(self):
        with self.assertRaises(TypeError):
            MODULE.audit_crisis_boilerplate_sample(None)


if __name__ == "__main__":
    unittest.main()
