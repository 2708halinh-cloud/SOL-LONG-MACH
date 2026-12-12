import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from runtime.continuity_guard import Checkpoint, Edge, save_checkpoint
from ggdv_local_emitter import (emit_from_packet, verify_local_evidence,
                                _packet_with_checkpoint_facts)
from ggdv_response_gate import inspect_output


class LocalEmissionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve()
        self.provider = self.root / "provider.txt"
        self.target = self.root / "target.txt"
        self.provider.write_text("provider action receipt", encoding="utf-8")
        self.target.write_text("readback target bytes", encoding="utf-8")
        digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
        self.packet = {
            "type": "OP_RESULT",
            "input_open": True,
            "history_checked": True,
            "history_refs": ["local-test:historical-source"],
            "source_refs": ["local-test:authorized-source"],
            "executed": True,
            "provider_receipt_ref": str(self.provider),
            "target_readback_ref": str(self.target),
            "readback_matches_expected": True,
            "evidence_files": {
                "provider": {"path": str(self.provider), "sha256": digest(self.provider)},
                "target": {"path": str(self.target), "sha256": digest(self.target)}
            },
            "text": "readback target bytes"
        }
        self.completed_checkpoint = Checkpoint(
            objective_id="OBJ-EMITTER-TEST",
            source_marker="TEST_SOURCE",
            lineage_ref="TEST_LINEAGE",
            edges=[Edge(
                edge_id="E-DONE",
                target="local test target",
                action_kind="WRITE",
                provider_receipt={"receipt_id": "receipt-1"},
                observable_consequence={"changed": True},
                readback={"verified": True, "source": "local://target",
                          "sha256": hashlib.sha256(self.target.read_bytes()).hexdigest()},
                done=True,
            )],
        )
        self.open_callable_checkpoint = Checkpoint(
            objective_id="OBJ-OPEN-CALLABLE",
            source_marker="TEST_SOURCE",
            lineage_ref="TEST_LINEAGE",
            edges=[Edge(
                edge_id="E-NEXT", target="open repair",
                callable_now=True,
            )],
        )
        self.open_waiting_checkpoint = Checkpoint(
            objective_id="OBJ-OPEN-WAITING",
            source_marker="TEST_SOURCE",
            lineage_ref="TEST_LINEAGE",
            edges=[Edge(
                edge_id="E-DEPENDENCY", target="external dependency",
                user_input_required=True,
            )],
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_valid_file_bytes_allow_emission(self):
        emitted = []
        self.assertTrue(emit_from_packet(
            self.packet, self.root, emitted.append,
            checkpoint=self.completed_checkpoint,
        ))
        self.assertEqual(emitted, [self.packet["text"]])

    def test_generated_prose_cannot_replace_source_bytes(self):
        packet = dict(self.packet)
        packet["text"] = "Đã hoàn tất mọi công việc theo nhận định của mô hình"
        emitted = []
        self.assertFalse(emit_from_packet(
            packet, self.root, emitted.append,
            checkpoint=self.completed_checkpoint,
        ))
        self.assertEqual(emitted, [])

    def test_changed_target_bytes_suppress_emission(self):
        self.target.write_text("changed contents", encoding="utf-8")
        emitted = []
        self.assertFalse(emit_from_packet(
            self.packet, self.root, emitted.append,
            checkpoint=self.completed_checkpoint,
        ))
        self.assertEqual(emitted, [])

    def test_forged_receipt_string_is_not_proof(self):
        packet = dict(self.packet)
        packet.pop("evidence_files")
        self.assertFalse(verify_local_evidence(packet, self.root))
        self.assertFalse(emit_from_packet(
            packet, self.root, lambda _: None,
            checkpoint=self.completed_checkpoint,
        ))

    def test_ref_cannot_escape_authorized_root(self):
        external = self.root.parent / (self.root.name + "-external")
        external.write_text("outside", encoding="utf-8")
        try:
            packet = dict(self.packet)
            packet["provider_receipt_ref"] = str(external)
            packet["evidence_files"] = dict(self.packet["evidence_files"])
            packet["evidence_files"]["provider"] = {
                "path": str(external),
                "sha256": hashlib.sha256(external.read_bytes()).hexdigest()
            }
            self.assertFalse(verify_local_evidence(packet, self.root))
            self.assertFalse(emit_from_packet(
                packet, self.root, lambda _: None,
                checkpoint=self.completed_checkpoint,
            ))
        finally:
            external.unlink()

    def test_local_host_cli_requires_and_loads_checkpoint(self):
        packet_path = self.root / "response_packet.json"
        packet_path.write_text(json.dumps(self.packet, ensure_ascii=False), encoding="utf-8")
        checkpoint_path = self.root / "checkpoint.json"
        save_checkpoint(checkpoint_path, self.completed_checkpoint)
        cmd = [
            sys.executable, str(Path(__file__).with_name("ggdv_local_emitter.py")),
            "--packet", str(packet_path),
            "--receipts-root", str(self.root),
            "--checkpoint", str(checkpoint_path),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), self.packet["text"])
        self.target.write_text("different", encoding="utf-8")
        result = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")

    def test_dialogue_keeps_t003_without_file_receipts(self):
        packet = {"type": "DIALOGUE", "input_open": True, "text": "Đây là ý kiến cá nhân."}
        emitted = []
        grounded = _packet_with_checkpoint_facts(packet, self.completed_checkpoint)
        decision = inspect_output(grounded)
        self.assertTrue(decision.allow_output, decision.as_dict())
        self.assertTrue(emit_from_packet(
            packet, self.root, emitted.append,
            checkpoint=self.completed_checkpoint,
        ))
        self.assertEqual(emitted, [packet["text"]])

    def test_available_action_beats_forged_progress_state(self):
        packet = dict(self.packet)
        packet.update(
            type="OP_PROGRESS",
            operational_task_open=False,
            callable_action_available=False,
        )
        emitted = []
        self.assertFalse(emit_from_packet(
            packet, self.root, emitted.append,
            checkpoint=self.open_callable_checkpoint,
        ))
        self.assertEqual(emitted, [])

    def test_generic_dialogue_cannot_bypass_open_checkpoint(self):
        packet = {"type": "DIALOGUE", "input_open": True, "text": "Status report"}
        emitted = []
        self.assertFalse(emit_from_packet(
            packet, self.root, emitted.append,
            checkpoint=self.open_callable_checkpoint,
        ))
        self.assertEqual(emitted, [])

    def test_explicit_discussion_cannot_override_callable_action(self):
        packet = {
            "type": "DIALOGUE", "input_open": True, "text": "Let's discuss",
            "operational_task_open": False, "callable_action_available": False,
            "user_requested_discussion": True,
        }
        emitted = []
        self.assertFalse(emit_from_packet(
            packet, self.root, emitted.append,
            checkpoint=self.open_callable_checkpoint,
        ))
        self.assertEqual(emitted, [])

    def test_explicit_discussion_allowed_when_open_but_no_callable_action(self):
        packet = {
            "type": "DIALOGUE", "input_open": True, "text": "Let's discuss",
            "user_requested_discussion": True,
        }
        emitted = []
        grounded = _packet_with_checkpoint_facts(packet, self.open_waiting_checkpoint)
        decision = inspect_output(grounded)
        self.assertTrue(decision.allow_output, decision.as_dict())
        self.assertTrue(emit_from_packet(
            packet, self.root, emitted.append,
            checkpoint=self.open_waiting_checkpoint,
        ))
        self.assertEqual(emitted, [packet["text"]])

    def test_packet_cannot_fake_objective_consequence(self):
        packet = dict(self.packet)
        packet.update(
            operational_task_open=False,
            callable_action_available=False,
            objective_consequence_verified=True,
        )
        emitted = []
        self.assertFalse(emit_from_packet(
            packet, self.root, emitted.append,
            checkpoint=self.open_callable_checkpoint,
        ))
        self.assertEqual(emitted, [])

    def test_objective_id_mismatch_fails_closed(self):
        packet = dict(self.packet)
        packet["objective_id"] = "OTHER-OBJECTIVE"
        emitted = []
        self.assertFalse(emit_from_packet(
            packet, self.root, emitted.append,
            checkpoint=self.completed_checkpoint,
        ))
        self.assertEqual(emitted, [])

    def test_checkpoint_is_mandatory(self):
        with self.assertRaises(TypeError):
            emit_from_packet(self.packet, self.root, lambda _: None)


if __name__ == "__main__":
    unittest.main()
