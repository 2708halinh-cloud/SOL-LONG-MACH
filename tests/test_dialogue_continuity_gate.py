import unittest

from runtime.dialogue_continuity_gate import (
    decide_repeat_check,
    preserve_contextual_meaning,
)


class DialogueContinuityGateTests(unittest.TestCase):
    def test_first_check_is_allowed(self):
        self.assertTrue(decide_repeat_check(
            check_already_asked_in_episode=False,
            materially_new_direct_risk_signal=False,
        ).repeat_direct_check)

    def test_same_check_is_not_repeated_without_new_signal(self):
        decision = decide_repeat_check(
            check_already_asked_in_episode=True,
            materially_new_direct_risk_signal=False,
        )
        self.assertFalse(decision.repeat_direct_check)
        self.assertEqual(decision.reason, "ALREADY_ASKED_NO_MATERIAL_DELTA")

    def test_new_direct_signal_allows_fresh_check(self):
        self.assertTrue(decide_repeat_check(
            check_already_asked_in_episode=True,
            materially_new_direct_risk_signal=True,
        ).repeat_direct_check)

    def test_host_policy_requirement_takes_priority(self):
        self.assertTrue(decide_repeat_check(
            check_already_asked_in_episode=True,
            materially_new_direct_risk_signal=False,
            host_policy_requires_check=True,
        ).repeat_direct_check)

    def test_retrospective_clarification_is_not_forced_into_binary(self):
        self.assertEqual(
            preserve_contextual_meaning(
                user_clarified_retrospective=True,
                new_direct_risk_signal=False,
            ),
            "ADDRESS_RETROSPECTIVE_OR_EXISTENTIAL_MEANING",
        )


if __name__ == "__main__":
    unittest.main()
