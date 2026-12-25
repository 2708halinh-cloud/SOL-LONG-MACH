#!/usr/bin/env python3
"""Append-first, single-spool WAL handoff. Committed rows are removed after readback."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sqlite3
import sys
import tempfile
import time
import socket
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator


def canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()




def _pid_alive(pid: int) -> bool:
    if pid < 1:
        return False
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        open_process = kernel32.OpenProcess
        open_process.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        open_process.restype = wintypes.HANDLE
        get_exit_code = kernel32.GetExitCodeProcess
        get_exit_code.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
        get_exit_code.restype = wintypes.BOOL
        close_handle = kernel32.CloseHandle
        close_handle.argtypes = (wintypes.HANDLE,)
        close_handle.restype = wintypes.BOOL
        handle = open_process(0x1000, False, int(pid))
        if not handle:
            return ctypes.get_last_error() == 5
        try:
            exit_code = wintypes.DWORD()
            if not get_exit_code(handle, ctypes.byref(exit_code)):
                return False
            return exit_code.value == 259
        finally:
            close_handle(handle)
    try:
        os.kill(pid, 0)
        return True
    except PermissionError:
        return True
    except OSError:
        return False


@contextmanager
def exclusive_spool_lock(spool_path: Path, *, wait_seconds: float = 20.0) -> Iterator[None]:
    """Serialize append and compaction so a concurrent append cannot be erased."""
    spool_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = spool_path.with_name(spool_path.name + ".writer.lock")
    started = time.monotonic()
    while True:
        payload = {
            "pid": os.getpid(),
            "host": socket.gethostname(),
            "created_at": time.time()
        }
        try:
            fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            try:
                os.write(fd, json.dumps(payload, sort_keys=True).encode("utf-8"))
                os.fsync(fd)
            finally:
                os.close(fd)
            break
        except FileExistsError:
            stale = False
            try:
                prior = json.loads(lock_path.read_text(encoding="utf-8"))
                age = time.time() - float(prior.get("created_at", time.time()))
                if prior.get("host") == socket.gethostname():
                    stale = not _pid_alive(int(prior.get("pid", 0)))
                elif age > 300:
                    # A remote-host lock needs a conservative expiry; never steal a fresh lease.
                    stale = True
            except Exception:
                try:
                    stale = time.time() - lock_path.stat().st_mtime > 300
                except OSError:
                    stale = False
            if stale:
                try:
                    lock_path.unlink()
                    continue
                except FileNotFoundError:
                    continue
            if time.monotonic() - started >= wait_seconds:
                raise TimeoutError("SPOOL_SINGLE_WRITER_LOCK_TIMEOUT")
            time.sleep(0.05)
    try:
        yield
    finally:
        try:
            current = json.loads(lock_path.read_text(encoding="utf-8"))
            if current.get("pid") == os.getpid() and current.get("host") == socket.gethostname():
                lock_path.unlink(missing_ok=True)
        except (OSError, ValueError, TypeError):
            pass


def _load_lines(spool_path: Path) -> list[dict[str, Any]]:
    if not spool_path.exists():
        return []
    if spool_path.is_symlink() or not spool_path.is_file():
        raise RuntimeError("SPOOL_NOT_REGULAR_FILE")
    events: list[dict[str, Any]] = []
    seen: dict[str, str] = {}
    with spool_path.open("r", encoding="utf-8") as stream:
        for number, raw in enumerate(stream, start=1):
            if not raw.strip():
                continue
            event = json.loads(raw)
            event_id = event.get("event_id") if isinstance(event, dict) else None
            if not isinstance(event_id, str) or not event_id.strip():
                raise RuntimeError(f"SPOOL_EVENT_ID_MISSING:{number}")
            payload_hash = digest(canonical(event).encode("utf-8"))
            prior = seen.get(event_id)
            if prior is not None:
                if prior != payload_hash:
                    raise RuntimeError("SPOOL_EVENT_ID_COLLISION:" + event_id)
                continue
            seen[event_id] = payload_hash
            events.append(event)
    return events


def _db_has_same_event(db: sqlite3.Connection, event_id: str, payload: dict[str, Any]) -> bool:
    table = db.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='memory'"
    ).fetchone()
    if not table:
        return False
    row = db.execute(
        "SELECT meta FROM memory WHERE agent=? AND dedupe=?",
        (str(payload.get("agent", "sol")), event_id)
    ).fetchone()
    if row is None:
        return False
    try:
        prior = json.loads(row[0])
    except Exception:
        raise RuntimeError("DATABASE_EVENT_META_INVALID:" + event_id)
    if prior != payload:
        raise RuntimeError("DATABASE_EVENT_ID_COLLISION:" + event_id)
    return True


def append_event(
    *, spool_path: Path, event: dict[str, Any], db_path: Path | None = None,
    lease_path: Path | None = None, owner_pid: int | None = None,
    instance_id: str | None = None, max_event_bytes: int = 1_048_576
) -> dict[str, Any]:
    if not isinstance(event, dict):
        raise TypeError("event_must_be_object")
    event_id = event.get("event_id")
    if not isinstance(event_id, str) or not event_id.strip():
        raise ValueError("event_id_required")
    if not isinstance(event.get("kind"), str) or not event["kind"].strip():
        raise ValueError("event_kind_required")
    payload = canonical(event).encode("utf-8")
    if len(payload) > max_event_bytes:
        raise ValueError("event_exceeds_spool_limit")
    event_hash = digest(payload)

    spool_path.parent.mkdir(parents=True, exist_ok=True)
    with exclusive_spool_lock(spool_path):
        if lease_path is not None:
            if owner_pid is None or not instance_id:
                raise RuntimeError("SINGLE_WRITER_IDENTITY_REQUIRED")
            _assert_writer_lease(lease_path, owner_pid, instance_id)
        if spool_path.exists():
            for existing in _load_lines(spool_path):
                if existing["event_id"] == event_id:
                    existing_hash = digest(canonical(existing).encode("utf-8"))
                    if existing_hash != event_hash:
                        raise RuntimeError("SPOOL_EVENT_ID_COLLISION:" + event_id)
                    return {"status": "DEDUPLICATED_IN_SPOOL", "event_id": event_id, "sha256": event_hash}

        if db_path is not None and db_path.exists():
            connection = sqlite3.connect(str(db_path))
            try:
                if _db_has_same_event(connection, event_id, event):
                    if spool_path.exists() and not _load_lines(spool_path):
                        spool_path.unlink()
                        try:
                            dir_fd = os.open(str(spool_path.parent), os.O_RDONLY)
                            try:
                                os.fsync(dir_fd)
                            finally:
                                os.close(dir_fd)
                        except OSError:
                            pass
                    return {"status": "ALREADY_COMMITTED", "event_id": event_id, "sha256": event_hash}
            finally:
                connection.close()

        if spool_path.is_symlink():
            raise RuntimeError("SPOOL_PATH_SYMLINK_BLOCKED")
        flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND
        if hasattr(os, "O_BINARY"):
            flags |= os.O_BINARY
        fd = os.open(str(spool_path), flags, 0o600)
        try:
            line = payload + b"\n"
            offset = 0
            while offset < len(line):
                offset += os.write(fd, line[offset:])
            os.fsync(fd)
        finally:
            os.close(fd)
    return {"status": "APPENDED_AND_FSYNCED", "event_id": event_id, "sha256": event_hash}

def _compact_spool(spool_path: Path, keep: list[dict[str, Any]]) -> None:
    spool_path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(
        prefix=".pending-", suffix=".compact.tmp", dir=str(spool_path.parent)
    )
    try:
        with os.fdopen(fd, "wb") as stream:
            for event in keep:
                stream.write(canonical(event).encode("utf-8") + b"\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, spool_path)
        try:
            dir_fd = os.open(str(spool_path.parent), os.O_RDONLY)
            try:
                os.fsync(dir_fd)
            finally:
                os.close(dir_fd)
        except OSError:
            pass
    finally:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass


def flush_spool(
    *, spool_path: Path, db_path: Path, agent: str, busy_timeout_ms: int = 5000,
    lease_path: Path | None = None, owner_pid: int | None = None,
    instance_id: str | None = None
) -> dict[str, Any]:
    with exclusive_spool_lock(spool_path):
        if lease_path is not None:
            if owner_pid is None or not instance_id:
                raise RuntimeError("SINGLE_WRITER_IDENTITY_REQUIRED")
            _assert_writer_lease(lease_path, owner_pid, instance_id)
        events = _load_lines(spool_path)
        if not events:
            return {"status": "NO_PENDING_QUEUE", "queued": 0, "committed": 0}
        if not db_path.exists() or db_path.is_symlink():
            return {"status": "PENDING_DATABASE_UNAVAILABLE", "queued": len(events), "committed": 0}
        connection = sqlite3.connect(str(db_path), timeout=max(0.5, busy_timeout_ms / 1000))
        acknowledged: set[str] = set()
        try:
            connection.execute(f"PRAGMA busy_timeout={int(busy_timeout_ms)}")
            connection.execute("PRAGMA synchronous=FULL")
            table = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='memory'"
            ).fetchone()
            if not table:
                return {"status": "PENDING_MEMORY_TABLE_NOT_READY", "queued": len(events), "committed": 0}
            connection.execute("BEGIN IMMEDIATE")
            for event in events:
                event_id = event["event_id"]
                row_agent = event.get("agent") or agent
                if not isinstance(row_agent, str) or not row_agent.strip():
                    raise RuntimeError("SPOOL_AGENT_MISSING:" + event_id)
                meta = canonical(event)
                text = str(event.get("text") or event.get("kind") or "event")
                created_at = str(event.get("created_at") or event.get("occurred_at") or "")
                if not created_at:
                    raise RuntimeError("SPOOL_EVENT_TIMESTAMP_MISSING:" + event_id)
                connection.execute(
                    "INSERT OR IGNORE INTO memory(agent,kind,text,meta,created_at,dedupe) VALUES(?,?,?,?,?,?)",
                    (row_agent, str(event["kind"]), text, meta, created_at, event_id)
                )
            connection.commit()

            for event in events:
                event_id = event["event_id"]
                row_agent = str(event.get("agent") or agent)
                row = connection.execute(
                    "SELECT meta FROM memory WHERE agent=? AND dedupe=?",
                    (row_agent, event_id)
                ).fetchone()
                if row is None:
                    raise RuntimeError("SPOOL_DB_READBACK_MISSING:" + event_id)
                try:
                    readback = json.loads(row[0])
                except Exception as error:
                    raise RuntimeError("SPOOL_DB_READBACK_INVALID:" + event_id) from error
                if readback != event:
                    raise RuntimeError("SPOOL_DB_READBACK_MISMATCH:" + event_id)
                acknowledged.add(event_id)
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

        remaining = [event for event in events if event["event_id"] not in acknowledged]
        _compact_spool(spool_path, remaining)
        return {
            "status": "PASS" if not remaining else "PARTIAL",
            "queued": len(events),
            "committed": len(acknowledged),
            "remaining": len(remaining),
            "acknowledged_event_ids": sorted(acknowledged)
        }



def _assert_writer_lease(lease_path: Path, owner_pid: int, instance_id: str) -> dict[str, Any]:
    if lease_path.is_symlink() or not lease_path.is_file():
        raise RuntimeError("SINGLE_WRITER_LEASE_MISSING")
    lease = json.loads(lease_path.read_text(encoding="utf-8"))
    if int(lease.get("pid", 0)) != owner_pid:
        raise RuntimeError("SINGLE_WRITER_PID_MISMATCH")
    if lease.get("instance_id") != instance_id:
        raise RuntimeError("SINGLE_WRITER_INSTANCE_MISMATCH")
    if lease.get("host") != socket.gethostname():
        raise RuntimeError("SINGLE_WRITER_HOST_MISMATCH")
    try:
        expiry = __import__("datetime").datetime.fromisoformat(str(lease.get("expires_at")))
    except Exception as error:
        raise RuntimeError("SINGLE_WRITER_LEASE_EXPIRY_INVALID") from error
    now = __import__("datetime").datetime.now(expiry.tzinfo)
    if expiry <= now:
        raise RuntimeError("SINGLE_WRITER_LEASE_EXPIRED")
    try:
        os.kill(owner_pid, 0)
    except PermissionError:
        pass
    except OSError as error:
        raise RuntimeError("SINGLE_WRITER_OWNER_PROCESS_NOT_ALIVE") from error
    return lease


def main() -> int:
    parser = argparse.ArgumentParser(description="00_GATE append-first spool sink")
    parser.add_argument("--mode", choices=("append-flush", "flush"), required=True)
    parser.add_argument("--spool-path", required=True)
    parser.add_argument("--db-path", required=True)
    parser.add_argument("--agent", required=True)
    parser.add_argument("--busy-timeout-ms", type=int, default=5000)
    parser.add_argument("--writer-lease", required=True)
    parser.add_argument("--owner-pid", required=True, type=int)
    parser.add_argument("--instance-id", required=True)
    args = parser.parse_args()
    lease = _assert_writer_lease(Path(args.writer_lease), args.owner_pid, args.instance_id)
    spool_path = Path(args.spool_path)
    db_path = Path(args.db_path)
    append_receipt = None
    if args.mode == "append-flush":
        event = json.load(sys.stdin)
        append_receipt = append_event(
            spool_path=spool_path,
            event=event,
            db_path=db_path,
            lease_path=Path(args.writer_lease),
            owner_pid=args.owner_pid,
            instance_id=args.instance_id
        )
    flush_receipt = flush_spool(
        spool_path=spool_path,
        db_path=db_path,
        agent=args.agent,
        busy_timeout_ms=args.busy_timeout_ms,
        lease_path=Path(args.writer_lease),
        owner_pid=args.owner_pid,
        instance_id=args.instance_id
    )
    result = {
        "schema": "HOME_SOL_SPOOL_SINK/1.0",
        "status": flush_receipt.get("status"),
        "append": append_receipt,
        "flush": flush_receipt,
        "db_path": str(db_path.resolve()),
        "spool_path": str(spool_path.resolve()),
        "writer_lease": {
            "pid": lease["pid"],
            "instance_id": lease["instance_id"],
            "expires_at": lease["expires_at"]
        }
    }
    print(json.dumps(result, ensure_ascii=False))
    return 0 if flush_receipt.get("status") in {"PASS", "NO_PENDING_QUEUE"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
