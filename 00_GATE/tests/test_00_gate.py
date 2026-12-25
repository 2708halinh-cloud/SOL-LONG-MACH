from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
import sqlite3
import tempfile
import socket
from datetime import datetime, timedelta, timezone
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SOURCE_GATE = REPO_ROOT / "00_GATE" / "HOME_SOL" / "sol-cu-nho"


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError("module_not_loadable:" + str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


bootloader = load_module("home_sol_bootloader_test", SOURCE_GATE / "soc" / "bootloader.py")
spool_sink = load_module("home_sol_spool_sink_test", SOURCE_GATE / "soc" / "spool_sink.py")
recovery_gate = load_module("home_sol_recovery_gate_test", SOURCE_GATE / "soc" / "recovery_gate.py")
audit_gate = load_module("home_sol_audit_gate_test", SOURCE_GATE / "soc" / "audit_gate.py")


class GateRootCase(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="home-sol-00-gate-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "HOME_SOL" / "sol-cu-nho"
        self.root.mkdir(parents=True)
        shutil.copytree(SOURCE_GATE / "bios", self.root / "bios")
        shutil.copytree(SOURCE_GATE / "soc", self.root / "soc")

    def run_boot(self, mode="preflight", session_id=None, pid=None, instance="test-instance"):
        return bootloader.run_boot(
            root_arg=str(self.root),
            mode=mode,
            session_id=session_id,
            pid=pid if pid is not None else os.getpid(),
            instance_id=instance
        )


class BiosAndBootloaderTests(GateRootCase):
    def test_generate_ai_genome_is_deterministic_and_l2_normalized(self):
        first = bootloader.generate_ai_genome("SOL_CU_NHO", offset=2)
        second = bootloader.generate_ai_genome("SOL_CU_NHO", offset=2)
        self.assertEqual(first["genome_id"], "GEN_PYTH_SOL_CU_NHO")
        self.assertEqual(first["personality_vector_L2"], second["personality_vector_L2"])
        self.assertEqual(first["inference_metrics"], second["inference_metrics"])
        vector = first["personality_vector_L2"]
        norm = sum(value ** 2 for value in vector.values()) ** 0.5
        self.assertAlmostEqual(norm, 1.0, delta=0.0002)
        self.assertEqual(first["evidence"]["verification"], "PASS")
        self.assertEqual(len(first["evidence"]["bootloader_sha256"]), 64)

    def test_read_only_preflight_does_not_create_runtime_state(self):
        result = self.run_boot("preflight")
        self.assertEqual(result["status"], "READY")
        self.assertEqual(result["binary_result"], 1)
        self.assertEqual(result["agent_id"], "sol-cu-nho")
        self.assertEqual(result["bios"]["read_only"], True)
        self.assertEqual(result["personalization_bios"]["content_fetch_status"],
                         "POINTERS_VERIFIED_FETCH_RECEIPTS_REQUIRED")
        source_entries = result["personalization_bios"]["sources"]["sources"]
        self.assertGreater(len(source_entries), 0)
        refs = [item["source_ref"] for item in source_entries]
        self.assertTrue(all(isinstance(ref, str) and ref.strip() for ref in refs))
        self.assertEqual(len(refs), len(set(refs)))
        titles = {item["title"] for item in source_entries}
        self.assertTrue({
            "AGENTS.md", "Agents.adp", "152_ITEM_CURRENT.md",
            "ITEM_MERGE_COUNCIL.md"
        }.issubset(titles))
        seed_facts = result["personalization_bios"]["profile_seed"]["facts"]
        self.assertEqual(len(seed_facts), 8)
        self.assertIn("personal_context", {fact["category"] for fact in seed_facts})
        private_fact = next(fact for fact in seed_facts if fact["category"] == "personal_context")
        self.assertEqual(private_fact["sensitivity"], "private")
        self.assertEqual(private_fact["permission_scope"], "context_read_on_demand")
        self.assertFalse((self.root / "state").exists())

    def test_startup_then_new_session_reloads_one_state_and_renews_same_lease(self):
        first = self.run_boot("startup", pid=os.getpid(), instance="same-owner")
        self.assertEqual(first["status"], "READY")
        self.assertTrue((self.root / "state" / "lease.json").is_file())
        self.assertTrue((self.root / "state" / "last_good_snapshot.json").is_file())
        first_genome = first["genome"]
        self.assertEqual(first_genome["genome_id"], "GEN_PYTH_SOL_CU_NHO")
        self.assertEqual(first_genome["evidence"]["verification"], "PASS")
        self.assertEqual(
            json.loads((self.root / "state" / "last_good_snapshot.json").read_text(encoding="utf-8"))
            ["payload"]["genome"]["genome_id"],
            first_genome["genome_id"]
        )

        second = self.run_boot(
            "session", session_id="new-session-0001",
            pid=os.getpid(), instance="same-owner"
        )
        self.assertEqual(second["session"]["session_id"], "new-session-0001")
        self.assertTrue(second["session"]["reloaded_from_single_state_root"])
        lease = json.loads((self.root / "state" / "lease.json").read_text(encoding="utf-8"))
        self.assertEqual(lease["session_id"], "new-session-0001")
        self.assertEqual(lease["instance_id"], "same-owner")
        self.assertEqual(second["genome"]["genome_id"], first_genome["genome_id"])
        self.assertEqual(second["genome"]["personality_vector_L2"],
                         first_genome["personality_vector_L2"])
        self.assertEqual(second["genome"]["evidence"]["bootloader_sha256"],
                         first_genome["evidence"]["bootloader_sha256"])
        self.assertEqual(
            second["last_good_snapshot"]["payload"]["genome"]["genome_id"],
            "GEN_PYTH_SOL_CU_NHO"
        )

    def test_live_lease_blocks_a_second_instance(self):
        self.run_boot("startup", pid=os.getpid(), instance="first-instance")
        with self.assertRaisesRegex(RuntimeError, "LEASE_HELD_BY_ACTIVE_INSTANCE"):
            self.run_boot("startup", pid=os.getpid(), instance="second-instance")

    def test_heartbeat_renews_same_single_writer_lease(self):
        first = self.run_boot("startup", pid=os.getpid(), instance="same-instance")
        second = self.run_boot("heartbeat", pid=os.getpid(), instance="same-instance")
        self.assertEqual(first["lease"]["created_at"], second["lease"]["created_at"])
        self.assertEqual(second["lease"]["session_id"], first["lease"]["session_id"])
        self.assertGreaterEqual(
            datetime.fromisoformat(second["lease"]["expires_at"]),
            datetime.fromisoformat(first["lease"]["expires_at"])
        )

    def test_modified_bios_is_blocked_by_sha256(self):
        contract = self.root / "bios" / "boot_contract.toml"
        contract.write_text(contract.read_text(encoding="utf-8") + "\n# unauthorized edit\n", encoding="utf-8")
        with self.assertRaisesRegex(RuntimeError, "BIOS_HASH_MISMATCH:bios/boot_contract.toml"):
            self.run_boot("preflight")

    def test_corrupt_last_good_snapshot_requires_recovery_not_auto_copy(self):
        self.run_boot("startup", pid=os.getpid(), instance="same-owner")
        snapshot = self.root / "state" / "last_good_snapshot.json"
        value = json.loads(snapshot.read_text(encoding="utf-8"))
        value["payload"]["agent_id"] = "tampered"
        snapshot.write_text(json.dumps(value), encoding="utf-8")
        with self.assertRaisesRegex(RuntimeError, "LAST_GOOD_SNAPSHOT_HASH_MISMATCH:WINDOWS_RECOVERY_REQUIRED"):
            self.run_boot("session", session_id="new-session-0002", pid=os.getpid(), instance="same-owner")

    def test_snapshot_cursor_ahead_of_database_requires_windows_recovery(self):
        state = self.root / "state"
        state.mkdir()
        db_path = state / "memory.sqlite"
        db = sqlite3.connect(db_path)
        try:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute(
                "CREATE TABLE memory (id INTEGER PRIMARY KEY AUTOINCREMENT, agent TEXT NOT NULL, kind TEXT NOT NULL, text TEXT NOT NULL, meta TEXT NOT NULL, created_at TEXT NOT NULL, dedupe TEXT)"
            )
            db.commit()
        finally:
            db.close()
        bootloader.update_snapshot(
            state / "last_good_snapshot.json",
            contract_hash=bootloader.read_contract(self.root)[2],
            agent_id="sol-cu-nho",
            session_id="previous-session-0001",
            db_probe={
                "status":"PASS","last_memory_id":7,"last_event_id":"event-seven",
                "event_count":7,"profile_fact_count":0,
                "location_snapshot_count":0,"session_snapshot_count":1
            },
            spool_probe={"status":"NO_PENDING_QUEUE","queued":0,"committed":0}
        )
        with self.assertRaisesRegex(RuntimeError, "SNAPSHOT_CURSOR_AHEAD_OF_DATABASE:WINDOWS_RECOVERY_REQUIRED"):
            self.run_boot("preflight")

    def test_database_commits_after_snapshot_can_advance_cursor_forward(self):
        state = self.root / "state"
        state.mkdir()
        db_path = state / "memory.sqlite"
        db = sqlite3.connect(db_path)
        try:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute(
                "CREATE TABLE memory (id INTEGER PRIMARY KEY AUTOINCREMENT, agent TEXT NOT NULL, kind TEXT NOT NULL, text TEXT NOT NULL, meta TEXT NOT NULL, created_at TEXT NOT NULL, dedupe TEXT)"
            )
            db.execute("CREATE TABLE profile_facts(id INTEGER PRIMARY KEY)")
            db.execute("CREATE TABLE location_context(id INTEGER PRIMARY KEY)")
            db.execute("CREATE TABLE session_bootstraps(session_id TEXT PRIMARY KEY)")
            db.execute(
                "INSERT INTO memory(agent,kind,text,meta,created_at,dedupe) VALUES(?,?,?,?,?,?)",
                ("sol-cu-nho","event","one","{}","2026-12-25T00:00:00+00:00","event-one")
            )
            db.commit()
        finally:
            db.close()
        bootloader.update_snapshot(
            state / "last_good_snapshot.json",
            contract_hash=bootloader.read_contract(self.root)[2],
            agent_id="sol-cu-nho",
            session_id="previous-session-0001",
            db_probe={
                "status":"PASS","last_memory_id":0,"last_event_id":None,
                "event_count":0,"profile_fact_count":0,
                "location_snapshot_count":0,"session_snapshot_count":0
            },
            spool_probe={"status":"NO_PENDING_QUEUE","queued":0,"committed":0}
        )
        result = self.run_boot("checkpoint", pid=os.getpid(), instance="same-owner")
        cursor = result["last_good_snapshot"]["payload"]["event_cursor"]
        self.assertEqual(cursor["last_memory_id"], 1)
        self.assertEqual(cursor["last_event_id"], "event-one")


class SpoolSinkTests(GateRootCase):
    def test_spool_writer_requires_the_current_unexpired_owner_lease(self):
        lease_path = self.root / "state" / "lease.json"
        lease_path.parent.mkdir(parents=True, exist_ok=True)
        lease = {
            "pid": os.getpid(),
            "instance_id": "owner-one",
            "host": socket.gethostname(),
            "expires_at": (datetime.now(timezone.utc) + timedelta(seconds=60)).isoformat()
        }
        lease_path.write_text(json.dumps(lease), encoding="utf-8")
        self.assertEqual(
            spool_sink._assert_writer_lease(lease_path, os.getpid(), "owner-one")["instance_id"],
            "owner-one"
        )
        with self.assertRaisesRegex(RuntimeError, "SINGLE_WRITER_INSTANCE_MISMATCH"):
            spool_sink._assert_writer_lease(lease_path, os.getpid(), "owner-two")
        lease["expires_at"] = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
        lease_path.write_text(json.dumps(lease), encoding="utf-8")
        with self.assertRaisesRegex(RuntimeError, "SINGLE_WRITER_LEASE_EXPIRED"):
            spool_sink._assert_writer_lease(lease_path, os.getpid(), "owner-one")

    def setUp(self):
        super().setUp()
        state = self.root / "state"
        state.mkdir()
        self.db_path = state / "memory.sqlite"
        self.spool_path = state / "spool" / "pending.jsonl"
        self.lease_path = state / "lease.json"
        self.writer_pid = os.getpid()
        self.writer_instance = "same-owner"
        self.lease_path.write_text(json.dumps({
            "pid": self.writer_pid,
            "instance_id": self.writer_instance,
            "host": socket.gethostname(),
            "expires_at": (datetime.now(timezone.utc) + timedelta(seconds=120)).isoformat()
        }), encoding="utf-8")
        db = sqlite3.connect(self.db_path)
        try:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("PRAGMA synchronous=FULL")
            db.execute(
                "CREATE TABLE memory (id INTEGER PRIMARY KEY AUTOINCREMENT, agent TEXT NOT NULL, kind TEXT NOT NULL, text TEXT NOT NULL, meta TEXT NOT NULL, created_at TEXT NOT NULL, dedupe TEXT, UNIQUE(agent,dedupe))"
            )
            db.commit()
        finally:
            db.close()

    def test_append_fsync_commit_readback_then_compact(self):
        event = {
            "event_id": "evt-0001",
            "agent": "sol-cu-nho",
            "kind": "conversation_topic",
            "text": "source-backed topic",
            "meta": {"source_ref": "test:archive", "sensitivity": "personal"},
            "created_at": "2026-12-25T00:00:00+00:00"
        }
        append_receipt = spool_sink.append_event(
            spool_path=self.spool_path, db_path=self.db_path, event=event,
            lease_path=self.lease_path, owner_pid=self.writer_pid,
            instance_id=self.writer_instance
        )
        self.assertEqual(append_receipt["status"], "APPENDED_AND_FSYNCED")
        self.assertEqual(len(self.spool_path.read_text(encoding="utf-8").splitlines()), 1)

        flushed = spool_sink.flush_spool(
            spool_path=self.spool_path, db_path=self.db_path, agent="sol-cu-nho",
            lease_path=self.lease_path, owner_pid=self.writer_pid,
            instance_id=self.writer_instance
        )
        self.assertEqual(flushed["status"], "PASS")
        self.assertEqual(flushed["committed"], 1)
        self.assertEqual(self.spool_path.read_text(encoding="utf-8"), "")

        db = sqlite3.connect(self.db_path)
        try:
            row = db.execute(
                "SELECT meta FROM memory WHERE agent=? AND dedupe=?",
                ("sol-cu-nho", "evt-0001")
            ).fetchone()
            self.assertIsNotNone(row)
            self.assertEqual(json.loads(row[0]), event)
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
        finally:
            db.close()

        checkpoint = self.run_boot("checkpoint", pid=os.getpid(), instance="same-owner")
        cursor = checkpoint["last_good_snapshot"]["payload"]["event_cursor"]
        self.assertEqual(cursor["last_event_id"], "evt-0001")
        self.assertEqual(cursor["last_memory_id"], 1)
        snapshot_files = list((self.root / "state").glob("last_good_snapshot*"))
        self.assertEqual([item.name for item in snapshot_files], ["last_good_snapshot.json"])

        duplicate = spool_sink.append_event(
            spool_path=self.spool_path, db_path=self.db_path, event=event,
            lease_path=self.lease_path, owner_pid=self.writer_pid,
            instance_id=self.writer_instance
        )
        self.assertEqual(duplicate["status"], "ALREADY_COMMITTED")
        self.assertFalse(self.spool_path.exists())

    def test_one_spool_preserves_distinct_agent_lanes(self):
        events = [
            {
                "event_id": "evt-sol-lane",
                "agent": "sol",
                "kind": "conversation_topic",
                "text": "SOL lane stays separate",
                "meta": {"source_ref": "test:sol"},
                "created_at": "2026-12-25T00:00:00+00:00"
            },
            {
                "event_id": "evt-mei-lane",
                "agent": "mei",
                "kind": "conversation_topic",
                "text": "MEI lane stays separate",
                "meta": {"source_ref": "test:mei"},
                "created_at": "2026-12-25T00:00:01+00:00"
            }
        ]
        for event in events:
            spool_sink.append_event(
                spool_path=self.spool_path, db_path=self.db_path, event=event,
                lease_path=self.lease_path, owner_pid=self.writer_pid,
                instance_id=self.writer_instance
            )
        result = spool_sink.flush_spool(
            spool_path=self.spool_path, db_path=self.db_path, agent="sol-cu-nho",
            lease_path=self.lease_path, owner_pid=self.writer_pid,
            instance_id=self.writer_instance
        )
        self.assertEqual(result["status"], "PASS")
        db = sqlite3.connect(self.db_path)
        try:
            rows = db.execute(
                "SELECT agent,dedupe FROM memory ORDER BY id"
            ).fetchall()
        finally:
            db.close()
        self.assertEqual(rows, [("sol", "evt-sol-lane"), ("mei", "evt-mei-lane")])

    def test_duplicate_event_id_with_different_payload_is_blocked(self):
        event = {
            "event_id": "evt-collision",
            "agent": "sol-cu-nho",
            "kind": "topic",
            "text": "first",
            "meta": {},
            "created_at": "2026-12-25T00:00:00+00:00"
        }
        spool_sink.append_event(
            spool_path=self.spool_path, db_path=self.db_path, event=event,
            lease_path=self.lease_path, owner_pid=self.writer_pid,
            instance_id=self.writer_instance
        )
        spool_sink.flush_spool(
            spool_path=self.spool_path, db_path=self.db_path, agent="sol-cu-nho",
            lease_path=self.lease_path, owner_pid=self.writer_pid,
            instance_id=self.writer_instance
        )
        changed = dict(event, text="different")
        with self.assertRaisesRegex(RuntimeError, "DATABASE_EVENT_ID_COLLISION"):
            spool_sink.append_event(spool_path=self.spool_path, db_path=self.db_path, event=changed)

    def test_crash_left_pending_event_is_replayed_idempotently(self):
        event = {
            "event_id": "evt-pending",
            "agent": "sol-cu-nho",
            "kind": "pending",
            "text": "written before database",
            "meta": {},
            "created_at": "2026-12-25T00:00:00+00:00"
        }
        spool_sink.append_event(spool_path=self.spool_path, db_path=self.db_path, event=event)
        self.assertTrue(self.spool_path.exists())
        flushed = spool_sink.flush_spool(
            spool_path=self.spool_path, db_path=self.db_path, agent="sol-cu-nho"
        )
        self.assertEqual(flushed["committed"], 1)
        self.assertEqual(self.spool_path.read_text(encoding="utf-8"), "")


class AuditAndRecoveryTests(GateRootCase):
    def test_audit_gate_adapter_uses_existing_canonical_implementation(self):
        source = audit_gate.source_readback()
        canonical_path = str(source["canonical_path"]).replace("\\", "/")
        self.assertTrue(canonical_path.endswith("runtime/ggdv_response_gate.py"))
        self.assertEqual(len(source["sha256"]), 64)
        bootstrap = {
            "status": "READY",
            "agent_id": "sol-cu-nho",
            "session": {"reloaded_from_single_state_root": True}
        }
        decision = audit_gate.inspect_input(
            {"type": "DIALOGUE", "input_open": True, "text": "new session"},
            bootstrap=bootstrap
        )
        self.assertTrue(decision.allow_output)

    def test_restore_requires_explicit_full_replace_and_windows_recovery(self):
        source = self.root / "recovery-image.bak"
        source.write_bytes(b"signed system image fixture")
        contract, _schema, _hash, _files = bootloader.read_contract(self.root)
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        common = {
            "contract": contract,
            "action": "RESTORE",
            "method": "WINDOWS_RECOVERY_FULL_REPLACE",
            "source_path": str(source),
            "exact_target": "C:\\\\",
            "expected_sha256": digest,
            "authorization_ref": "user-direct:test-intent-001",
            "explicit_authorization": True,
            "signature_verified": True,
        }
        blocked = recovery_gate.recovery_preflight(**common, full_target_replace=False)
        self.assertEqual(blocked["status"], "BLOCKED")
        passed = recovery_gate.recovery_preflight(**common, full_target_replace=True)
        self.assertEqual(passed["status"], "READY_FOR_APPROVED_RECOVERY_TOOL")
        self.assertFalse(passed["execution_performed"])
        self.assertEqual(passed["backup_slots"], 1)
        self.assertEqual(passed["new_backup_files_created"], 0)

    def test_upgrade_requires_fastboot_signed_image(self):
        source = self.root / "update.img"
        source.write_bytes(b"signed firmware fixture")
        contract, _schema, _hash, _files = bootloader.read_contract(self.root)
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        result = recovery_gate.recovery_preflight(
            contract=contract,
            action="UPGRADE",
            method="FASTBOOT_SIGNED_IMAGE",
            source_path=str(source),
            exact_target="device:fastboot-serial-001",
            expected_sha256=digest,
            authorization_ref="user-direct:test-upgrade-001",
            explicit_authorization=True,
            signature_verified=True,
        )
        self.assertEqual(result["method"], "FASTBOOT_SIGNED_IMAGE")
        self.assertFalse(result["execution_performed"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
