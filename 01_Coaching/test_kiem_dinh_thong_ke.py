import unittest
from kiem_dinh_thong_ke import eta_squared, run_tests

class TestStatisticalValidation(unittest.TestCase):
    def test_eta_squared_is_bounded(self):
        value=eta_squared([[1,2,3],[2,3,4],[8,9,10]])
        self.assertGreaterEqual(value, 0.0)
        self.assertLessEqual(value, 1.0)
    def test_three_model_tests_and_bonferroni_pairs(self):
        rows=[]
        for model,base in (("DeepSeek",1),("GPT",2),("Gemini",8)):
            for i in range(5):
                rows.append({"model":model,"W_freq":base+i/10,"W_score":base*2+i/10})
        result=run_tests(rows)
        self.assertEqual(len(result["results"]["W_freq"]["pairwise_mann_whitney_bonferroni"]),3)
        self.assertEqual(set(result["models"]),{"DeepSeek","GPT","Gemini"})
    def test_rejects_not_exactly_three_models(self):
        with self.assertRaises(ValueError):
            run_tests([{"model":"GPT","W_freq":1,"W_score":1},{"model":"GPT","W_freq":2,"W_score":2}])

if __name__ == "__main__":
    unittest.main()
