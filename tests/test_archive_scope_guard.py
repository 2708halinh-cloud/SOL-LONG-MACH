import unittest

from runtime.archive_scope_guard import REQUIRED_SCOPE, evaluate_scope


class ArchiveScopeGuardTests(unittest.TestCase):
    def test_five_key_pass_does_not_complete_the_whole_archive(self):
        manifest = {
            "component_verification": {
                "five_keys_unwrap_aes_zstd_and_json_hash": "PASS"
            },
            "completion_scope": {
                "all_keys_and_payload_independently_verified": True
            },
        }
        result = evaluate_scope(manifest)
        self.assertFalse(result["overall_completion_allowed"])
        self.assertIn("all_repository_file_contents", result["missing_dimensions"])
        self.assertIn("all_live_tool_argument_schemas", result["missing_dimensions"])
        self.assertTrue(result["component_verification_is_not_overall_completion"])

    def test_missing_scope_fails_closed_and_returns_next_actions(self):
        result = evaluate_scope({})
        self.assertFalse(result["overall_completion_allowed"])
        self.assertEqual(result["missing_dimensions"], list(REQUIRED_SCOPE))
        self.assertEqual(set(result["next_actions"]), set(REQUIRED_SCOPE))

    def test_false_scope_dimension_cannot_be_promoted_by_summary_text(self):
        result = evaluate_scope({
            "summary": "Everything completed successfully",
            "completion_scope": {
                key: True for key in REQUIRED_SCOPE
            } | {"all_repository_file_contents": False},
        })
        self.assertFalse(result["overall_completion_allowed"])
        self.assertIn("all_repository_file_contents", result["missing_dimensions"])

    def test_all_dimensions_require_explicit_true(self):
        result = evaluate_scope({
            "completion_scope": {key: True for key in REQUIRED_SCOPE}
        })
        self.assertTrue(result["overall_completion_allowed"])
        self.assertEqual(result["missing_dimensions"], [])
        self.assertEqual(result["next_actions"], {})


if __name__ == "__main__":
    unittest.main()
