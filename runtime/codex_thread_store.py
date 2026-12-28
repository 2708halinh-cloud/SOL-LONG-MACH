"""Durable Codex-style thread/event store.

The event table is the source of truth. Thread/branch head rows are rebuildable
projections. One authoritative host process should expose this store to clients;
do not place a live SQLite WAL database on a shared/network drive.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

GENESIS_HASH = "0" * 64
_HEX_256 = re.compile(r"^[0-9a-f]{64}$")


class ThreadStoreError(RuntimeError):
    """Base exception for thread-store failures."""


class IdentityConflict(ThreadStoreError):
    """An existing immutable identifier was reused for different content."""


class StaleParent(ThreadStoreError):
    """A client attempted to append against a stale branch head."""


class MissingReference(ThreadStoreError):
    """A thread, branch, or parent event reference does not exist."""


class StoreIntegrityError(ThreadStoreError):
    """The event chain or its projections failed integrity verification."""


def canonical_json(value: Any) -> bytes:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


class CodexThreadStore:
    """SQLite-WAL event store for stable thread identity, forks and reconnects.

    Messages are represented by immutable events. Large/raw message payloads
    should remain in their source carrier and be referenced by payload_ref plus
    payload_sha256. The store never silently copies or rewrites source payloads.
    """

    def __init__(self, path: str | Path, *, busy_timeout_ms: int = 30_000):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.busy_timeout_ms = int(busy_timeout_ms)
        if self.busy_timeout_ms < 1:
            raise ValueError("busy_timeout_ms must be positive")
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(
            str(self.path),
            timeout=self.busy_timeout_ms / 1000,
            isolation_level=None,
        )
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute(f"PRAGMA busy_timeout={self.busy_timeout_ms}")
        conn.execute("PRAGMA synchronous=FULL")
        return conn

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _initialize(self) -> None:
        conn = self._connect()
        try:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS threads (
                    thread_id TEXT PRIMARY KEY,
                    parent_thread_id TEXT,
                    forked_from_event_id TEXT,
                    created_event_id TEXT NOT NULL UNIQUE,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(parent_thread_id) REFERENCES threads(thread_id)
                );

                CREATE TABLE IF NOT EXISTS events (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_id TEXT NOT NULL UNIQUE,
                    thread_id TEXT NOT NULL,
                    parent_event_id TEXT,
                    event_json TEXT NOT NULL,
                    previous_hash TEXT NOT NULL,
                    record_hash TEXT NOT NULL,
                    FOREIGN KEY(thread_id) REFERENCES threads(thread_id) DEFERRABLE INITIALLY DEFERRED,
                    FOREIGN KEY(parent_event_id) REFERENCES events(event_id)
                );

                CREATE INDEX IF NOT EXISTS ix_events_thread_sequence
                    ON events(thread_id, sequence);
                CREATE INDEX IF NOT EXISTS ix_events_parent
                    ON events(parent_event_id);

                CREATE TABLE IF NOT EXISTS branch_heads (
                    thread_id TEXT NOT NULL,
                    branch_id TEXT NOT NULL,
                    forked_from_event_id TEXT,
                    created_event_id TEXT NOT NULL,
                    head_event_id TEXT NOT NULL,
                    PRIMARY KEY(thread_id, branch_id),
                    FOREIGN KEY(thread_id) REFERENCES threads(thread_id)
                );

                CREATE TABLE IF NOT EXISTS store_meta (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );

                INSERT OR IGNORE INTO store_meta(key, value)
                    VALUES ('last_hash', '0000000000000000000000000000000000000000000000000000000000000000');

                CREATE TRIGGER IF NOT EXISTS events_no_update
                BEFORE UPDATE ON events
                BEGIN
                    SELECT RAISE(ABORT, 'THREAD_EVENT_IMMUTABLE');
                END;

                CREATE TRIGGER IF NOT EXISTS events_no_delete
                BEFORE DELETE ON events
                BEGIN
                    SELECT RAISE(ABORT, 'THREAD_EVENT_IMMUTABLE');
                END;
                """
            )
        finally:
            conn.close()

    @staticmethod
    def _validate_text(name: str, value: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} must be a non-empty string")
        return value.strip()

    @staticmethod
    def _validate_payload(payload_ref: str | None, payload_sha256: str | None) -> None:
        if payload_ref is not None:
            CodexThreadStore._validate_text("payload_ref", payload_ref)
            if not isinstance(payload_sha256, str) or not _HEX_256.fullmatch(payload_sha256):
                raise ValueError("payload_ref requires a 64-character SHA-256")
        elif payload_sha256 is not None:
            if not isinstance(payload_sha256, str) or not _HEX_256.fullmatch(payload_sha256):
                raise ValueError("payload_sha256 must be a 64-character lowercase SHA-256")

    @staticmethod
    def _row_record(row: sqlite3.Row) -> dict[str, Any]:
        authored = json.loads(row["event_json"])
        return {
            "sequence": int(row["sequence"]),
            **authored,
            "previous_hash": row["previous_hash"],
            "record_hash": row["record_hash"],
        }

    @staticmethod
    def _authored(
        *,
        event_id: str,
        thread_id: str,
        parent_thread_id: str | None,
        branch_id: str,
        parent_event_id: str | None,
        event_type: str,
        occurred_at: str,
        actor: str,
        source_ref: str | None,
        payload_ref: str | None,
        payload_sha256: str | None,
        branch_ids: list[str],
        data: dict[str, Any],
    ) -> dict[str, Any]:
        return {
            "event_id": event_id,
            "thread_id": thread_id,
            "parent_thread_id": parent_thread_id,
            "branch_id": branch_id,
            "parent_event_id": parent_event_id,
            "event_type": event_type,
            "occurred_at": occurred_at,
            "actor": actor,
            "source_ref": source_ref,
            "payload_ref": payload_ref,
            "payload_sha256": payload_sha256,
            "branch_ids": branch_ids,
            "data": data,
        }

    def _existing_or_conflict(
        self, conn: sqlite3.Connection, authored: dict[str, Any]
    ) -> dict[str, Any] | None:
        row = conn.execute(
            "SELECT * FROM events WHERE event_id=?", (authored["event_id"],)
        ).fetchone()
        if row is None:
            return None
        if row["event_json"] != canonical_json(authored).decode("utf-8"):
            raise IdentityConflict(f"EVENT_ID_REUSED_WITH_DIFFERENT_CONTENT:{authored['event_id']}")
        return self._row_record(row)

    def _append_record(
        self, conn: sqlite3.Connection, authored: dict[str, Any]
    ) -> dict[str, Any]:
        duplicate = self._existing_or_conflict(conn, authored)
        if duplicate is not None:
            return duplicate
        if not self._verify_conn(conn):
            raise StoreIntegrityError("EVENT_CHAIN_INVALID; refusing append")

        previous_hash = conn.execute(
            "SELECT value FROM store_meta WHERE key='last_hash'"
        ).fetchone()["value"]
        sequence = int(
            conn.execute("SELECT COALESCE(MAX(sequence), 0) + 1 AS n FROM events").fetchone()["n"]
        )
        body = {"sequence": sequence, "event": authored, "previous_hash": previous_hash}
        record_hash = sha256_bytes(canonical_json(body))
        conn.execute(
            """
            INSERT INTO events(
                sequence, event_id, thread_id, parent_event_id,
                event_json, previous_hash, record_hash
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                sequence,
                authored["event_id"],
                authored["thread_id"],
                authored["parent_event_id"],
                canonical_json(authored).decode("utf-8"),
                previous_hash,
                record_hash,
            ),
        )
        conn.execute(
            "UPDATE store_meta SET value=? WHERE key='last_hash'", (record_hash,)
        )
        return {
            "sequence": sequence,
            **authored,
            "previous_hash": previous_hash,
            "record_hash": record_hash,
        }

    def create_thread(
        self,
        *,
        thread_id: str,
        actor: str,
        source_ref: str,
        event_id: str | None = None,
        occurred_at: str | None = None,
        branch_id: str = "main",
    ) -> dict[str, Any]:
        thread_id = self._validate_text("thread_id", thread_id)
        actor = self._validate_text("actor", actor)
        source_ref = self._validate_text("source_ref", source_ref)
        branch_id = self._validate_text("branch_id", branch_id)
        event_id = self._validate_text("event_id", event_id or str(uuid.uuid4()))
        occurred_at = self._validate_text("occurred_at", occurred_at or utc_now())
        authored = self._authored(
            event_id=event_id,
            thread_id=thread_id,
            parent_thread_id=None,
            branch_id=branch_id,
            parent_event_id=None,
            event_type="thread.created",
            occurred_at=occurred_at,
            actor=actor,
            source_ref=source_ref,
            payload_ref=None,
            payload_sha256=None,
            branch_ids=[branch_id],
            data={},
        )
        with self._transaction() as conn:
            existing = conn.execute(
                "SELECT created_event_id FROM threads WHERE thread_id=?", (thread_id,)
            ).fetchone()
            if existing:
                row = conn.execute(
                    "SELECT * FROM events WHERE event_id=?", (existing["created_event_id"],)
                ).fetchone()
                if row and row["event_id"] == event_id:
                    prior = self._row_record(row)
                    if (
                        prior.get("event_type") == "thread.created"
                        and prior.get("actor") == actor
                        and prior.get("source_ref") == source_ref
                        and prior.get("branch_id") == branch_id
                    ):
                        return prior
                raise IdentityConflict(f"THREAD_ID_ALREADY_EXISTS:{thread_id}")

            record = self._append_record(conn, authored)
            conn.execute(
                """
                INSERT INTO threads(
                    thread_id, parent_thread_id, forked_from_event_id, created_event_id, created_at
                ) VALUES (?, NULL, NULL, ?, ?)
                """,
                (thread_id, event_id, occurred_at),
            )
            conn.execute(
                """
                INSERT INTO branch_heads(
                    thread_id, branch_id, forked_from_event_id, created_event_id, head_event_id
                ) VALUES (?, ?, NULL, ?, ?)
                """,
                (thread_id, branch_id, event_id, event_id),
            )
            return record

    def fork_thread(
        self,
        *,
        source_thread_id: str,
        source_branch_id: str,
        source_event_id: str,
        new_thread_id: str,
        actor: str,
        source_ref: str,
        event_id: str | None = None,
        occurred_at: str | None = None,
        new_branch_id: str = "main",
    ) -> dict[str, Any]:
        source_thread_id = self._validate_text("source_thread_id", source_thread_id)
        source_branch_id = self._validate_text("source_branch_id", source_branch_id)
        source_event_id = self._validate_text("source_event_id", source_event_id)
        new_thread_id = self._validate_text("new_thread_id", new_thread_id)
        actor = self._validate_text("actor", actor)
        source_ref = self._validate_text("source_ref", source_ref)
        new_branch_id = self._validate_text("new_branch_id", new_branch_id)
        event_id = self._validate_text("event_id", event_id or str(uuid.uuid4()))
        occurred_at = self._validate_text("occurred_at", occurred_at or utc_now())

        with self._transaction() as conn:
            existing_thread = conn.execute(
                "SELECT created_event_id FROM threads WHERE thread_id=?", (new_thread_id,)
            ).fetchone()
            if existing_thread:
                existing = conn.execute(
                    "SELECT * FROM events WHERE event_id=?",
                    (existing_thread["created_event_id"],),
                ).fetchone()
                prior = self._row_record(existing) if existing else None
                if (
                    prior
                    and prior.get("event_id") == event_id
                    and prior.get("event_type") == "thread.forked"
                    and prior.get("parent_thread_id") == source_thread_id
                    and prior.get("parent_event_id") == source_event_id
                    and prior.get("branch_id") == new_branch_id
                    and prior.get("actor") == actor
                    and prior.get("source_ref") == source_ref
                ):
                    return prior
                raise IdentityConflict(f"THREAD_ID_ALREADY_EXISTS:{new_thread_id}")
            source = conn.execute(
                "SELECT thread_id FROM events WHERE event_id=?", (source_event_id,)
            ).fetchone()
            if source is None or source["thread_id"] != source_thread_id:
                raise MissingReference("FORK_SOURCE_EVENT_NOT_IN_SOURCE_THREAD")
            if source_event_id not in {
                item["event_id"] for item in self._timeline_conn(conn, source_thread_id, source_branch_id)
            }:
                raise MissingReference("FORK_SOURCE_EVENT_NOT_IN_SOURCE_BRANCH_TIMELINE")

            authored = self._authored(
                event_id=event_id,
                thread_id=new_thread_id,
                parent_thread_id=source_thread_id,
                branch_id=new_branch_id,
                parent_event_id=source_event_id,
                event_type="thread.forked",
                occurred_at=occurred_at,
                actor=actor,
                source_ref=source_ref,
                payload_ref=None,
                payload_sha256=None,
                branch_ids=[new_branch_id],
                data={"forked_from_event_id": source_event_id, "source_branch_id": source_branch_id},
            )
            record = self._append_record(conn, authored)
            conn.execute(
                """
                INSERT INTO threads(
                    thread_id, parent_thread_id, forked_from_event_id, created_event_id, created_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (new_thread_id, source_thread_id, source_event_id, event_id, occurred_at),
            )
            conn.execute(
                """
                INSERT INTO branch_heads(
                    thread_id, branch_id, forked_from_event_id, created_event_id, head_event_id
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (new_thread_id, new_branch_id, source_event_id, event_id, event_id),
            )
            return record

    def fork_branch(
        self,
        *,
        thread_id: str,
        source_branch_id: str,
        source_event_id: str,
        new_branch_id: str,
        actor: str,
        source_ref: str,
        event_id: str | None = None,
        occurred_at: str | None = None,
    ) -> dict[str, Any]:
        thread_id = self._validate_text("thread_id", thread_id)
        source_branch_id = self._validate_text("source_branch_id", source_branch_id)
        source_event_id = self._validate_text("source_event_id", source_event_id)
        new_branch_id = self._validate_text("new_branch_id", new_branch_id)
        actor = self._validate_text("actor", actor)
        source_ref = self._validate_text("source_ref", source_ref)
        event_id = self._validate_text("event_id", event_id or str(uuid.uuid4()))
        occurred_at = self._validate_text("occurred_at", occurred_at or utc_now())

        with self._transaction() as conn:
            existing_branch = conn.execute(
                "SELECT created_event_id FROM branch_heads WHERE thread_id=? AND branch_id=?",
                (thread_id, new_branch_id),
            ).fetchone()
            if existing_branch:
                existing = conn.execute(
                    "SELECT * FROM events WHERE event_id=?",
                    (existing_branch["created_event_id"],),
                ).fetchone()
                existing_record = self._row_record(existing) if existing else None
                existing_data = existing_record.get("data", {}) if existing_record else {}
                if (
                    existing_record
                    and existing_record.get("event_id") == event_id
                    and existing_record.get("event_type") == "branch.forked"
                    and existing_record.get("parent_event_id") == source_event_id
                    and existing_data.get("source_branch_id") == source_branch_id
                    and existing_data.get("new_branch_id") == new_branch_id
                ):
                    return existing_record
                raise IdentityConflict(f"BRANCH_ID_ALREADY_EXISTS:{thread_id}:{new_branch_id}")
            source = conn.execute(
                "SELECT thread_id FROM events WHERE event_id=?", (source_event_id,)
            ).fetchone()
            if source is None or source["thread_id"] != thread_id:
                raise MissingReference("BRANCH_FORK_SOURCE_NOT_IN_THREAD")
            source_timeline = self._timeline_conn(conn, thread_id, source_branch_id)
            if source_event_id not in {item["event_id"] for item in source_timeline}:
                raise MissingReference("BRANCH_FORK_SOURCE_NOT_IN_SOURCE_TIMELINE")

            source_head = conn.execute(
                "SELECT head_event_id FROM branch_heads WHERE thread_id=? AND branch_id=?",
                (thread_id, source_branch_id),
            ).fetchone()
            if source_head is None:
                raise MissingReference(f"BRANCH_NOT_FOUND:{thread_id}:{source_branch_id}")
            fork_at_tip = source_head["head_event_id"] == source_event_id
            event_branch = source_branch_id if fork_at_tip else new_branch_id
            memberships = [source_branch_id, new_branch_id] if fork_at_tip else [new_branch_id]
            authored = self._authored(
                event_id=event_id,
                thread_id=thread_id,
                parent_thread_id=None,
                branch_id=event_branch,
                parent_event_id=source_event_id,
                event_type="branch.forked",
                occurred_at=occurred_at,
                actor=actor,
                source_ref=source_ref,
                payload_ref=None,
                payload_sha256=None,
                branch_ids=memberships,
                data={
                    "forked_from_event_id": source_event_id,
                    "source_branch_id": source_branch_id,
                    "new_branch_id": new_branch_id,
                    "forked_at_source_head": fork_at_tip,
                },
            )
            record = self._append_record(conn, authored)
            if fork_at_tip:
                updated = conn.execute(
                    """
                    UPDATE branch_heads SET head_event_id=?
                    WHERE thread_id=? AND branch_id=? AND head_event_id=?
                    """,
                    (event_id, thread_id, source_branch_id, source_event_id),
                )
                if updated.rowcount != 1:
                    raise StaleParent(f"BRANCH_HEAD_CHANGED_DURING_FORK:{thread_id}:{source_branch_id}")
            conn.execute(
                """
                INSERT INTO branch_heads(
                    thread_id, branch_id, forked_from_event_id, created_event_id, head_event_id
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (thread_id, new_branch_id, source_event_id, event_id, event_id),
            )
            return record

    def append_event(
        self,
        *,
        thread_id: str,
        branch_id: str,
        expected_parent_event_id: str,
        event_type: str,
        actor: str,
        source_ref: str | None = None,
        payload_ref: str | None = None,
        payload_sha256: str | None = None,
        branch_ids: list[str] | None = None,
        data: dict[str, Any] | None = None,
        event_id: str | None = None,
        occurred_at: str | None = None,
    ) -> dict[str, Any]:
        thread_id = self._validate_text("thread_id", thread_id)
        branch_id = self._validate_text("branch_id", branch_id)
        expected_parent_event_id = self._validate_text(
            "expected_parent_event_id", expected_parent_event_id
        )
        event_type = self._validate_text("event_type", event_type)
        if event_type in {"thread.created", "thread.forked", "branch.forked"}:
            raise ValueError("reserved event type; use the dedicated thread/branch operation")
        actor = self._validate_text("actor", actor)
        self._validate_payload(payload_ref, payload_sha256)
        if source_ref is not None:
            source_ref = self._validate_text("source_ref", source_ref)
        event_id = self._validate_text("event_id", event_id or str(uuid.uuid4()))
        occurred_at = self._validate_text("occurred_at", occurred_at or utc_now())
        data = {} if data is None else data
        if not isinstance(data, dict):
            raise ValueError("data must be an object")
        if branch_ids is not None and not isinstance(branch_ids, (list, tuple)):
            raise ValueError("branch_ids must be a list or tuple")
        memberships = list(dict.fromkeys(
            self._validate_text("branch_id", item) for item in (branch_ids or [branch_id])
        ))
        if branch_id not in memberships:
            raise ValueError("branch_ids must contain branch_id")

        authored = self._authored(
            event_id=event_id,
            thread_id=thread_id,
            parent_thread_id=None,
            branch_id=branch_id,
            parent_event_id=expected_parent_event_id,
            event_type=event_type,
            occurred_at=occurred_at,
            actor=actor,
            source_ref=source_ref,
            payload_ref=payload_ref,
            payload_sha256=payload_sha256,
            branch_ids=memberships,
            data=data,
        )
        with self._transaction() as conn:
            duplicate = self._existing_or_conflict(conn, authored)
            if duplicate is not None:
                return duplicate
            if not self._verify_conn(conn):
                raise StoreIntegrityError("EVENT_CHAIN_INVALID; refusing append")

            parent = conn.execute(
                "SELECT thread_id FROM events WHERE event_id=?", (expected_parent_event_id,)
            ).fetchone()
            if parent is None:
                raise MissingReference(f"PARENT_EVENT_NOT_FOUND:{expected_parent_event_id}")
            if parent["thread_id"] not in {thread_id, authored["parent_thread_id"]}:
                # Cross-thread parents are permitted only at thread.forked creation.
                raise MissingReference("CROSS_THREAD_PARENT_REQUIRES_THREAD_FORK")
            for member in memberships:
                head = conn.execute(
                    "SELECT head_event_id FROM branch_heads WHERE thread_id=? AND branch_id=?",
                    (thread_id, member),
                ).fetchone()
                if head is None:
                    raise MissingReference(f"BRANCH_NOT_FOUND:{thread_id}:{member}")
                if head["head_event_id"] != expected_parent_event_id:
                    raise StaleParent(
                        f"STALE_BRANCH_HEAD:{thread_id}:{member}:"
                        f"expected={head['head_event_id']}:received={expected_parent_event_id}"
                    )

            record = self._append_record(conn, authored)
            for member in memberships:
                updated = conn.execute(
                    """
                    UPDATE branch_heads SET head_event_id=?
                    WHERE thread_id=? AND branch_id=? AND head_event_id=?
                    """,
                    (event_id, thread_id, member, expected_parent_event_id),
                )
                if updated.rowcount != 1:
                    raise StaleParent(f"BRANCH_HEAD_CHANGED_DURING_APPEND:{thread_id}:{member}")
            return record

    def archive_thread(
        self,
        *,
        thread_id: str,
        actor: str,
        source_ref: str,
        branch_id: str = "main",
        reason: str = "",
    ) -> dict[str, Any]:
        head = self.branch_head(thread_id, branch_id)
        return self.append_event(
            thread_id=thread_id,
            branch_id=branch_id,
            expected_parent_event_id=head,
            event_type="thread.archived",
            actor=actor,
            source_ref=source_ref,
            data={"reason": reason},
        )

    def reopen_thread(
        self,
        *,
        thread_id: str,
        actor: str,
        source_ref: str,
        branch_id: str = "main",
        reason: str = "",
    ) -> dict[str, Any]:
        head = self.branch_head(thread_id, branch_id)
        return self.append_event(
            thread_id=thread_id,
            branch_id=branch_id,
            expected_parent_event_id=head,
            event_type="thread.reopened",
            actor=actor,
            source_ref=source_ref,
            data={"reason": reason},
        )

    def branch_head(self, thread_id: str, branch_id: str = "main") -> str:
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT head_event_id FROM branch_heads WHERE thread_id=? AND branch_id=?",
                (thread_id, branch_id),
            ).fetchone()
            if row is None:
                raise MissingReference(f"BRANCH_NOT_FOUND:{thread_id}:{branch_id}")
            return str(row["head_event_id"])
        finally:
            conn.close()

    def _timeline_conn(
        self, conn: sqlite3.Connection, thread_id: str, branch_id: str
    ) -> list[dict[str, Any]]:
        head = conn.execute(
            "SELECT head_event_id FROM branch_heads WHERE thread_id=? AND branch_id=?",
            (thread_id, branch_id),
        ).fetchone()
        if head is None:
            raise MissingReference(f"BRANCH_NOT_FOUND:{thread_id}:{branch_id}")
        current = str(head["head_event_id"])
        seen: set[str] = set()
        output: list[dict[str, Any]] = []
        while current:
            if current in seen:
                raise StoreIntegrityError(f"EVENT_PARENT_CYCLE:{current}")
            seen.add(current)
            row = conn.execute(
                "SELECT * FROM events WHERE event_id=?", (current,)
            ).fetchone()
            if row is None:
                raise StoreIntegrityError(f"EVENT_PARENT_MISSING:{current}")
            record = self._row_record(row)
            output.append(record)
            current = record["parent_event_id"]
        output.reverse()
        return output

    def timeline(self, thread_id: str, branch_id: str = "main") -> list[dict[str, Any]]:
        conn = self._connect()
        try:
            if not self._verify_conn(conn):
                raise StoreIntegrityError("EVENT_CHAIN_INVALID")
            return self._timeline_conn(conn, thread_id, branch_id)
        finally:
            conn.close()

    def reconnect(
        self,
        *,
        thread_id: str,
        branch_id: str = "main",
        after_sequence: int = 0,
        after_event_id: str | None = None,
    ) -> dict[str, Any]:
        if not isinstance(after_sequence, int) or after_sequence < 0:
            raise ValueError("after_sequence must be a non-negative integer")
        timeline = self.timeline(thread_id, branch_id)
        timeline_ids = {item["event_id"] for item in timeline}
        if after_sequence:
            conn = self._connect()
            try:
                anchor = conn.execute(
                    "SELECT event_id FROM events WHERE sequence=?", (after_sequence,)
                ).fetchone()
            finally:
                conn.close()
            if anchor is None or anchor["event_id"] not in timeline_ids:
                raise MissingReference("RECONNECT_CURSOR_NOT_IN_BRANCH_TIMELINE")
            if after_event_id is not None and anchor["event_id"] != after_event_id:
                raise StoreIntegrityError("RECONNECT_CURSOR_EVENT_ID_MISMATCH")
        elif after_event_id is not None:
            raise ValueError("after_event_id requires after_sequence")

        delta = [item for item in timeline if item["sequence"] > after_sequence]
        high_watermark = max((item["sequence"] for item in timeline), default=0)
        return {
            "thread_id": thread_id,
            "branch_id": branch_id,
            "events": delta,
            "cursor": high_watermark,
            "cursor_event_id": timeline[-1]["event_id"] if timeline else None,
            "timeline_length": len(timeline),
        }

    def thread_status(self, thread_id: str) -> str:
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT event_json FROM events WHERE thread_id=? ORDER BY sequence",
                (thread_id,),
            ).fetchall()
            if not rows:
                raise MissingReference(f"THREAD_NOT_FOUND:{thread_id}")
            status = "ACTIVE"
            for row in rows:
                event = json.loads(row["event_json"])
                if event["event_type"] == "thread.archived":
                    status = "ARCHIVED"
                elif event["event_type"] == "thread.reopened":
                    status = "ACTIVE"
            return status
        finally:
            conn.close()

    def _verify_conn(self, conn: sqlite3.Connection) -> bool:
        previous = GENESIS_HASH
        seen: dict[str, int] = {}
        seen_threads: dict[str, str] = {}
        expected_threads: dict[str, tuple[str | None, str | None, str, str]] = {}
        expected_heads: dict[tuple[str, str], tuple[str, str | None, str]] = {}
        for expected_sequence, row in enumerate(
            conn.execute("SELECT * FROM events ORDER BY sequence"), 1
        ):
            try:
                authored = json.loads(row["event_json"])
            except (TypeError, json.JSONDecodeError):
                return False
            if row["sequence"] != expected_sequence:
                return False
            if row["previous_hash"] != previous:
                return False
            if authored.get("event_id") != row["event_id"]:
                return False
            if authored.get("thread_id") != row["thread_id"]:
                return False
            if authored.get("parent_event_id") != row["parent_event_id"]:
                return False
            parent_id = row["parent_event_id"]
            if parent_id is not None and (
                parent_id not in seen or seen[parent_id] >= expected_sequence
            ):
                return False
            event_type = authored.get("event_type")
            thread_id = authored.get("thread_id")
            if parent_id is not None:
                parent_thread_id = seen_threads.get(parent_id)
                if event_type == "thread.forked":
                    if parent_thread_id != authored.get("parent_thread_id"):
                        return False
                elif parent_thread_id != thread_id:
                    return False
            body = {
                "sequence": expected_sequence,
                "event": authored,
                "previous_hash": previous,
            }
            digest = sha256_bytes(canonical_json(body))
            if digest != row["record_hash"]:
                return False
            branch_id = authored.get("branch_id")
            if event_type == "thread.created":
                if thread_id in expected_threads or parent_id is not None or authored.get("parent_thread_id") is not None:
                    return False
                expected_threads[thread_id] = (None, None, row["event_id"], authored.get("occurred_at"))
            elif event_type == "thread.forked":
                parent_thread_id = authored.get("parent_thread_id")
                if (
                    thread_id in expected_threads
                    or parent_thread_id not in expected_threads
                    or parent_id is None
                ):
                    return False
                expected_threads[thread_id] = (
                    parent_thread_id, parent_id, row["event_id"], authored.get("occurred_at")
                )
            elif thread_id not in expected_threads:
                return False

            if event_type in {"thread.created", "thread.forked"}:
                key = (thread_id, branch_id)
                if key in expected_heads:
                    return False
                expected_heads[key] = (row["event_id"], authored.get("parent_event_id"), row["event_id"])
            elif event_type == "branch.forked":
                data = authored.get("data", {})
                source_branch = data.get("source_branch_id")
                new_branch = data.get("new_branch_id")
                source_key = (thread_id, source_branch)
                new_key = (thread_id, new_branch)
                if not source_branch or not new_branch or new_key in expected_heads:
                    return False
                if data.get("forked_at_source_head") is True:
                    current = expected_heads.get(source_key)
                    if current is None or current[0] != parent_id:
                        return False
                    expected_heads[source_key] = (row["event_id"], current[1], current[2])
                else:
                    if source_key not in expected_heads or branch_id != new_branch:
                        return False
                expected_heads[new_key] = (row["event_id"], parent_id, row["event_id"])
            else:
                for member in authored.get("branch_ids", []):
                    key = (thread_id, member)
                    current = expected_heads.get(key)
                    if current is None or current[0] != parent_id:
                        return False
                    expected_heads[key] = (row["event_id"], current[1], current[2])
            seen[row["event_id"]] = expected_sequence
            seen_threads[row["event_id"]] = thread_id
            previous = digest

        meta = conn.execute(
            "SELECT value FROM store_meta WHERE key='last_hash'"
        ).fetchone()
        if meta is None or meta["value"] != previous:
            return False
        actual_threads = {
            row["thread_id"]: (
                row["parent_thread_id"], row["forked_from_event_id"],
                row["created_event_id"], row["created_at"]
            )
            for row in conn.execute("SELECT * FROM threads")
        }
        if actual_threads != expected_threads:
            return False
        actual_heads = {
            (row["thread_id"], row["branch_id"]): (
                row["head_event_id"], row["forked_from_event_id"], row["created_event_id"]
            )
            for row in conn.execute("SELECT * FROM branch_heads")
        }
        if actual_heads != expected_heads:
            return False
        return True

    def rebuild_branch_heads(self) -> dict[str, Any]:
        """Rebuild branch-head projections from the immutable event sequence."""
        with self._transaction() as conn:
            previous = GENESIS_HASH
            seen: dict[str, int] = {}
            expected_heads: dict[tuple[str, str], tuple[str, str | None, str]] = {}
            for expected_sequence, row in enumerate(
                conn.execute("SELECT * FROM events ORDER BY sequence"), 1
            ):
                try:
                    authored = json.loads(row["event_json"])
                except (TypeError, json.JSONDecodeError) as exc:
                    raise StoreIntegrityError("EVENT_JSON_INVALID_DURING_REBUILD") from exc
                if row["sequence"] != expected_sequence or row["previous_hash"] != previous:
                    raise StoreIntegrityError("EVENT_SEQUENCE_OR_PREVIOUS_HASH_INVALID")
                if authored.get("event_id") != row["event_id"]:
                    raise StoreIntegrityError("EVENT_ID_COLUMN_MISMATCH")
                if authored.get("thread_id") != row["thread_id"]:
                    raise StoreIntegrityError("THREAD_ID_COLUMN_MISMATCH")
                parent_id = authored.get("parent_event_id")
                if parent_id != row["parent_event_id"]:
                    raise StoreIntegrityError("PARENT_EVENT_COLUMN_MISMATCH")
                if parent_id is not None and (
                    parent_id not in seen or seen[parent_id] >= expected_sequence
                ):
                    raise StoreIntegrityError("PARENT_EVENT_ORDER_INVALID")
                body = {
                    "sequence": expected_sequence,
                    "event": authored,
                    "previous_hash": previous,
                }
                digest = sha256_bytes(canonical_json(body))
                if digest != row["record_hash"]:
                    raise StoreIntegrityError("EVENT_HASH_MISMATCH")
                event_type = authored.get("event_type")
                thread_id = authored.get("thread_id")
                branch_id = authored.get("branch_id")
                if event_type in {"thread.created", "thread.forked"}:
                    key = (thread_id, branch_id)
                    if key in expected_heads:
                        raise StoreIntegrityError("DUPLICATE_BRANCH_CREATION_EVENT")
                    expected_heads[key] = (row["event_id"], parent_id, row["event_id"])
                elif event_type == "branch.forked":
                    data = authored.get("data", {})
                    source_branch = data.get("source_branch_id")
                    new_branch = data.get("new_branch_id")
                    source_key = (thread_id, source_branch)
                    new_key = (thread_id, new_branch)
                    if not source_branch or not new_branch or new_key in expected_heads:
                        raise StoreIntegrityError("BRANCH_FORK_METADATA_INVALID")
                    if data.get("forked_at_source_head") is True:
                        current = expected_heads.get(source_key)
                        if current is None or current[0] != parent_id:
                            raise StoreIntegrityError("BRANCH_FORK_SOURCE_HEAD_MISMATCH")
                        expected_heads[source_key] = (row["event_id"], current[1], current[2])
                    else:
                        if source_key not in expected_heads or branch_id != new_branch:
                            raise StoreIntegrityError("HISTORICAL_BRANCH_FORK_METADATA_INVALID")
                    expected_heads[new_key] = (row["event_id"], parent_id, row["event_id"])
                else:
                    for member in authored.get("branch_ids", []):
                        key = (thread_id, member)
                        current = expected_heads.get(key)
                        if current is None or current[0] != parent_id:
                            raise StoreIntegrityError("EVENT_BRANCH_PARENT_MISMATCH")
                        expected_heads[key] = (row["event_id"], current[1], current[2])
                seen[row["event_id"]] = expected_sequence
                previous = digest

            meta = conn.execute(
                "SELECT value FROM store_meta WHERE key='last_hash'"
            ).fetchone()
            if meta is None or meta["value"] != previous:
                raise StoreIntegrityError("JOURNAL_TAIL_HASH_MISMATCH")

            conn.execute("DELETE FROM branch_heads")
            for (thread_id, branch_id), (head_event_id, forked_from, created_event_id) in expected_heads.items():
                conn.execute(
                    """
                    INSERT INTO branch_heads(
                        thread_id, branch_id, forked_from_event_id, created_event_id, head_event_id
                    ) VALUES (?, ?, ?, ?, ?)
                    """,
                    (thread_id, branch_id, forked_from, created_event_id, head_event_id),
                )
            if not self._verify_conn(conn):
                raise StoreIntegrityError("REBUILT_BRANCH_PROJECTION_FAILED_VERIFICATION")
            return {"verified": True, "branches_rebuilt": len(expected_heads), "event_count": len(seen)}

    def verify(self) -> dict[str, Any]:
        conn = self._connect()
        try:
            rows = conn.execute("SELECT COUNT(*) AS n FROM events").fetchone()
            valid = self._verify_conn(conn)
            last = conn.execute(
                "SELECT sequence, event_id, record_hash FROM events ORDER BY sequence DESC LIMIT 1"
            ).fetchone()
            return {
                "verified": valid,
                "event_count": int(rows["n"]),
                "last_sequence": int(last["sequence"]) if last else 0,
                "last_event_id": last["event_id"] if last else None,
                "last_hash": last["record_hash"] if last else GENESIS_HASH,
                "journal_mode": conn.execute("PRAGMA journal_mode").fetchone()[0],
            }
        finally:
            conn.close()
