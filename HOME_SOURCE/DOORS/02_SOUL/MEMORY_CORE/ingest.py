#!/usr/bin/env python3
"""Append-only, source-bound JSONL importer for the SOL portable memory core.

Unknown speakers remain unresolved. Actor aliases are never merged automatically.
The exact source file and each JSONL record are hashed before content extraction.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def stable_id(prefix: str, *parts: str) -> str:
    raw = "\x1f".join(parts).encode("utf-8", errors="strict")
    return f"{prefix}_{hashlib.sha256(raw).hexdigest()[:24]}"


def open_db(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=5000")
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=FULL")
    return conn


def initialize(db_path: Path, schema_path: Path) -> None:
    if not schema_path.is_file():
        raise FileNotFoundError(f"Schema not found: {schema_path}")
    if db_path.is_file() and db_path.stat().st_size > 0:
        probe = sqlite3.connect(db_path)
        try:
            has_meta = probe.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='schema_meta'"
            ).fetchone()
            if has_meta:
                row = probe.execute(
                    "SELECT value FROM schema_meta WHERE key='schema_version'"
                ).fetchone()
                if row and row[0] != "1.1.0":
                    raise RuntimeError(
                        f"SCHEMA_VERSION_MISMATCH: found {row[0]}, expected 1.1.0. "
                        "Keep the older database unchanged; create a new database path and re-ingest verified raw sources."
                    )
        finally:
            probe.close()
    conn = open_db(db_path)
    try:
        conn.executescript(schema_path.read_text(encoding="utf-8"))
        try:
            conn.execute("CREATE VIRTUAL TABLE IF NOT EXISTS messages_fts USING fts5(message_id UNINDEXED, actor_id UNINDEXED, normalized_text)")
            conn.commit()
            fts_status = "AVAILABLE"
        except sqlite3.OperationalError:
            fts_status = "UNAVAILABLE_OPTIONAL"
        conn.execute("INSERT OR REPLACE INTO schema_meta(key,value) VALUES('fts5_status',?)", (fts_status,))
        conn.commit()
    finally:
        conn.close()


def extract_nodes(obj: Any) -> tuple[str | None, str | None, list[dict[str, Any]]]:
    """Return (conversation id, title, message candidates) without guessing actors."""
    if not isinstance(obj, dict):
        return None, None, []
    conv_id = obj.get("conversation_id") or obj.get("thread_id") or obj.get("id")
    title = obj.get("title") or obj.get("name")
    out: list[dict[str, Any]] = []
    mapping = obj.get("mapping")
    msgs = obj.get("messages")
    if isinstance(mapping, dict):
        for i, (node_id, node) in enumerate(mapping.items()):
            if isinstance(node, dict):
                message = node.get("message")
                if isinstance(message, dict):
                    message = dict(message)
                    message.setdefault("id", node_id)
                    message.setdefault("parent", node.get("parent"))
                    out.append({"ordinal": i, "node": message})
    elif isinstance(msgs, list):
        for i, m in enumerate(msgs):
            if isinstance(m, dict):
                out.append({"ordinal": i, "node": m})
    if not out and isinstance(obj.get("message"), dict):
        out.append({"ordinal": 0, "node": obj["message"]})
    return (str(conv_id) if conv_id is not None else None,
            str(title) if title is not None else None, out)


def get_speaker(node: dict[str, Any]) -> tuple[str, str]:
    author = node.get("author")
    if isinstance(author, dict):
        speaker = author.get("name") or author.get("role") or author.get("id") or "UNRESOLVED"
        role = author.get("role") or "UNRESOLVED"
        return str(speaker), str(role)
    speaker = node.get("speaker") or node.get("role") or node.get("from") or "UNRESOLVED"
    return str(speaker), str(node.get("role") or "UNRESOLVED")


def normalize_timestamp(value: Any) -> str | None:
    if value is None:
        return None
    try:
        if isinstance(value, (int, float)):
            return datetime.fromtimestamp(float(value), timezone.utc).isoformat(timespec="microseconds")
        raw = str(value).strip()
        if not raw:
            return None
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            return None
        return parsed.astimezone(timezone.utc).isoformat(timespec="microseconds")
    except (ValueError, OverflowError, OSError):
        return None


def get_text(node: dict[str, Any]) -> tuple[str | None, str]:
    content = node.get("content")
    if isinstance(content, dict):
        ctype = str(content.get("content_type") or content.get("type") or "structured")
        parts = content.get("parts")
        if isinstance(parts, list):
            chunks = []
            for part in parts:
                if isinstance(part, str):
                    chunks.append(part)
                elif part is not None:
                    chunks.append(json.dumps(part, ensure_ascii=False, sort_keys=True))
            return "\n".join(chunks), ctype
        return json.dumps(content, ensure_ascii=False, sort_keys=True), ctype
    if isinstance(content, str):
        return content, "text"
    if content is None:
        body = node.get("text") or node.get("body")
        return (str(body) if body is not None else None), "text"
    return json.dumps(content, ensure_ascii=False, sort_keys=True), "structured"


def import_jsonl(db_path: Path, file_path: Path, platform_id: str, source_ref: str,
                 actor_map_path: Path | None = None) -> dict[str, Any]:
    if not file_path.is_file():
        raise FileNotFoundError(f"Input source not found: {file_path}")
    raw_bytes = file_path.read_bytes()
    file_hash = sha256_bytes(raw_bytes)
    source_id = stable_id("SRC", platform_id, source_ref, file_hash)
    mapping: dict[str, str] = {}
    if actor_map_path:
        mapping = json.loads(actor_map_path.read_text(encoding="utf-8"))
        if not isinstance(mapping, dict):
            raise ValueError("Actor map must be a JSON object mapping exact speaker keys to actor IDs")

    conn = open_db(db_path)
    lines = raw_bytes.splitlines()
    imported_records = imported_messages = 0
    try:
        with conn:
            conn.execute("INSERT OR IGNORE INTO platforms(platform_id,provider_name,trust_state) VALUES(?,?,?)",
                         (platform_id, platform_id, "OBSERVED_UNVERIFIED"))
            conn.execute("""INSERT OR IGNORE INTO source_objects
              (source_id,platform_id,source_kind,source_locator,file_name,mime_type,byte_size,sha256,imported_at_utc,import_status,trust_state,raw_access_state)
              VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
              (source_id, platform_id, "JSONL_EXPORT", source_ref, file_path.name, "application/x-ndjson",
               len(raw_bytes), file_hash, now_utc(), "INGESTING", "OBSERVED_UNVERIFIED", "READ_AND_HASHED"))

            for ordinal, raw_line in enumerate(lines):
                if not raw_line.strip():
                    continue
                line_text = raw_line.decode("utf-8", errors="strict")
                line_hash = sha256_bytes(raw_line)
                raw_record_id = stable_id("RAW", source_id, str(ordinal), line_hash)
                try:
                    obj = json.loads(line_text)
                except json.JSONDecodeError:
                    obj = {"unparsed_line": line_text}
                conn.execute("""INSERT OR IGNORE INTO raw_records
                  (raw_record_id,source_id,record_ordinal,raw_payload,raw_payload_sha256,created_at_utc)
                  VALUES(?,?,?,?,?,?)""", (raw_record_id, source_id, ordinal, line_text, line_hash, now_utc()))
                imported_records += 1
                conv_id_raw, title, nodes = extract_nodes(obj)
                conv_key = conv_id_raw or stable_id("CONV", source_id, str(ordinal))
                conversation_id = stable_id("CONV", platform_id, conv_key)
                conn.execute("""INSERT OR IGNORE INTO conversations
                  (conversation_id,platform_id,source_id,platform_conversation_id,title_raw,trust_state)
                  VALUES(?,?,?,?,?,?)""", (conversation_id, platform_id, source_id, conv_key, title, "OBSERVED_UNVERIFIED"))
                for node_info in nodes:
                    node = node_info["node"]
                    node_ordinal = int(node_info["ordinal"])
                    speaker, role = get_speaker(node)
                    actor_id = mapping.get(speaker) or mapping.get(f"{role}:{speaker}")
                    if not actor_id:
                        actor_id = f"UNRESOLVED::{platform_id}::{role}::{speaker}"
                        conn.execute("""INSERT OR IGNORE INTO actors
                          (actor_id,entity_type,display_label,description,provenance_ref,trust_state,effective_trust_state,created_at_utc)
                          VALUES(?,?,?,?,?,?,?,?)""",
                          (actor_id, "UNRESOLVED_SPEAKER", speaker,
                           "Auto-created unresolved speaker bucket. Not an identity merge or canonical actor.",
                           source_ref, "OBSERVED_UNVERIFIED", "UNVERIFIED_PENDING_SOURCE_RECONCILIATION", now_utc()))
                    else:
                        exists = conn.execute("SELECT 1 FROM actors WHERE actor_id=?", (actor_id,)).fetchone()
                        if not exists:
                            raise ValueError(f"Actor map references unknown actor_id={actor_id!r}; add the actor to the registry first")
                    text_value, content_type = get_text(node)
                    raw_node = json.dumps(node, ensure_ascii=False, separators=(",", ":"), sort_keys=False)
                    node_hash = sha256_bytes(raw_node.encode("utf-8"))
                    node_id = str(node.get("id") or stable_id("MSG", conversation_id, str(node_ordinal), node_hash))
                    message_id = stable_id("MSG", source_id, conversation_id, node_id, str(node_ordinal))
                    timestamp = node.get("create_time") or node.get("timestamp") or node.get("created_at")
                    timestamp_raw = str(timestamp) if timestamp is not None else None
                    timestamp_utc = normalize_timestamp(timestamp)
                    conn.execute("""INSERT OR IGNORE INTO messages
                      (message_id,conversation_id,source_id,raw_record_id,parent_platform_message_id,source_ordinal,platform_message_id,
                       speaker_raw,role_raw,actor_id,timestamp_raw,timestamp_utc,content_type,raw_text,normalized_text,raw_payload_sha256,trust_state)
                      VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                      (message_id, conversation_id, source_id, raw_record_id,
                       str(node.get("parent")) if node.get("parent") is not None else None,
                       node_ordinal, node_id, speaker, role, actor_id, timestamp_raw, timestamp_utc, content_type,
                       text_value, text_value, node_hash, "OBSERVED_UNVERIFIED"))
                    imported_messages += 1
            conn.execute("UPDATE source_objects SET import_status='INGESTED' WHERE source_id=?", (source_id,))
            conn.execute("INSERT OR REPLACE INTO schema_meta(key,value) VALUES('last_ingest_at_utc',?)", (now_utc(),))
    finally:
        conn.close()
    return {"source_id": source_id, "sha256": file_hash, "bytes": len(raw_bytes),
            "jsonl_records": imported_records, "message_nodes": imported_messages,
            "status": "INGESTED_WITH_UNRESOLVED_ACTORS_PRESERVED"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p_init = sub.add_parser("init")
    p_init.add_argument("--db", required=True, type=Path)
    p_init.add_argument("--schema", type=Path, default=Path(__file__).with_name("schema.sql"))
    p_ingest = sub.add_parser("ingest-jsonl")
    p_ingest.add_argument("--db", required=True, type=Path)
    p_ingest.add_argument("--file", required=True, type=Path)
    p_ingest.add_argument("--platform", required=True)
    p_ingest.add_argument("--source-ref", required=True)
    p_ingest.add_argument("--actor-map", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "init":
            initialize(args.db, args.schema)
            print(json.dumps({"status":"INITIALIZED","db":str(args.db)}, ensure_ascii=False))
        else:
            result = import_jsonl(args.db, args.file, args.platform, args.source_ref, args.actor_map)
            print(json.dumps(result, ensure_ascii=False))
        return 0
    except Exception as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
