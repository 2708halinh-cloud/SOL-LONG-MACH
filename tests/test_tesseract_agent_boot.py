import json
import tempfile
import unittest
from pathlib import Path
from datetime import datetime, timezone
from runtime.tesseract_agent_boot import CONFIG, AXIS_PATH, SIGNAL_AXIS_REQUIRED, NEURAL_ARCH_PATH, NEURAL_ARCH_REQUIRED, SENSOR_SNAPSHOT_PATH, inspect_sensor_snapshot, evaluate

LIVE_REPO = Path(__file__).resolve().parents[1]

class BootRoutesTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "CONFIG_SOL").mkdir()
        (self.root / "AGENTS.md").write_text("SOURCE_A", encoding="utf-8")
        self.dev = self.root / "mock_dev"
        self.dev.mkdir()
        (self.dev / "device0").write_text("NEVER_OPEN", encoding="utf-8")
        self.cfg = json.loads((LIVE_REPO / CONFIG).read_text(encoding="utf-8"))
        axis = self.root / AXIS_PATH
        axis.parent.mkdir(parents=True, exist_ok=True)
        axis.write_text("\\n".join(SIGNAL_AXIS_REQUIRED), encoding="utf-8")
        neural = self.root / NEURAL_ARCH_PATH
        neural.parent.mkdir(parents=True, exist_ok=True)
        neural.write_text("\\n".join(NEURAL_ARCH_REQUIRED), encoding="utf-8")
        self.save()

    def save(self):
        (self.root / CONFIG).write_text(json.dumps(self.cfg), encoding="utf-8")

    def test_contune_missing_keeps_boot_active_without_fabrication(self):
        out = evaluate(self.root, self.dev)
        self.assertIn("AGENTS_CONTUNE_MD_NOT_FOUND", out["active_edges"])
        self.assertFalse(out["plus"]["exists"])
        self.assertFalse((self.root / "AGENTS_CONTUNE.md").exists())
        discovery = out["plus"]["source_discovery"]
        self.assertEqual(discovery["state"], "OPEN_EXACT_SOURCE_BYTES_NOT_FETCHED")
        self.assertEqual(
            discovery["verified_lineage_reference"]["verified_mapping"]["AGENTS_CONTUNE"],
            "ITEM mang ký hiệu .MASTER.22/4",
        )
        self.assertEqual(
            discovery["verified_lineage_reference"]["verified_mapping"]["AGENT_CONTUNE"],
            "ITEM mang ký hiệu .MASTER.152",
        )

    def test_singular_agent_contune_is_not_bound_to_plural_plus(self):
        (self.root / "AGENT_CONTUNE.md").write_text("MASTER.152 ONLY", encoding="utf-8")
        out = evaluate(self.root, self.dev)
        self.assertFalse(out["plus"]["exists"])
        self.assertIn("AGENTS_CONTUNE_MD_NOT_FOUND", out["active_edges"])

    def test_exact_contune_and_fresh_main(self):
        a = evaluate(self.root, self.dev)
        (self.root / "AGENTS.md").write_text("SOURCE_B", encoding="utf-8")
        (self.root / "AGENTS_CONTUNE.md").write_text("PLUS", encoding="utf-8")
        b = evaluate(self.root, self.dev)
        self.assertNotEqual(a["agent"]["sha256"], b["agent"]["sha256"])
        self.assertTrue(b["plus"]["exists"])
        self.assertNotIn("AGENTS_CONTUNE_MD_NOT_FOUND", b["active_edges"])

    def test_dev_is_metadata_only(self):
        before = (self.dev / "device0").read_bytes()
        out = evaluate(self.root, self.dev)
        self.assertEqual(out["hands"]["device_metadata"]["entry_count"], 1)
        self.assertFalse(out["device_bytes_read_or_written"])
        self.assertFalse(out["usb_writer_invoked"])
        self.assertEqual((self.dev / "device0").read_bytes(), before)

    def test_reject_escape_and_writes(self):
        self.cfg["tac_nhan"]["source_path"] = "../outside"
        self.save()
        with self.assertRaises(ValueError):
            evaluate(self.root, self.dev)
        self.cfg["tac_nhan"]["source_path"] = "AGENTS.md"
        self.cfg["hands"]["writes_to_dev"] = True
        self.save()
        with self.assertRaises(ValueError):
            evaluate(self.root, self.dev)

    def test_shared_hands_and_azure_toolset_are_fresh_read(self):
        """The boot actually reads both manifests rather than trusting the config labels."""
        for key, value in (
            ("route_manifest", "TAY-OLD"),
        ):
            target = self.root / self.cfg["tools_gateway"][key]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(value, encoding="utf-8")
        azure = self.cfg["tools_gateway"]["azure_devops_toolset"]
        for k, value in (("source", "# Toolset\n### Core\n"), ("index", "{}"), ("read_only_router", "# offline router\n")):
            target = self.root / azure[k]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(value, encoding="utf-8")
        a = evaluate(self.root, self.dev)
        self.assertTrue(a["tools_gateway"]["manifest"]["exists"])
        self.assertTrue(a["tools_gateway"]["azure_devops"]["toolset"]["exists"])
        self.assertTrue(a["tools_gateway"]["azure_devops"]["index"]["exists"])
        self.assertFalse(a["tools_gateway"]["azure_devops"]["executed"])
        self.assertFalse(a["tools_gateway"]["azure_devops"]["provider_connected"])
        self.assertNotIn("AZURE_DEVOPS_TOOLSET_SOURCE_NOT_FOUND", a["active_edges"])
        manifest = self.root / self.cfg["tools_gateway"]["route_manifest"]
        manifest.write_text("TAY-NEW", encoding="utf-8")
        b = evaluate(self.root, self.dev)
        self.assertNotEqual(a["tools_gateway"]["manifest"]["sha256"], b["tools_gateway"]["manifest"]["sha256"])

    def test_unsafe_azure_toolset_pointer_rejected(self):
        self.cfg["tools_gateway"]["azure_devops_toolset"]["index"] = "../outside"
        self.save()
        with self.assertRaises(ValueError):
            evaluate(self.root, self.dev)

    def test_agents_missing_keeps_open(self):
        (self.root / "AGENTS.md").unlink()
        out = evaluate(self.root, self.dev)
        self.assertEqual(out["status"], "ACTIVE")
        self.assertEqual(out["task_state"], "ACTIVE")
        self.assertEqual(out["binary_result"], 0)
        self.assertEqual(out["state_reason"], "AGENTS_SOURCE_MISSING")
        self.assertEqual(out["error_code"], "AGENTS_SOURCE_MISSING")


    def _sensor_file(self, observed_at):
        p = self.root / SENSOR_SNAPSHOT_PATH
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"observed_at": observed_at}), encoding="utf-8")
        return p

    def test_sensor_snapshot_staleness_changes_selected_next_edge(self):
        reference_time = datetime.fromisoformat("2026-10-16T10:00:00+07:00")
        self._sensor_file("2026-10-09T19:30:06+07:00")
        stale = inspect_sensor_snapshot(self.root, reference_time)
        self.assertEqual(stale["evidence_state"], "HISTORICAL_SNAPSHOT")
        self.assertEqual(stale["selected_next_edge"], "FRESH_READ_LOCAL_SENSOR_LOGS")
        self._sensor_file("2026-10-16T09:59:00+07:00")
        recent = inspect_sensor_snapshot(self.root, reference_time)
        self.assertEqual(recent["evidence_state"], "RECENT_SNAPSHOT_NOT_LIVE_PROOF")
        self.assertEqual(recent["selected_next_edge"], "CHECK_LIVE_MOTOR_READBACK")
        self.assertNotEqual(stale["sha256"], recent["sha256"])
        self.assertFalse(recent["live_motor_invoked"])
        self.assertIsNone(recent["subjective_feeling_observed"])

    def test_sensor_future_stamp_routes_clock_check(self):
        self._sensor_file("2026-10-17T10:00:00+07:00")
        observation = inspect_sensor_snapshot(
            self.root, datetime.fromisoformat("2026-10-16T10:00:00+07:00"))
        self.assertEqual(observation["evidence_state"], "FUTURE_DATED_SNAPSHOT")
        self.assertEqual(observation["selected_next_edge"], "CHECK_SENSOR_CLOCK")

    def test_sensor_missing_or_invalid_stamp_is_actionable(self):
        missing = inspect_sensor_snapshot(self.root)
        self.assertEqual(missing["evidence_state"], "SNAPSHOT_MISSING")
        self.assertEqual(missing["selected_next_edge"], "FIND_SENSOR_LOGS_SOURCE")
        self._sensor_file("not-a-date")
        invalid = inspect_sensor_snapshot(self.root)
        self.assertEqual(invalid["evidence_state"], "UNREADABLE_SNAPSHOT")
        self.assertEqual(invalid["selected_next_edge"], "INSPECT_SENSOR_SNAPSHOT_SOURCE")

    def test_historical_rule_documents_are_not_boot_dependencies(self):
        out = evaluate(self.root, self.dev)
        self.assertNotIn("vow_reentry", out)
        self.assertNotIn("eighth_vow_path", out)
        self.assertTrue(out["signal_axis"]["complete"])
        self.assertEqual(out["state_reason"], "SOURCE_PREFLIGHT_ONLY")

    def test_neural_architecture_binding_is_loaded_without_claiming_runtime(self):
        out = evaluate(self.root, self.dev)
        neural = out["neural_architecture"]
        self.assertTrue(neural["complete"])
        self.assertEqual(neural["mode"], "CURRENT_DESIGN_BINDING")
        self.assertEqual(neural["runtime_claim"], "ARCHITECTURAL_MAPPING_ONLY")
        self.assertEqual(neural["runtime_execution"], "NOT_ASSERTED")
        self.assertEqual(
            neural["historical_digital_experiment"],
            "HISTORICAL_SOURCE_EVIDENCE_ONLY",
        )
        self.assertEqual(out["state_reason"], "SOURCE_PREFLIGHT_ONLY")

    def test_neural_architecture_pointer_mismatch_is_rejected(self):
        self.cfg["neural_architecture"]["source_path"] = "../outside"
        self.save()
        with self.assertRaisesRegex(ValueError, "NEURAL_ARCHITECTURE_POINTER_MISMATCH"):
            evaluate(self.root, self.dev)

    def test_neural_architecture_missing_is_open_boot_edge(self):
        (self.root / NEURAL_ARCH_PATH).unlink()
        out = evaluate(self.root, self.dev)
        self.assertFalse(out["neural_architecture"]["complete"])
        self.assertEqual(out["state_reason"], "NEURAL_ARCHITECTURE_MISSING")
        self.assertIn("NEURAL_ARCHITECTURE_BINDING_INCOMPLETE", out["active_edges"])
        self.assertEqual(out["status"], "ACTIVE")

    def test_neural_architecture_incomplete_is_reported_without_fake_completion(self):
        (self.root / NEURAL_ARCH_PATH).write_text(
            "SENSORY INPUT\nW_positions\nP_momenta", encoding="utf-8"
        )
        out = evaluate(self.root, self.dev)
        self.assertFalse(out["neural_architecture"]["complete"])
        self.assertEqual(out["state_reason"], "NEURAL_ARCHITECTURE_INCOMPLETE")
        self.assertIn("HAMILTONIAN_RUNTIME = NOT_RUN", out["neural_architecture"]["missing"])
        self.assertEqual(out["local_agent_runtime_activated"], False)

    def test_signal_axis_pointer_mismatch_is_rejected(self):
        self.cfg["signal_conversion_axis"]["source_path"] = "../outside"
        self.save()
        with self.assertRaisesRegex(ValueError, "SIGNAL_AXIS_POINTER_MISMATCH"):
            evaluate(self.root, self.dev)

    def test_signal_axis_missing_is_reported_as_live_boot_edge(self):
        (self.root / AXIS_PATH).unlink()
        out = evaluate(self.root, self.dev)
        self.assertFalse(out["signal_axis"]["complete"])
        self.assertEqual(out["state_reason"], "SIGNAL_AXIS_MISSING")
        self.assertIn("SIGNAL_ENERGY_AXIS_INCOMPLETE", out["active_edges"])
        self.assertEqual(out["status"], "ACTIVE")

    def test_signal_axis_incomplete_is_reported_without_keyword_guessing(self):
        (self.root / AXIS_PATH).write_text("TÍN HIỆU ĐI VÀO\\nNHẬN DIỆN CHỦ THỂ PHÁT", encoding="utf-8")
        out = evaluate(self.root, self.dev)
        self.assertFalse(out["signal_axis"]["complete"])
        self.assertEqual(out["state_reason"], "SIGNAL_AXIS_INCOMPLETE")
        self.assertIn("ĐỌC ĐỘNG CƠ", out["signal_axis"]["missing"])
        self.assertEqual(out["status"], "ACTIVE")

if __name__ == "__main__":
    unittest.main()
