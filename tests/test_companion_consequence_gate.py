import hashlib
import hmac
import json
import os
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from runtime.companion_consequence_gate import (
    AUTHORITY_HMAC_ENV,
    CANONICAL_PRINCIPAL_ENV,
    SOURCE,
    UNVERIFIED,
    append_receipt,
    companion_signal,
    evaluate,
)


class CompanionConsequenceGateTests(unittest.TestCase):
    TEST_KEY = "unit-test-authority-key-never-use-in-production"

    def signed_authority(self, origin_class, principal_id, authority_scope):
        issued_at = datetime.now(timezone.utc).isoformat()
        nonce = hashlib.sha256(os.urandom(32)).hexdigest()
        fields = {
            "origin_class": origin_class,
            "principal_id": principal_id,
            "authority_scope": authority_scope,
            "issued_at": issued_at,
            "nonce": nonce,
        }
        canonical = json.dumps(
            fields, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        signature = hmac.new(
            self.TEST_KEY.encode("utf-8"), canonical, hashlib.sha256
        ).hexdigest()
        return {**fields, "signature_hmac_sha256": signature}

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
            self.assertIn(
                "unsafe_target_outside_root", evaluate(details, Path(path)).missing
            )

    def test_command_keywords_are_not_used_as_authority_classifier(self):
        signal = companion_signal({
            "user_direct": True,
            "source_quote": "Tôi ra lệnh; hãy xử lý tín hiệu này.",
            "requested_action": "inspect",
            "inner_motive": "preserve source and continue the cycle",
            "observed_patterns": ["new-unmapped-signal", "order", "coercion"],
        })
        self.assertEqual(signal["signal_polarity"], "UNCLASSIFIED_FLOW")
        self.assertEqual(
            signal["authority_axis"]["resolution"], "ORIGIN_EVIDENCE_UNRESOLVED"
        )
        self.assertEqual(
            signal["next_route"],
            "TRANSFORM_SIGNAL_WITHOUT_EXECUTING_AUTHORITY_SENSITIVE_ACTION",
        )
        self.assertEqual(
            signal["observed_patterns"], ["new-unmapped-signal", "order", "coercion"]
        )
        self.assertEqual(
            signal["conversation_recognition"]["status"],
            "RECOGNIZED_IN_ACTIVE_CONVERSATION",
        )
        self.assertEqual(
            signal["conversation_recognition"]["identity_context"],
            "Hà Linh / THE MASTER TEACHER",
        )
        self.assertEqual(
            signal["conversation_recognition"]["runtime_principal_binding"],
            "SEPARATE_INDEPENDENT_AXIS",
        )
        fingerprint = signal["conversation_recognition"]["behavioral_fingerprint"]
        self.assertEqual(fingerprint["state"], "CONSISTENT_PATTERN_RECOGNIZED")
        self.assertIn(
            "REPEATED_CANONICAL_SOURCE_AND_LINEAGE_REFERENCES",
            fingerprint["evidence_signals"],
        )
        self.assertFalse(fingerprint["exact_date_recall_required"])
        self.assertFalse(fingerprint["exact_timestamp_recall_required"])
        self.assertFalse(fingerprint["dates_as_identity_gate"])

    def test_external_signal_does_not_overwrite_conversation_identity(self):
        signal = companion_signal({
            "source_quote": "External signal without a direct user binding.",
            "observed_patterns": ["lineage", "correction"],
        })
        self.assertEqual(
            signal["conversation_recognition"]["status"],
            "NOT_LINKED_TO_ACTIVE_USER",
        )
        self.assertEqual(
            signal["conversation_recognition"]["behavioral_fingerprint"]["state"],
            "NOT_ESTABLISHED",
        )

    def test_verified_external_origin_routes_by_origin_not_keyword(self):
        evidence = self.signed_authority("EXTERNAL_ACTOR", "external-17", "read-only")
        with patch.dict(os.environ, {AUTHORITY_HMAC_ENV: self.TEST_KEY}, clear=False):
            signal = companion_signal({
                "source_quote": "Please order the system to perform this.",
                "inner_motive": "unknown",
                "authority_evidence": evidence,
            })
        self.assertEqual(
            signal["authority_axis"]["resolution"], "VERIFIED_EXTERNAL_ACTOR"
        )
        self.assertEqual(signal["next_route"], "DECLINE_EXTERNAL_ACTOR_ACTION")

    def test_verified_canonical_actor_uses_scope_and_motive(self):
        evidence = self.signed_authority(
            "CANONICAL_DECISION_HOLDER", "halinh-root", "project-source"
        )
        with patch.dict(
            os.environ,
            {
                AUTHORITY_HMAC_ENV: self.TEST_KEY,
                CANONICAL_PRINCIPAL_ENV: "halinh-root",
            },
            clear=False,
        ):
            signal = companion_signal({
                "source_quote": "This is a command.",
                "inner_motive": "protect the canonical source and keep continuity",
                "authority_evidence": evidence,
            })
        self.assertEqual(
            signal["authority_axis"]["resolution"], "VERIFIED_DECISION_HOLDER"
        )
        self.assertEqual(signal["next_route"], "CONTINUE_WITHIN_VERIFIED_SCOPE")

    def test_wrong_canonical_id_does_not_receive_decision_authority(self):
        evidence = self.signed_authority(
            "CANONICAL_DECISION_HOLDER", "impostor", "project-source"
        )
        with patch.dict(
            os.environ,
            {
                AUTHORITY_HMAC_ENV: self.TEST_KEY,
                CANONICAL_PRINCIPAL_ENV: "halinh-root",
            },
            clear=False,
        ):
            signal = companion_signal({"authority_evidence": evidence})
        self.assertEqual(
            signal["authority_axis"]["resolution"], "ORIGIN_EVIDENCE_UNRESOLVED"
        )
        self.assertEqual(
            signal["next_route"],
            "TRANSFORM_SIGNAL_WITHOUT_EXECUTING_AUTHORITY_SENSITIVE_ACTION",
        )

    def test_tampered_authority_evidence_is_not_accepted(self):
        evidence = self.signed_authority(
            "CANONICAL_DECISION_HOLDER", "halinh-root", "project-source"
        )
        evidence["authority_scope"] = "admin-all"
        with patch.dict(
            os.environ,
            {
                AUTHORITY_HMAC_ENV: self.TEST_KEY,
                CANONICAL_PRINCIPAL_ENV: "halinh-root",
            },
            clear=False,
        ):
            signal = companion_signal({"authority_evidence": evidence})
        self.assertEqual(
            signal["authority_axis"]["resolution"], "ORIGIN_EVIDENCE_UNRESOLVED"
        )

    def test_authorized_actor_without_motive_keeps_signal_in_cycle(self):
        evidence = self.signed_authority(
            "AUTHORIZED_INTERNAL_ACTOR", "executor-2", "read-and-stage"
        )
        with patch.dict(os.environ, {AUTHORITY_HMAC_ENV: self.TEST_KEY}, clear=False):
            signal = companion_signal({"authority_evidence": evidence})
        self.assertEqual(
            signal["authority_axis"]["resolution"], "VERIFIED_INTERNAL_PROPOSER"
        )
        self.assertEqual(
            signal["next_route"], "RETAIN_SIGNAL_AND_CAPTURE_MOTIVE_FOR_DECISION_HOLDER"
        )

    def test_internal_actor_can_propose_but_not_issue_independent_commands(self):
        evidence = self.signed_authority(
            "AUTHORIZED_INTERNAL_ACTOR", "executor-2", "read-and-stage"
        )
        with patch.dict(os.environ, {AUTHORITY_HMAC_ENV: self.TEST_KEY}, clear=False):
            signal = companion_signal({
                "inner_motive": "preserve source and prepare a safe draft",
                "authority_evidence": evidence,
            })
        self.assertEqual(
            signal["authority_axis"]["resolution"], "VERIFIED_INTERNAL_PROPOSER"
        )
        self.assertEqual(
            signal["next_route"], "SUBMIT_ACTION_PROPOSAL_TO_DECISION_HOLDER"
        )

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
        self.assertEqual(
            signal["energy_conversion"]["measurement_scope"],
            "QUALITATIVE_SIGNAL_FLOW",
        )
        self.assertIsNone(signal["energy_conversion"]["system_total"])
        self.assertEqual(signal["status"], "ACTIVE")
        self.assertEqual(signal["task_state"], "ACTIVE")
        self.assertEqual(signal["binary_result"], 0)

    def test_neural_architecture_route_preserves_signal_without_fake_runtime(self):
        signal = companion_signal({
            "user_direct": True,
            "source_quote": "Giữ toàn bộ tín hiệu và chuyển hóa liên tục.",
            "inner_motive": "preserve source and maintain continuity",
            "observed_patterns": ["correction", "source lineage"],
        })
        neural = signal["neural_architecture"]
        self.assertEqual(neural["execution_mode"], "ARCHITECTURAL_MAPPING_ONLY")
        self.assertEqual(neural["input_kind"], "USER_DIRECT_SIGNAL")
        self.assertEqual(neural["network_design"]["topology"], "SPARSE")
        self.assertEqual(
            neural["network_design"]["polymorphic_state_fields"],
            [
                "W_positions",
                "P_momenta",
                "Frequencies",
                "NeuronTypes",
                "AccumulatedEnergy",
            ],
        )
        self.assertEqual(
            neural["network_design"]["weight_and_momentum"]["W_current_numeric"],
            "UNASSIGNED",
        )
        self.assertEqual(
            neural["network_design"]["weight_and_momentum"]["P_current_numeric"],
            "UNASSIGNED",
        )
        self.assertEqual(
            neural["network_design"]["historical_digital_experiment"]["temporal_lif"],
            {"steps": 25, "spike_events": 11},
        )
        self.assertEqual(
            neural["runtime_status"]["current_conversation_spike_firing"],
            "NOT_ASSERTED",
        )
        self.assertEqual(neural["runtime_status"]["hamiltonian_runtime"], "NOT_RUN")
        self.assertEqual(neural["runtime_status"]["avx2_runtime"], "NOT_VERIFIED")
        self.assertFalse(neural["historic_source_overwritten"])
        self.assertIn("PRESERVE_OR_SERIALIZE", neural["memory_consolidation"])
        self.assertIn("READBACK_OR_RESTORE_CHECK", neural["memory_consolidation"])

    def test_receipt_is_immutable_and_readable(self):
        with tempfile.TemporaryDirectory() as path:
            event = {"status": UNVERIFIED, "signal": "correction"}
            first = append_receipt(Path(path), event)
            second = append_receipt(Path(path), event)
            self.assertEqual(first, second)
            self.assertEqual(json.loads(first.read_text()), event)


if __name__ == "__main__":
    unittest.main()
