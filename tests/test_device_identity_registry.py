import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / "CONFIG_SOL" / "DEVICE_IDENTITY_REGISTRY_CURRENT.json"
MODULE_PATH = ROOT / "runtime" / "continuity_state_guard.py"

import importlib.util
SPEC = importlib.util.spec_from_file_location("continuity_state_guard", MODULE_PATH)
GUARD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GUARD)


class DeviceIdentityRegistryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))

    def test_one_owner_and_one_home(self):
        r = self.registry
        self.assertEqual(r["authority_boundary"]["owner_count"], 1)
        self.assertEqual(r["authority_boundary"]["canonical_owner_id"], "OWNER_HOME_0001")
        self.assertEqual(r["home_anchor"]["logical_home_id"], "HOME_SOL_0001")
        self.assertEqual(r["home_anchor"]["owner_ref"], "OWNER_HOME_0001")

    def test_home_source_and_home_sol_are_one_logical_anchor(self):
        home = self.registry["home_anchor"]
        self.assertEqual(home["canonical_label"], "HOME_SOURCE")
        self.assertEqual(home["aliases"], ["HOME_SOL"])
        self.assertEqual(home["alias_relation"], "SAME_LOGICAL_HOME_ANCHOR")

    def test_exactly_three_distinct_physical_device_nodes(self):
        r = self.registry
        devices = r["devices"]
        ids = [item["device_node_id"] for item in devices]
        self.assertEqual(r["physical_device_count"], 3)
        self.assertEqual(len(devices), 3)
        self.assertEqual(len(set(ids)), 3)
        self.assertTrue(all(x["owner_ref"] == "OWNER_HOME_0001" for x in devices))

    def test_protocols_are_edges_not_devices(self):
        r = self.registry
        devices = {x["device_node_id"] for x in r["devices"]}
        edges = r["connection_protocols"]
        self.assertEqual({x["protocol"] for x in edges}, {"FTP", "USB", "ADB", "Bluetooth"})
        for edge in edges:
            self.assertNotIn("device_node_id", edge)
            self.assertNotIn("new_device_id", edge)
            if edge["from_device_id"] is not None:
                self.assertIn(edge["from_device_id"], devices)
            if edge["to_device_id"] is not None:
                self.assertIn(edge["to_device_id"], devices)

    def test_bluetooth_without_readback_stays_unbound(self):
        edge = next(x for x in self.registry["connection_protocols"] if x["protocol"] == "Bluetooth")
        self.assertIsNone(edge["from_device_id"])
        self.assertIsNone(edge["to_device_id"])
        self.assertEqual(edge["state"], "OPEN_NO_ENDPOINT_READBACK")

    def test_ftp_is_route_candidate_not_live_connection(self):
        edge = next(x for x in self.registry["connection_protocols"] if x["protocol"] == "FTP")
        self.assertEqual(edge["port_default_from_source_script"], 21)
        self.assertIn("NOT_EXECUTED", edge["state"])
        self.assertIn("NO_LIVE_READBACK", edge["state"])

    def test_adb_transport_id_is_session_scoped_not_physical_identity(self):
        device = next(x for x in self.registry["devices"] if x["device_node_id"] == "DEVICE_XIAOMI_12_001")
        transport = device["historical_adb_transport_id"]
        self.assertEqual(transport["value"], 1056285)
        self.assertEqual(transport["kind"], "session_transport_id_not_physical_identity")
        self.assertIsNone(device["stable_hardware_serial"])

    def test_epoch_delta_hash_matches_material(self):
        r = self.registry
        self.assertEqual(r["epoch_id"], "E04-20261228")
        self.assertEqual(r["parent_epoch_id"], "E03-20261228")
        self.assertEqual(
            GUARD.compute_delta_hash(r["source_digest_material"]),
            r["delta_hash"],
        )

    def test_source_home_and_device_runtime_are_read_only(self):
        boundary = self.registry["mutation_boundary"]
        self.assertFalse(boundary["HOME_SOURCE_bytes_modified"])
        self.assertFalse(boundary["original_device_runtime_modified"])
        self.assertFalse(boundary["credentials_or_cookies_written"])
        self.assertFalse(self.registry["home_anchor"]["content_readback_in_E04"])

    def test_open_identity_items_remain_open(self):
        r = self.registry
        self.assertEqual(r["authority_boundary"]["external_identity_sync"], "OPEN")
        self.assertIn("External owner account or biometric identity binding is OPEN.",
                      r["read_only_fact_vs_hypothesis"]["open_hypotheses_or_unverified_items"])
        self.assertIsNone(next(x for x in r["devices"] if x["device_node_id"] == "DEVICE_REDMI_NOTE14_PRO_5G_001")["stable_hardware_serial"])

    def test_derived_registry_section_hashes_match_exact_sections(self):
        r = self.registry
        sections = {
            "owner_and_home": {"authority_boundary": r["authority_boundary"], "home_anchor": r["home_anchor"]},
            "physical_devices": r["devices"],
            "protocol_edges": r["connection_protocols"],
            "identity_invariants": r["identity_invariants"],
            "open_items": r["read_only_fact_vs_hypothesis"]["open_hypotheses_or_unverified_items"],
        }
        stored = r["source_digest_material"]["derived_registry_section_sha256"]
        self.assertEqual(set(stored), set(sections))
        for name, value in sections.items():
            self.assertEqual(GUARD.compute_delta_hash(value), stored[name])

    def test_source_blob_provenance_is_explicit_and_home_bytes_not_claimed(self):
        r = self.registry
        blobs = r["source_lineage"]["source_blobs_git_blob_sha1"]
        self.assertEqual(blobs, r["source_digest_material"]["source_blobs_git_blob_sha1"])
        self.assertTrue(all(len(value) == 40 for value in blobs.values()))
        self.assertFalse(r["home_anchor"]["content_readback_in_E04"])
        self.assertFalse(r["source_digest_material"]["home_source_content_readback"])
        self.assertIn("not SHA-256", r["hash_semantics"]["source_blobs_git_blob_sha1"])

    def test_full_e04_validator_accepts_current_registry(self):
        result = GUARD.validate_e04_identity_registry(ROOT)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["physical_devices"], 3)
        self.assertEqual(result["protocol_edges"], 4)
        self.assertEqual(result["derived_sections_hash_checked"], 5)
        self.assertFalse(result["home_source_content_readback"])


if __name__ == "__main__":
    unittest.main()
