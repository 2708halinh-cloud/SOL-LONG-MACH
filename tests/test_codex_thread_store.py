import json
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from runtime.codex_thread_store import (
    CodexThreadStore,
    IdentityConflict,
    MissingReference,
    StaleParent,
    StoreIntegrityError,
)


class CodexThreadStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "threads.sqlite3"
        self.store = CodexThreadStore(self.db)

    def tearDown(self):
        self.temp.cleanup()

    def create_base(self):
        root = self.store.create_thread(
            thread_id="thread-A",
            actor="user",
            source_ref="journal://source-A",
            event_id="event-1",
            occurred_at="2026-12-29T00:00:00Z",
        )
        user = self.store.append_event(
            thread_id="thread-A",
            branch_id="main",
            expected_parent_event_id=root["event_id"],
            event_type="message.user",
            actor="user",
            source_ref="journal://source-A#message-1",
            payload_ref="archive://message-1",
            payload_sha256="a" * 64,
            data={"message_ref": "message-1"},
            event_id="event-2",
            occurred_at="2026-12-29T00:00:01Z",
        )
        assistant = self.store.append_event(
            thread_id="thread-A",
            branch_id="main",
            expected_parent_event_id=user["event_id"],
            event_type="message.agent",
            actor="agent:SOL",
            source_ref="journal://source-A#message-2",
            payload_ref="archive://message-2",
            payload_sha256="b" * 64,
            data={"message_ref": "message-2"},
            event_id="event-3",
            occurred_at="2026-12-29T00:00:02Z",
        )
        return root, user, assistant

    def test_create_append_and_rebuild_timeline(self):
        self.create_base()
        timeline = self.store.timeline("thread-A", "main")
        self.assertEqual(
            [row["event_id"] for row in timeline],
            ["event-1", "event-2", "event-3"],
        )
        self.assertEqual(self.store.verify()["verified"], True)

    def test_forked_thread_inherits_parent_history_by_reference(self):
        _, _, assistant = self.create_base()
        fork = self.store.fork_thread(
            source_thread_id="thread-A",
            source_branch_id="main",
            source_event_id=assistant["event_id"],
            new_thread_id="thread-B",
            actor="user",
            source_ref="journal://handoff",
            event_id="event-4",
            occurred_at="2026-12-29T00:00:03Z",
        )
        retried_fork = self.store.fork_thread(
            source_thread_id="thread-A",
            source_branch_id="main",
            source_event_id=assistant["event_id"],
            new_thread_id="thread-B",
            actor="user",
            source_ref="journal://handoff",
            event_id="event-4",
            occurred_at="2026-12-29T00:00:03Z",
        )
        self.assertEqual(fork, retried_fork)
        child_message = self.store.append_event(
            thread_id="thread-B",
            branch_id="main",
            expected_parent_event_id=fork["event_id"],
            event_type="message.user",
            actor="user",
            source_ref="journal://handoff#message-3",
            data={"message_ref": "message-3"},
            event_id="event-5",
            occurred_at="2026-12-29T00:00:04Z",
        )
        timeline = self.store.timeline("thread-B", "main")
        self.assertEqual(
            [row["event_id"] for row in timeline],
            ["event-1", "event-2", "event-3", "event-4", "event-5"],
        )
        self.assertEqual(self.store.verify()["event_count"], 5)
        self.assertEqual(self.store.timeline("thread-A", "main")[-1]["event_id"], "event-3")
        self.assertEqual(child_message["event_id"], "event-5")

    def test_branch_fork_is_pointer_based_and_does_not_copy_raw_events(self):
        _, user, assistant = self.create_base()
        fork = self.store.fork_branch(
            thread_id="thread-A",
            source_branch_id="main",
            source_event_id=user["event_id"],
            new_branch_id="analysis",
            actor="user",
            source_ref="journal://fork",
            event_id="event-4",
            occurred_at="2026-12-29T00:00:03Z",
        )
        branch_message = self.store.append_event(
            thread_id="thread-A",
            branch_id="analysis",
            expected_parent_event_id=fork["event_id"],
            event_type="message.user",
            actor="user",
            source_ref="journal://fork#message-4",
            data={"message_ref": "message-4"},
            event_id="event-5",
            occurred_at="2026-12-29T00:00:04Z",
        )
        main_ids = [row["event_id"] for row in self.store.timeline("thread-A", "main")]
        branch_ids = [row["event_id"] for row in self.store.timeline("thread-A", "analysis")]
        self.assertEqual(main_ids, ["event-1", "event-2", "event-3"])
        self.assertEqual(branch_ids, ["event-1", "event-2", "event-4", "event-5"])
        self.assertNotIn(assistant["event_id"], branch_ids)
        self.assertEqual(branch_message["event_id"], "event-5")
        self.assertEqual(self.store.verify()["verified"], True)

    def test_fork_at_current_head_shares_a_single_later_event_across_branches(self):
        root = self.store.create_thread(
            thread_id="thread-A", actor="user", source_ref="journal://A", event_id="event-1"
        )
        first = self.store.append_event(
            thread_id="thread-A", branch_id="main",
            expected_parent_event_id=root["event_id"],
            event_type="message.user", actor="user",
            source_ref="journal://A#1", event_id="event-2",
        )
        fork = self.store.fork_branch(
            thread_id="thread-A", source_branch_id="main",
            source_event_id=first["event_id"], new_branch_id="analysis",
            actor="user", source_ref="journal://fork", event_id="event-3",
        )
        retried_fork = self.store.fork_branch(
            thread_id="thread-A", source_branch_id="main",
            source_event_id=first["event_id"], new_branch_id="analysis",
            actor="user", source_ref="journal://fork", event_id="event-3",
        )
        self.assertEqual(fork, retried_fork)
        shared = self.store.append_event(
            thread_id="thread-A", branch_id="main",
            expected_parent_event_id=fork["event_id"],
            branch_ids=["main", "analysis"],
            event_type="message.user", actor="user",
            source_ref="journal://shared-turn", event_id="event-4",
        )
        main_ids = [row["event_id"] for row in self.store.timeline("thread-A", "main")]
        branch_ids = [row["event_id"] for row in self.store.timeline("thread-A", "analysis")]
        self.assertEqual(main_ids, ["event-1", "event-2", "event-3", "event-4"])
        self.assertEqual(branch_ids, main_ids)
        self.assertEqual(shared["event_id"], "event-4")
        self.assertTrue(self.store.verify()["verified"])
        rebuilt = self.store.rebuild_branch_heads()
        self.assertTrue(rebuilt["verified"])
        self.assertEqual(self.store.timeline("thread-A", "main"), self.store.timeline("thread-A", "analysis"))

    def test_branch_heads_can_be_rebuilt_from_the_event_chain(self):
        self.create_base()
        conn = sqlite3.connect(self.db)
        try:
            conn.execute(
                "UPDATE branch_heads SET head_event_id='event-2' WHERE thread_id='thread-A' AND branch_id='main'"
            )
            conn.commit()
        finally:
            conn.close()
        self.assertFalse(self.store.verify()["verified"])
        rebuilt = self.store.rebuild_branch_heads()
        self.assertTrue(rebuilt["verified"])
        self.assertEqual(rebuilt["branches_rebuilt"], 1)
        self.assertEqual(self.store.branch_head("thread-A", "main"), "event-3")

    def test_thread_parent_registry_must_match_fork_event_provenance(self):
        _, _, assistant = self.create_base()
        self.store.fork_thread(
            source_thread_id="thread-A",
            source_branch_id="main",
            source_event_id=assistant["event_id"],
            new_thread_id="thread-B",
            actor="user",
            source_ref="journal://handoff",
            event_id="event-4",
            occurred_at="2026-12-29T00:00:03Z",
        )
        conn = sqlite3.connect(self.db)
        try:
            conn.execute(
                "UPDATE threads SET parent_thread_id='thread-B' WHERE thread_id='thread-B'"
            )
            conn.commit()
        finally:
            conn.close()
        self.assertFalse(self.store.verify()["verified"])

    def test_stale_parent_is_rejected_for_second_writer(self):
        root = self.store.create_thread(
            thread_id="thread-A", actor="user", source_ref="journal://A", event_id="event-1"
        )
        self.store.append_event(
            thread_id="thread-A", branch_id="main",
            expected_parent_event_id=root["event_id"],
            event_type="message.user", actor="user",
            source_ref="journal://A#1", event_id="event-2",
        )
        with self.assertRaises(StaleParent):
            self.store.append_event(
                thread_id="thread-A", branch_id="main",
                expected_parent_event_id=root["event_id"],
                event_type="message.agent", actor="agent:SOL",
                source_ref="journal://A#2", event_id="event-3",
            )

    def test_two_clients_competing_on_one_parent_serialize_without_timeline_loss(self):
        root = self.store.create_thread(
            thread_id="thread-A", actor="user",
            source_ref="journal://A", event_id="event-1"
        )

        def writer(index):
            client = CodexThreadStore(self.db)
            try:
                client.append_event(
                    thread_id="thread-A",
                    branch_id="main",
                    expected_parent_event_id=root["event_id"],
                    event_type="message.user",
                    actor=f"user-client-{index}",
                    source_ref=f"journal://A/client-{index}",
                    event_id=f"event-{index + 2}",
                )
                return "APPENDED"
            except StaleParent:
                return "STALE_PARENT"

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(writer, (0, 1)))

        self.assertEqual(outcomes.count("APPENDED"), 1)
        self.assertEqual(outcomes.count("STALE_PARENT"), 1)
        self.assertEqual(len(self.store.timeline("thread-A", "main")), 2)
        self.assertTrue(self.store.verify()["verified"])

    def test_event_id_retry_is_idempotent_and_conflict_is_rejected(self):
        root = self.store.create_thread(
            thread_id="thread-A", actor="user", source_ref="journal://A",
            event_id="event-1", occurred_at="2026-12-29T00:00:00Z"
        )
        args = dict(
            thread_id="thread-A", branch_id="main",
            expected_parent_event_id=root["event_id"],
            event_type="message.user", actor="user",
            source_ref="journal://A#1", data={"text_ref": "m1"},
            event_id="event-2", occurred_at="2026-12-29T00:00:01Z",
        )
        first = self.store.append_event(**args)
        second = self.store.append_event(**args)
        self.assertEqual(first, second)
        self.assertEqual(self.store.verify()["event_count"], 2)
        with self.assertRaises(IdentityConflict):
            self.store.append_event(**{**args, "data": {"text_ref": "different"}})

    def test_reconnect_uses_timeline_cursor_and_anchor(self):
        self.create_base()
        delta = self.store.reconnect(
            thread_id="thread-A", branch_id="main",
            after_sequence=2, after_event_id="event-2"
        )
        self.assertEqual([row["event_id"] for row in delta["events"]], ["event-3"])
        self.assertEqual(delta["cursor"], 3)
        with self.assertRaises(StoreIntegrityError):
            self.store.reconnect(
                thread_id="thread-A", branch_id="main",
                after_sequence=2, after_event_id="not-event-2"
            )

    def test_archiving_is_an_event_not_deletion(self):
        self.create_base()
        archived = self.store.archive_thread(
            thread_id="thread-A", actor="agent:SOL",
            source_ref="journal://archive", reason="retention policy"
        )
        self.assertEqual(self.store.thread_status("thread-A"), "ARCHIVED")
        self.assertEqual(self.store.timeline("thread-A", "main")[-1]["event_id"], archived["event_id"])
        reopened = self.store.reopen_thread(
            thread_id="thread-A", actor="user",
            source_ref="journal://reopen", reason="resume work"
        )
        self.assertEqual(self.store.thread_status("thread-A"), "ACTIVE")
        self.assertEqual(self.store.timeline("thread-A", "main")[-1]["event_id"], reopened["event_id"])

    def test_event_rows_are_immutable_and_hash_tampering_is_detected(self):
        self.create_base()
        conn = sqlite3.connect(self.db)
        try:
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "UPDATE events SET event_json=? WHERE event_id='event-2'",
                    (json.dumps({"altered": True}),),
                )
            conn.rollback()
            conn.execute("DROP TRIGGER events_no_update")
            conn.execute(
                "UPDATE events SET event_json=? WHERE event_id='event-2'",
                (json.dumps({"altered": True}),),
            )
            conn.commit()
        finally:
            conn.close()
        self.assertFalse(self.store.verify()["verified"])
        with self.assertRaises(Exception):
            self.store.append_event(
                thread_id="thread-A", branch_id="main",
                expected_parent_event_id="event-3",
                event_type="message.user", actor="user",
                source_ref="journal://tamper", event_id="event-4",
            )


if __name__ == "__main__":
    unittest.main()
