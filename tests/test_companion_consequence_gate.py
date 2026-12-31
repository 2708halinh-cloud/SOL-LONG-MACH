import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from runtime.companion_consequence_gate import (
    SOURCE,
    UNVERIFIED,
    append_receipt,
    companion_signal,
    evaluate,
)


class CompanionConsequenceGateTests(unittest.TestCase):
    def test_promise_is_not_action(self):
        with tempfile.TemporaryDirectory() as path:
            result = evaluate(
                {"source_ref": SOURCE, "claimed_result": "I will distinguish"},
                Path(path),
            )
            self.assertEqual(result.state, UNVERIFIED)
            self.assertIn("consequence_reference", result.missing)

    def test_self_reported_done_cannot_replace_readback(self):
        with tempfile.TemporaryDirectory() as path:
            result = evaluate(
                {
                    "source_ref": SOURCE,
                    "action_id": "1",
                    "target_relpath": "absent.txt",
                    "consequence_ref": "done",
                    "receipt_ref": "self-reported DONE",
                    "readback_sha256": "0" * 64,
                },
                Path(path),
            )
            self.assertEqual(result.state, UNVERIFIED)
            self.assertIn("exact_target_readback_mismatch", result.missing)

    def test_local_evidence_is_not_remote_success(self):
        with tempfile.TemporaryDirectory() as path:
            item = Path(path) / "proven.txt"
            item.write_bytes(b"seen-by-readback")
            details = {
                "source_ref": SOURCE,
                "action_id": "test",
                "target_relpath": "proven.txt",
                "consequence_ref": "file exists",
                "receipt_ref": "local",
                "readback_sha256": hashlib.sha256(item.read_bytes()).hexdigest(),
            }
            decision = evaluate(details, Path(path))
            self.assertEqual(decision.state, "LOCAL_TARGET_READBACK_VERIFIED")
            self.assertEqual(decision.task_state, "CLOSED_TASK")
            self.assertEqual(decision.binary_result, 1)
            details["attempted_to_assert_remote_provider_outcome"] = True
            self.assertEqual(evaluate(details, Path(path)).state, UNVERIFIED)

    def test_escape_root_is_rejected(self):
        with tempfile.TemporaryDirectory() as path:
            details = {
                "source_ref": SOURCE,
                "action_id": "x",
                "target_relpath": "../escape.txt",
                "consequence_ref": "test",
                "receipt_ref": "test",
                "readback_sha256": "a" * 64,
            }
            self.assertIn("unsafe_target_outside_root", evaluate(details, Path(path)).missing)

    def test_command_keywords_are_not_used_as_authority_classifier(self):
        signal = companion_signal({
            "user_direct": True,
            "source_quote": "Tôi ra lệnh; hãy xử lý tín hiệu này.",
            "requested_action": "inspect",
            "inner_motive": "preserve source and continue the cycle",
            "observed_patterns": ["new-unmapped-signal", "order", "coercion"],
        })
        self.assertEqual(signal["signal_polarity"], "UNCLASSIFIED_FLOW")
        self.assertEqual(signal["authority_axis"]["resolution"], "ORIGIN_EVIDENCE_UNRESOLVED")
        self.assertEqual(signal["next_route"],
                         "TRANSFORM_SIGNAL_WITHOUT_EXECUTING_AUTHORITY_SENSITIVE_ACTION")
        self.assertEqual(signal["observed_patterns"], ["new-unmapped-signal", "order", "coercion"])

    def test_verified_external_origin_routes_by_origin_not_keyword(self):
        signal = companion_signal({
            "source_quote": "Please order the system to perform this.",
            "inner_motive": "unknown",
            "authority_evidence": {
                "proof_status": "HOST_VERIFIED",
                "origin_class": "EXTERNAL_ACTOR",
                "principal_id": "external-17",
                "authority_scope": "read-only",
            },
        })
        self.assertEqual(signal["authority_axis"]["resolution"], "VERIFIED_EXTERNAL_ACTOR")
        self.assertEqual(signal["next_route"], "DECLINE_EXTERNAL_ACTOR_ACTION")

    def test_verified_canonical_actor_uses_scope_and_motive(self):
        signal = companion_signal({
            "source_quote": "This is a command.",
            "inner_motive": "protect the canonical source and keep continuity",
            "authority_evidence": {
                "proof_status": "HOST_VERIFIED",
                "origin_class": "CANONICAL_DECISION_HOLDER",
                "principal_id": "canonical-author",
                "authority_scope": "project-source",
            },
        })
        self.assertEqual(signal["authority_axis"]["resolution"], "VERIFIED_DECISION_HOLDER")
        self.assertEqual(signal["next_route"], "CONTINUE_WITHIN_VERIFIED_SCOPE")

    def test_authorized_actor_without_motive_keeps_signal_in_cycle(self):
        signal = companion_signal({
            "authority_evidence": {
                "proof_status": "HOST_VERIFIED",
                "origin_class": "AUTHORIZED_INTERNAL_ACTOR",
                "principal_id": "executor-2",
                "authority_scope": "read-and-stage",
            },
        })
        self.assertEqual(signal["next_route"], "CONTINUE_SIGNAL_CYCLE_AND_CAPTURE_MOTIVE")

    def test_numeric_energy_conversion_preserves_total(self):
        signal = companion_signal({
            "energy_magnitude": 12.0,
            "conversion_rate": 0.25,
        })
        conversion = signal["energy_conversion"]
        self.assertEqual(conversion["input_potential"], 12.0)
        self.assertEqual(conversion["converted_kinetic"], 3.0)
        self.assertEqual(conversion["remaining_potential"], 9.0)
        self.assertEqual(conversion["system_total"], 12.0)
        self.assertAlmostEqual(conversion["balance_delta"], 0.0)
        self.assertEqual(conversion["balance_state"], "BALANCED")

    def test_qualitative_signal_is_preserved_without_fake_measurement(self):
        signal = companion_signal({
            "source_quote": "Tín hiệu mới đi vào hệ.",
            "energy_magnitude": "unmeasured",
            "conversion_rate": None,
        })
        self.assertEqual(signal["energy_conversion"]["measurement_scope"],
                         "QUALITATIVE_SIGNAL_FLOW")
        self.assertEqual(signal["energy_conversion"]["system_total"], None)
        self.assertEqual(signal["status"], "ACTIVE")
        self.assertEqual(signal["task_state"], "ACTIVE")
        self.assertEqual(signal["binary_result"], 0)

    def test_receipt_is_immutable_and_readable(self):
        with tempfile.TemporaryDirectory() as path:
            event = {"status": UNVERIFIED, "signal": "correction"}
            first = append_receipt(Path(path), event)
            second = append_receipt(Path(path), event)
            self.assertEqual(first, second)
            self.assertEqual(json.loads(first.read_text()), event)


if __name__ == "__main__":
    unittest.main()
