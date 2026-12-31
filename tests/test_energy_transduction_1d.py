import unittest

from runtime.energy_transduction_1d import (
    INFORMATION_ACTIVATION,
    PHYSICAL_ENERGY,
    AuthorityGrant,
    Signal,
    TransductionError,
    TransductionState,
    complete_cycle,
    transduce_signal,
)


HASH = "a" * 64


def make_signal(**overrides):
    data = {
        "signal_id": "event-001",
        "source_ref": "journal://event-001",
        "payload_sha256": HASH,
        "actor_ref": "human://authorized-principal",
        "received_at": "2026-12-31T11:00:00+07:00",
        "activation": 0.8,
        "event_kind": "feedback",
        "action": "update",
        "target": "CONFIG_SOL/example.json",
        "authority": AuthorityGrant(
            principal_ref="human://authorized-principal",
            delegation_ref="delegation://repo-write",
            scopes=("update",),
            targets=("CONFIG_SOL/example.json",),
            verified=True,
        ),
        "energy_domain": INFORMATION_ACTIVATION,
    }
    data.update(overrides)
    return Signal(**data)


class EnergyTransductionTests(unittest.TestCase):
    def test_negative_feedback_is_retained_and_can_drive_action(self):
        # Sentiment is deliberately not a permission field.
        signal = make_signal(event_kind="negative_feedback")
        decision = transduce_signal(TransductionState(), signal)
        self.assertEqual(decision.status, "ACTION_CANDIDATE_READY")
        self.assertIsNotNone(decision.action_candidate)
        self.assertEqual(decision.event["payload_sha256"], HASH)

    def test_unverified_authority_retains_signal_without_action(self):
        grant = AuthorityGrant(
            principal_ref="external://unknown",
            delegation_ref="",
            scopes=("update",),
            targets=("CONFIG_SOL/example.json",),
            verified=False,
        )
        decision = transduce_signal(
            TransductionState(),
            make_signal(authority=grant),
        )
        self.assertEqual(
            decision.status, "AUTHORITY_PENDING_SIGNAL_RETAINED"
        )
        self.assertIsNone(decision.action_candidate)
        self.assertEqual(decision.state.phase, "AUTHORITY_PENDING")
        self.assertEqual(decision.state.version, 1)

    def test_scope_and_exact_target_must_both_match(self):
        grant = AuthorityGrant(
            principal_ref="human://authorized-principal",
            delegation_ref="delegation://read-only",
            scopes=("read",),
            targets=("CONFIG_SOL/other.json",),
            verified=True,
        )
        decision = transduce_signal(
            TransductionState(),
            make_signal(authority=grant),
        )
        self.assertIsNone(decision.action_candidate)
        self.assertEqual(
            decision.status, "AUTHORITY_PENDING_SIGNAL_RETAINED"
        )

    def test_backlog_is_not_discarded_when_capacity_is_full(self):
        state = TransductionState(
            accumulated=0.9, backlog=0.4, threshold=0.95, capacity=1.0
        )
        decision = transduce_signal(
            state,
            make_signal(activation=0.8, action=None, target=None, authority=None),
        )
        self.assertAlmostEqual(decision.state.accumulated, 1.0)
        self.assertAlmostEqual(decision.state.backlog, 1.1)
        self.assertEqual(decision.state.version, 1)

    def test_physical_energy_cannot_be_silently_mapped_to_activation(self):
        with self.assertRaisesRegex(
            TransductionError, "PHYSICAL_ENERGY_REQUIRES_SEPARATE_MEASURED_ROUTE"
        ):
            transduce_signal(
                TransductionState(),
                make_signal(energy_domain=PHYSICAL_ENERGY),
            )

    def test_cycle_closes_only_after_receipt_consequence_and_exact_readback(self):
        decision = transduce_signal(TransductionState(), make_signal())
        self.assertIsNotNone(decision.action_candidate)
        result = complete_cycle(
            decision,
            consequence_ref="consequence://verified",
            provider_receipt_ref="provider-receipt://123",
            exact_target_ref="CONFIG_SOL/example.json",
            expected_sha256=HASH,
            readback_sha256=HASH,
        )
        self.assertTrue(result.verified)
        self.assertEqual(result.state.phase, "RECOVERY")
        self.assertEqual(result.state.version, 2)

    def test_mismatched_target_or_hash_cannot_close_cycle(self):
        decision = transduce_signal(TransductionState(), make_signal())
        with self.assertRaisesRegex(TransductionError, "READBACK_TARGET_MISMATCH"):
            complete_cycle(
                decision,
                consequence_ref="consequence://verified",
                provider_receipt_ref="provider-receipt://123",
                exact_target_ref="CONFIG_SOL/not-the-target.json",
                expected_sha256=HASH,
                readback_sha256=HASH,
            )
        with self.assertRaisesRegex(TransductionError, "READBACK_SHA256_MISMATCH"):
            complete_cycle(
                decision,
                consequence_ref="consequence://verified",
                provider_receipt_ref="provider-receipt://123",
                exact_target_ref="CONFIG_SOL/example.json",
                expected_sha256=HASH,
                readback_sha256="b" * 64,
            )

    def test_threshold_without_requested_action_is_not_a_fake_completion(self):
        decision = transduce_signal(
            TransductionState(),
            make_signal(action=None, target=None, authority=None),
        )
        self.assertEqual(
            decision.status, "THRESHOLD_REACHED_NO_ACTION_REQUESTED"
        )
        self.assertIsNone(decision.action_candidate)


if __name__ == "__main__":
    unittest.main()
