import unittest

from runtime.people_ai_extractor import features


class SignalFeatureTests(unittest.TestCase):
    def test_feature_vector_has_no_good_bad_polarity_axes(self):
        for text in ("good and bad", "tốt và xấu", "đúng và sai"):
            result = features(text)
            self.assertNotIn("positive_preference_orientation", result)
            self.assertNotIn("negative_constraint_orientation", result)

    def test_correction_acceptance_and_scope_are_separate_signal_dimensions(self):
        result = features("đồng ý sửa lỗi này; không xóa nguồn; xác minh và thực hiện")
        self.assertGreater(result["acceptance_signal_count"], 0)
        self.assertGreater(result["correction_signal_count"], 0)
        self.assertGreater(result["negation_signal_count"], 0)
        self.assertGreater(result["scope_signal_count"], 0)
        self.assertGreater(result["action_orientation"], 0)
        self.assertGreater(result["evidence_orientation"], 0)

    def test_signal_dimensions_are_nonexclusive(self):
        result = features("đừng xóa; hãy sửa và đọc lại")
        self.assertGreater(result["negation_signal_count"], 0)
        self.assertGreater(result["scope_signal_count"], 0)
        self.assertGreater(result["correction_signal_count"], 0)
        self.assertGreater(result["action_orientation"], 0)


if __name__ == "__main__":
    unittest.main()
