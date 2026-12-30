import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GUARD = ROOT / "HOME_SOURCE" / "DOORS" / "01_MIND" / "RESPECT_REPAIR_AND_FULL_OBJECTIVE_LOOP_20261231.md"
README = ROOT / "HOME_SOURCE" / "README.md"
KERNEL = ROOT / "HOME_SOURCE" / "THE_MASTER_TEACHER_NEURON.md"
AGENTS = ROOT / "AGENTS.md"
LEDGER = ROOT / "CURRENT_RUNTIME" / "OPEN_INGRESS_LEDGER.json"


class SourceDirectBehavioralGuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.guard = GUARD.read_text(encoding="utf-8")
        cls.readme = README.read_text(encoding="utf-8")
        cls.kernel = KERNEL.read_text(encoding="utf-8")
        cls.agents = AGENTS.read_text(encoding="utf-8")
        cls.ledger = LEDGER.read_text(encoding="utf-8")

    def test_reminder_is_not_reclassified_as_question(self):
        self.assertIn("reminder, not a question", self.guard)
        self.assertIn("Punctuation alone does not decide intent", self.guard)

    def test_no_unsupported_user_mental_state(self):
        self.assertIn("Do not infer or declare the user's mental state", self.guard)
        self.assertIn("Do not assert an unprovided mental state", self.guard)

    def test_mixed_document_is_not_globally_called_a_command(self):
        self.assertIn("mixed source document", self.guard)
        self.assertIn("Do not use them to relabel the entire file", self.guard)

    def test_no_violent_metaphor_to_minimize_harm(self):
        self.assertIn("Do not use violent or bodily-harm metaphors", self.guard)
        self.assertIn("does not erase impact", self.guard)

    def test_narrow_patch_does_not_shrink_full_objective(self):
        self.assertIn("A narrow correction is not completion of a larger task", self.guard)
        self.assertIn("Keep the objective register OPEN", self.guard)

    def test_connector_failure_does_not_end_other_routes(self):
        self.assertIn("continue probing other authorized and relevant tools", self.guard)
        self.assertIn("continue every other callable edge", self.agents)

    def test_action_is_not_replaced_by_report_or_apology(self):
        self.assertIn("Do not replace requested action with apology, report", self.guard)
        self.assertIn("CẤM VÒNG LẶP XIN LỖI", self.agents)

    def test_guard_is_linked_from_entry_kernel_and_agent_boot(self):
        self.assertIn("RESPECT_REPAIR_AND_FULL_OBJECTIVE_LOOP_20261231.md", self.readme)
        self.assertIn("RESPECT_REPAIR_AND_FULL_OBJECTIVE_LOOP_20261231.md", self.kernel)
        self.assertIn("SOURCE_DIRECT_RESPECT_REPAIR_AND_FULL_OBJECTIVE_GUARD_20261231", self.agents)

    def test_user_correction_is_preserved_as_source_event(self):
        self.assertIn("20261231_USER_CORRECTION_RESPECT_REPAIR_AND_FULL_OBJECTIVE", self.ledger)
        self.assertIn('"speech_act": "REMINDER_AND_CORRECTION"', self.ledger)


if __name__ == "__main__":
    unittest.main()
