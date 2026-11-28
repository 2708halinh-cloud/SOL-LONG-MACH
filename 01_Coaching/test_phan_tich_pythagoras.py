import unittest
from phan_tich_pythagoras import clean_text, calculate_weights, pythagorean_counts

class TestPythagoras(unittest.TestCase):
    def test_vietnamese_diacritics_and_d(self):
        self.assertEqual(clean_text("Đặng, đường!"), "DANGDUONG")
    def test_remove_digits_urls_markdown_and_code(self):
        self.assertEqual(clean_text("A1 **B** https://example.test ```py\nC\n```"), "AB")
    def test_only_latin_a_to_z(self):
        self.assertEqual(clean_text("AΩБ中Z"), "AZ")
    def test_pythagorean_map(self):
        result=pythagorean_counts("AJB")
        self.assertEqual(result["1"], 2)
        self.assertEqual(result["2"], 1)
    def test_requested_weight_formula(self):
        result=calculate_weights("ABCDEFGH")
        self.assertEqual(result["count_A_T"], 8)
        self.assertEqual(result["count_G_X"], 2)
        self.assertEqual(result["W_freq"], 4.0)
    def test_zero_denominator_is_null(self):
        result=calculate_weights("ABCDEF")
        self.assertIsNone(result["W_freq"])
        self.assertIsNone(result["W_score"])

if __name__ == "__main__":
    unittest.main()
