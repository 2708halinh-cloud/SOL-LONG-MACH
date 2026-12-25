#!/usr/bin/env python3
"""Cross-platform HOME_SOL bootloader. BIOS is immutable; state is single-root."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import os
import platform
import shutil
import signal
import socket
import sqlite3
import sys
import time
import tomllib
import uuid
from decimal import Decimal, localcontext
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

# Keep Vietnamese source paths and profile metadata intact on Windows consoles
# whose default code page cannot encode the full HOME_SOURCE namespace.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="backslashreplace")

SCHEMA_NAME = "SOC_AGENT_BIOS_PREFLIGHT/1.0"
DEFAULT_AGENT = "sol-cu-nho"


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def iso(dt: datetime | None = None) -> str:
    return (dt or utc_now()).isoformat()


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def atomic_write(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".pending-write")
    try:
        with temp.open("wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
        try:
            directory_fd = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
        except OSError:
            pass
    finally:
        try:
            temp.unlink(missing_ok=True)
        except OSError:
            pass


def find_gate_root(explicit: str | None) -> Path:
    if explicit:
        return Path(explicit).expanduser().resolve()
    configured = os.environ.get("HOSPOSIK_GATE_ROOT")
    if configured:
        return Path(configured).expanduser().resolve()
    home_source = os.environ.get("HOME_SOURCE_DIR")
    if home_source:
        return (
            Path(home_source).expanduser().resolve()
            / "00_GATE" / "HOME_SOL" / DEFAULT_AGENT
        )
    if os.environ.get("HOSPOSIK_ALLOW_REPO_GATE") == "1":
        return Path(__file__).resolve().parents[1]
    raise RuntimeError("HOME_SOURCE_DIR_OR_HOSPOSIK_GATE_ROOT_REQUIRED")


def ensure_real_directory(path: Path, *, create: bool = False) -> None:
    if create:
        path.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        raise RuntimeError("REQUIRED_DIRECTORY_MISSING:" + str(path))
    if path.is_symlink() or not path.is_dir():
        raise RuntimeError("DIRECTORY_NOT_REAL:" + str(path))


def validate_schema(value: Any, schema: dict[str, Any], path: str = "$") -> list[dict[str, str]]:
    errors: list[dict[str, str]] = []
    expected = schema.get("type")
    if expected == "object":
        if not isinstance(value, dict):
            return [{"path": path, "code": "TYPE_OBJECT_REQUIRED"}]
        required = schema.get("required", [])
        for key in required:
            if key not in value:
                errors.append({"path": f"{path}.{key}", "code": "REQUIRED"})
        properties = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            for key in value:
                if key not in properties:
                    errors.append({"path": f"{path}.{key}", "code": "ADDITIONAL_PROPERTY"})
        for key, child in properties.items():
            if key in value:
                errors.extend(validate_schema(value[key], child, f"{path}.{key}"))
    elif expected == "array":
        if not isinstance(value, list):
            return [{"path": path, "code": "TYPE_ARRAY_REQUIRED"}]
        if len(value) < schema.get("minItems", 0):
            errors.append({"path": path, "code": "MIN_ITEMS"})
        if schema.get("uniqueItems") and len({canonical_json(x) for x in value}) != len(value):
            errors.append({"path": path, "code": "DUPLICATE_ITEMS"})
        if "items" in schema:
            for index, child_value in enumerate(value):
                errors.extend(validate_schema(child_value, schema["items"], f"{path}[{index}]"))
    elif expected == "string":
        if not isinstance(value, str):
            return [{"path": path, "code": "TYPE_STRING_REQUIRED"}]
        if len(value) < schema.get("minLength", 0):
            errors.append({"path": path, "code": "MIN_LENGTH"})
        import re
        if "pattern" in schema and re.fullmatch(schema["pattern"], value) is None:
            errors.append({"path": path, "code": "PATTERN_MISMATCH"})
    elif expected == "integer":
        if isinstance(value, bool) or not isinstance(value, int):
            return [{"path": path, "code": "TYPE_INTEGER_REQUIRED"}]
        if value < schema.get("minimum", value) or value > schema.get("maximum", value):
            errors.append({"path": path, "code": "INTEGER_RANGE"})
    elif expected == "boolean":
        if not isinstance(value, bool):
            return [{"path": path, "code": "TYPE_BOOLEAN_REQUIRED"}]
    if "const" in schema and value != schema["const"]:
        errors.append({"path": path, "code": "CONST_MISMATCH"})
    if "enum" in schema and value not in schema["enum"]:
        errors.append({"path": path, "code": "ENUM_MISMATCH"})
    return errors


def generate_ai_genome(agent_name: str, offset: int = 0) -> dict[str, Any]:
    """Generate the deterministic SOL behavior genome from the requested Pythagoras seed."""
    if not isinstance(agent_name, str) or not agent_name.strip():
        raise ValueError("GENOME_AGENT_NAME_REQUIRED")
    if isinstance(offset, bool) or not isinstance(offset, int) or offset < 0:
        raise ValueError("GENOME_OFFSET_INVALID")
    with localcontext() as context:
        context.prec = 50
        pythagoras_const = Decimal(2).sqrt()
    digits = str(pythagoras_const).replace(".", "")
    seed_slice = digits[offset:offset + 12]
    if len(seed_slice) < 11 or not seed_slice.isdigit():
        raise RuntimeError("GENOME_SEED_SLICE_INCOMPLETE")

    temperature = round(0.1 + (int(seed_slice[0:3]) / 1000) * 0.8, 3)
    top_p = round(1 / math.sqrt(2) + (int(seed_slice[3:5]) / 1000), 3)
    raw_logic = int(seed_slice[5:7]) + 1
    raw_creativity = int(seed_slice[7:9]) + 1
    raw_discipline = int(seed_slice[9:11]) + 1
    norm = math.sqrt(raw_logic ** 2 + raw_creativity ** 2 + raw_discipline ** 2)
    vector = {
        "logic": round(raw_logic / norm, 4),
        "creativity": round(raw_creativity / norm, 4),
        "discipline": round(raw_discipline / norm, 4)
    }
    rounded_norm = math.sqrt(sum(component ** 2 for component in vector.values()))
    if not (0.1 <= temperature <= 0.9 and 0 < top_p <= 0.99):
        raise RuntimeError("GENOME_INFERENCE_METRICS_OUT_OF_RANGE")
    if abs(rounded_norm - 1.0) > 0.0002:
        raise RuntimeError("GENOME_L2_NORMALIZATION_FAILED")

    return {
        "genome_id": f"GEN_PYTH_{agent_name.upper()}",
        "agent_id": f"GEN_PYTH_{agent_name.upper()}",
        "schema": "SOL_PYTHAGORAS_GENOME/1.0",
        "kind": "deterministic_behavior_profile_not_model_weights",
        "pythagoras_anchor": str(pythagoras_const)[:18],
        "inference_metrics": {
            "temperature": temperature,
            "top_p": min(top_p, 0.99),
            "equilibrium_ratio": round(1 / math.sqrt(2), 6)
        },
        "personality_vector_L2": vector,
        "evidence": {
            "algorithm": "DECIMAL50_SQRT2_SEED",
            "seed_source": "Decimal(2).sqrt()",
            "seed_offset": offset,
            "seed_slice_sha256": sha256_bytes(seed_slice.encode("ascii")),
            "raw_vector_l2_norm": round(norm, 12),
            "rounded_vector_l2_norm": round(rounded_norm, 8),
            "verification": "PASS",
            "bootloader_sha256": sha256_file(Path(__file__).resolve()),
            "generated_at": iso()
        }
    }


def read_personalization_bios(root: Path) -> tuple[dict[str, Any], dict[str, Any], str, str]:
    sources_path = root / "bios" / "personalization_sources.json"
    profile_path = root / "bios" / "personalization_profile.json"
    for item in (sources_path, profile_path):
        if not item.is_file() or item.is_symlink():
            raise RuntimeError("PERSONALIZATION_BIOS_MISSING_OR_NOT_REGULAR:" + item.name)
    sources = json.loads(sources_path.read_text(encoding="utf-8"))
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    if sources.get("schema_version") != "1.0.0" or sources.get("agent_id") != DEFAULT_AGENT:
        raise RuntimeError("PERSONALIZATION_SOURCE_INDEX_SCHEMA_INVALID")
    if profile.get("schema_version") != "1.0.0" or profile.get("agent_id") != DEFAULT_AGENT:
        raise RuntimeError("PERSONALIZATION_PROFILE_SCHEMA_INVALID")
    entries = sources.get("sources")
    facts = profile.get("facts")
    if not isinstance(entries, list) or not entries or not isinstance(facts, list):
        raise RuntimeError("PERSONALIZATION_BIOS_COLLECTION_INVALID")
    refs = [item.get("source_ref") for item in entries if isinstance(item, dict)]
    if len(refs) != len(entries) or len(refs) != len(set(refs)):
        raise RuntimeError("PERSONALIZATION_SOURCE_REFS_MISSING_OR_DUPLICATED")
    for fact in facts:
        if not isinstance(fact, dict) or fact.get("category") not in {
            "addressing", "personality", "wishes", "language", "technical_patterns",
            "active_topics", "personal_context"
        }:
            raise RuntimeError("PERSONALIZATION_FACT_INVALID")
        if not isinstance(fact.get("source_ref"), str) or not fact["source_ref"].strip():
            raise RuntimeError("PERSONALIZATION_FACT_SOURCE_MISSING")
    return (
        sources, profile,
        sha256_file(sources_path),
        sha256_file(profile_path)
    )


def read_contract(root: Path) -> tuple[dict[str, Any], dict[str, Any], str, list[str]]:
    bios = root / "bios"
    ensure_real_directory(bios)
    contract_path = bios / "boot_contract.toml"
    schema_path = bios / "preflight_schema.json"
    manifest_path = bios / "checksums.sha256"
    for item in (contract_path, schema_path, manifest_path):
        if not item.is_file() or item.is_symlink():
            raise RuntimeError("BIOS_FILE_MISSING_OR_NOT_REGULAR:" + item.name)

    allowed_files = {
        "bios/boot_contract.toml",
        "bios/preflight_schema.json",
        "bios/personalization_sources.json",
        "bios/personalization_profile.json",
        "soc/bootloader.py",
        "soc/runtime.py",
        "soc/tool_runner.py",
        "soc/spool_sink.py",
        "soc/audit_gate.py",
        "soc/recovery_gate.py",
    }
    manifest: dict[str, str] = {}
    for raw in manifest_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        try:
            digest, name = line.split(None, 1)
        except ValueError as error:
            raise RuntimeError("CHECKSUM_MANIFEST_FORMAT_INVALID") from error
        name = name.strip().lstrip("*").replace("\\", "/")
        if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest.lower()):
            raise RuntimeError("CHECKSUM_VALUE_INVALID:" + name)
        parts = Path(name).parts
        if name not in allowed_files or len(parts) != 2 or parts[0] not in {"bios", "soc"}:
            raise RuntimeError("CHECKSUM_PATH_NOT_ALLOWED:" + name)
        if name in manifest:
            raise RuntimeError("CHECKSUM_DUPLICATE_ENTRY:" + name)
        manifest[name] = digest.lower()

    if set(manifest) != allowed_files:
        missing = sorted(allowed_files - set(manifest))
        extra = sorted(set(manifest) - allowed_files)
        raise RuntimeError("CHECKSUM_MANIFEST_INCOMPLETE_OR_DUPLICATED:" +
                           canonical_json({"missing": missing, "extra": extra}))

    for relative_name, expected_hash in manifest.items():
        target = root / Path(relative_name)
        if not target.is_file() or target.is_symlink():
            raise RuntimeError("CHECKSUM_TARGET_MISSING_OR_NOT_REGULAR:" + relative_name)
        actual_hash = sha256_file(target)
        if expected_hash != actual_hash:
            category = "BIOS" if relative_name.startswith("bios/") else "SOC"
            raise RuntimeError(category + "_HASH_MISMATCH:" + relative_name)

    actual_contract = sha256_file(contract_path)
    actual_schema = sha256_file(schema_path)

    with contract_path.open("rb") as stream:
        contract = tomllib.load(stream)
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    schema_errors = validate_schema(contract, schema)
    if schema_errors:
        raise RuntimeError("BIOS_SCHEMA_INVALID:" + canonical_json(schema_errors))

    contract_hash = sha256_bytes(contract_path.read_bytes())
    return contract, schema, contract_hash, sorted(manifest)


def resolve_relative(root: Path, value: str) -> Path:
    candidate = Path(value)
    if candidate.is_absolute():
        raise RuntimeError("BIOS_PATH_MUST_BE_RELATIVE:" + value)
    resolved = (root / candidate).resolve()
    try:
        resolved.relative_to(root.resolve())
    except ValueError as error:
        raise RuntimeError("BIOS_PATH_ESCAPES_GATE_ROOT:" + value) from error
    return resolved


def process_alive(pid: int) -> bool:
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

        # PROCESS_QUERY_LIMITED_INFORMATION. ERROR_ACCESS_DENIED means the
        # process exists but cannot be inspected by this token.
        handle = open_process(0x1000, False, int(pid))
        if not handle:
            return ctypes.get_last_error() == 5
        try:
            exit_code = wintypes.DWORD()
            if not get_exit_code(handle, ctypes.byref(exit_code)):
                return False
            return exit_code.value == 259  # STILL_ACTIVE
        finally:
            close_handle(handle)
    try:
        os.kill(pid, 0)
        return True
    except PermissionError:
        return True
    except OSError:
        return False


def verify_snapshot(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    if path.is_symlink() or not path.is_file():
        raise RuntimeError("LAST_GOOD_SNAPSHOT_NOT_REGULAR_FILE")
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict) or not isinstance(value.get("payload"), dict):
        raise RuntimeError("LAST_GOOD_SNAPSHOT_SCHEMA_INVALID")
    expected = value.get("sha256")
    actual = sha256_bytes(canonical_json(value["payload"]).encode("utf-8"))
    if not isinstance(expected, str) or expected != actual:
        raise RuntimeError("LAST_GOOD_SNAPSHOT_HASH_MISMATCH:WINDOWS_RECOVERY_REQUIRED")
    return value


def database_probe(db_path: Path, timeout_ms: int) -> dict[str, Any]:
    if not db_path.exists():
        return {"status": "NOT_CREATED_YET", "path": str(db_path), "wal_mode": None}
    if db_path.is_symlink() or not db_path.is_file():
        raise RuntimeError("WAL_DATABASE_NOT_REGULAR_FILE")
    connection = sqlite3.connect(str(db_path), timeout=max(0.5, timeout_ms / 1000))
    try:
        connection.execute(f"PRAGMA busy_timeout={int(timeout_ms)}")
        integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
        journal_mode = connection.execute("PRAGMA journal_mode").fetchone()[0]
        if integrity != "ok":
            raise RuntimeError("SQLITE_INTEGRITY_CHECK_FAILED:" + str(integrity))
        if str(journal_mode).lower() != "wal":
            raise RuntimeError("SQLITE_WAL_MODE_REQUIRED:" + str(journal_mode))
        table = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='memory'"
        ).fetchone()
        last_id = None
        last_event_id = None
        event_count = 0
        if table:
            row = connection.execute("SELECT COALESCE(MAX(id),0), COUNT(*) FROM memory").fetchone()
            last_id = int(row[0])
            event_count = int(row[1])
            cursor = connection.execute(
                "SELECT dedupe, meta FROM memory ORDER BY id DESC LIMIT 1"
            ).fetchone()
            if cursor:
                envelope = None
                try:
                    envelope = json.loads(cursor[1])
                except (TypeError, json.JSONDecodeError):
                    envelope = None
                last_event_id = (
                    envelope.get("event_id") if isinstance(envelope, dict)
                    else None
                ) or cursor[0]
        def table_count(name: str) -> int | None:
            exists = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                (name,)
            ).fetchone()
            if not exists:
                return None
            return int(connection.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0])
        return {
            "status": "PASS",
            "integrity_check": integrity,
            "journal_mode": str(journal_mode).lower(),
            "last_memory_id": last_id,
            "last_event_id": last_event_id,
            "event_count": event_count,
            "profile_fact_count": table_count("profile_facts"),
            "location_snapshot_count": table_count("location_context"),
            "session_snapshot_count": table_count("session_bootstraps"),
            "agent_count": table_count("agents"),
            "message_count": table_count("messages")
        }
    finally:
        connection.close()


def load_spool_module(root: Path):
    module_path = root / "soc" / "spool_sink.py"
    spec = importlib.util.spec_from_file_location("sol_00_gate_spool_sink", module_path)
    if spec is None or spec.loader is None:
        raise RuntimeError("SPOOL_SINK_MODULE_NOT_LOADABLE")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write_lease(
    path: Path, *, pid: int, instance_id: str, session_id: str | None, ttl_sec: int
) -> dict[str, Any]:
    now = utc_now()
    expires = now + timedelta(seconds=ttl_sec)
    host = socket.gethostname()
    current = {}
    if path.exists():
        if path.is_symlink() or not path.is_file():
            raise RuntimeError("LEASE_FILE_NOT_REGULAR")
        current = json.loads(path.read_text(encoding="utf-8"))
        current_instance = current.get("instance_id")
        current_pid = int(current.get("pid", 0))
        current_host = current.get("host")
        try:
            current_expiry = datetime.fromisoformat(str(current.get("expires_at")))
        except Exception:
            current_expiry = now - timedelta(seconds=1)
        same_owner = (
            current_instance == instance_id
            and current_pid == pid
            and current_host == host
        )
        owner_alive = current_host == host and process_alive(current_pid)
        if not same_owner and current_expiry > now and owner_alive:
            raise RuntimeError("LEASE_HELD_BY_ACTIVE_INSTANCE")
        if not same_owner and current_expiry > now and current_host != host:
            raise RuntimeError("LEASE_HELD_BY_REMOTE_INSTANCE")
    same_owner = (
        current.get("instance_id") == instance_id
        and int(current.get("pid", 0)) == pid
        and current.get("host") == host
    )
    lease = {
        "schema": "HOME_SOL_SESSION_LEASE/1.0",
        "pid": pid,
        "instance_id": instance_id,
        "host": host,
        "platform": platform.platform(),
        "session_id": session_id if session_id is not None else current.get("session_id"),
        "created_at": current.get("created_at") if same_owner else iso(now),
        "updated_at": iso(now),
        "expires_at": iso(expires),
        "ttl_sec": ttl_sec
    }
    atomic_write(path, (json.dumps(lease, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    readback = json.loads(path.read_text(encoding="utf-8"))
    if readback.get("instance_id") != instance_id or readback.get("pid") != pid:
        raise RuntimeError("LEASE_READBACK_MISMATCH")
    return lease


def update_snapshot(
    path: Path, *, contract_hash: str, agent_id: str, session_id: str | None,
    db_probe: dict[str, Any], spool_probe: dict[str, Any],
    genome: dict[str, Any] | None = None,
    personalization: dict[str, Any] | None = None
) -> dict[str, Any]:
    payload = {
        "schema": "HOME_SOL_LAST_GOOD_SNAPSHOT/1.0",
        "agent_id": agent_id,
        "session_id": session_id,
        "captured_at": iso(),
        "bios_contract_sha256": contract_hash,
        "database": db_probe,
        "event_cursor": {
            "last_memory_id": db_probe.get("last_memory_id"),
            "last_event_id": db_probe.get("last_event_id"),
            "event_count": db_probe.get("event_count", 0)
        },
        "spool": spool_probe,
        "genome": genome,
        "personalization": personalization,
        "restore_policy": "WINDOWS_RECOVERY_FULL_REPLACE",
        "backup_slots": 1
    }
    receipt = {
        "payload": payload,
        "sha256": sha256_bytes(canonical_json(payload).encode("utf-8"))
    }
    atomic_write(path, (json.dumps(receipt, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    readback = verify_snapshot(path)
    if readback is None or readback.get("sha256") != receipt["sha256"]:
        raise RuntimeError("LAST_GOOD_SNAPSHOT_READBACK_MISMATCH")
    return readback


def verify_snapshot_against_database(
    snapshot: dict[str, Any] | None,
    database: dict[str, Any]
) -> None:
    if snapshot is None:
        return
    payload = snapshot.get("payload", {})
    prior_db = payload.get("database", {})
    prior_cursor = payload.get("event_cursor", {})
    current_id = int(database.get("last_memory_id") or 0)
    prior_id = int(prior_cursor.get("last_memory_id") or prior_db.get("last_memory_id") or 0)
    if prior_id > current_id:
        raise RuntimeError("SNAPSHOT_CURSOR_AHEAD_OF_DATABASE:WINDOWS_RECOVERY_REQUIRED")
    if prior_id == current_id:
        prior_event = prior_cursor.get("last_event_id") or prior_db.get("last_event_id")
        current_event = database.get("last_event_id")
        if prior_event and prior_event != current_event:
            raise RuntimeError("SNAPSHOT_EVENT_ID_MISMATCH:WINDOWS_RECOVERY_REQUIRED")
    for key in ("event_count", "profile_fact_count", "location_snapshot_count", "session_snapshot_count", "agent_count", "message_count"):
        prior_count = prior_db.get(key)
        current_count = database.get(key)
        if prior_count is not None and current_count is not None and int(prior_count) > int(current_count):
            raise RuntimeError("SNAPSHOT_DATABASE_WATERMARK_REGRESSED:" + key + ":WINDOWS_RECOVERY_REQUIRED")
        if prior_count is not None and current_count is None:
            raise RuntimeError("SNAPSHOT_DATABASE_SCHEMA_REGRESSED:" + key + ":WINDOWS_RECOVERY_REQUIRED")


def run_boot(
    *, root_arg: str | None, mode: str, session_id: str | None,
    pid: int | None, instance_id: str | None
) -> dict[str, Any]:
    root = find_gate_root(root_arg)
    ensure_real_directory(root)
    contract, _schema, contract_hash, checksum_files = read_contract(root)
    source_index, profile_seed, source_index_hash, profile_seed_hash = read_personalization_bios(root)
    ensure_real_directory(root / "soc")
    agent_id = contract["agent_id"]
    paths = contract["paths"]
    state_dir = resolve_relative(root, paths["state_dir"])
    spool_dir = resolve_relative(root, paths["spool_dir"])
    db_path = resolve_relative(root, paths["wal_db_path"])
    if state_dir != root / "state" or db_path != state_dir / "memory.sqlite":
        raise RuntimeError("SINGLE_CANONICAL_STATE_PATH_REQUIRED")
    if spool_dir != state_dir / "spool":
        raise RuntimeError("SINGLE_CANONICAL_SPOOL_PATH_REQUIRED")

    if mode != "preflight":
        ensure_real_directory(state_dir, create=True)
        ensure_real_directory(spool_dir, create=True)
    else:
        for candidate in (state_dir, spool_dir):
            if candidate.exists():
                ensure_real_directory(candidate)

    probe_path = state_dir if state_dir.exists() else root
    usage = shutil.disk_usage(probe_path)
    free_mb = int(usage.free // (1024 * 1024))
    min_free = int(contract["storage"]["min_free_mb"])
    warnings: list[dict[str, Any]] = []
    if free_mb < min_free:
        warnings.append({
            "code": "FREE_SPACE_BELOW_MINIMUM",
            "free_mb": free_mb,
            "required_mb": min_free
        })

    lease = None
    if mode in {"startup", "session", "heartbeat", "checkpoint"}:
        lease_pid = pid if pid is not None else os.getpid()
        lease_instance = instance_id or os.environ.get("HOSPOSIK_INSTANCE_ID") or str(uuid.uuid4())
        lease = write_lease(
            state_dir / "lease.json",
            pid=lease_pid,
            instance_id=lease_instance,
            session_id=session_id,
            ttl_sec=int(contract["limits"]["lease_ttl_sec"])
        )

    snapshot_path = state_dir / "last_good_snapshot.json"
    previous_snapshot = verify_snapshot(snapshot_path) if snapshot_path.exists() else None
    spool_probe = {"status": "NO_PENDING_QUEUE", "queued": 0, "committed": 0}

    # The process lease has been established before recovery replays pending events.
    if mode in {"startup", "session", "checkpoint"} and db_path.exists():
        spool_module = load_spool_module(root)
        spool_probe = spool_module.flush_spool(
            spool_path=spool_dir / "pending.jsonl",
            db_path=db_path,
            agent=agent_id,
            busy_timeout_ms=int(contract["storage"]["busy_timeout_ms"]),
            lease_path=state_dir / "lease.json",
            owner_pid=int((lease or {}).get("pid", pid or os.getpid())),
            instance_id=str((lease or {}).get("instance_id", instance_id or os.environ.get("HOSPOSIK_INSTANCE_ID", "")))
        )

    db_probe = database_probe(db_path, int(contract["storage"]["busy_timeout_ms"]))
    verify_snapshot_against_database(previous_snapshot, db_probe)

    snapshot = previous_snapshot
    genome = None
    if mode in {"startup", "session", "checkpoint"}:
        genome = generate_ai_genome("SOL_CU_NHO", offset=2)
        snapshot = update_snapshot(
            snapshot_path,
            contract_hash=contract_hash,
            agent_id=agent_id,
            session_id=session_id if session_id is not None else (lease or {}).get("session_id"),
            db_probe=db_probe,
            spool_probe=spool_probe,
            genome=genome,
            personalization={
                "source_index_sha256": source_index_hash,
                "profile_seed_sha256": profile_seed_hash,
                "source_count": len(source_index["sources"]),
                "profile_fact_seed_count": len(profile_seed["facts"]),
                "content_fetch_status": "POINTERS_VERIFIED_FETCH_RECEIPTS_REQUIRED"
            }
        )

    status = "DEGRADED" if warnings else "READY"
    if warnings and not contract["model_routing"]["allow_degraded_boot"]:
        raise RuntimeError("DEGRADED_BOOT_NOT_ALLOWED:" + canonical_json(warnings))

    return {
        "schema": SCHEMA_NAME,
        "status": status,
        "binary_result": 1 if status in {"READY", "DEGRADED"} else 0,
        "mode": mode,
        "agent_id": agent_id,
        "role": contract["role"],
        "rhythm_profile": contract["rhythm_profile"],
        "genome": genome,
        "personalization_bios": {
            "source_index_sha256": source_index_hash,
            "profile_seed_sha256": profile_seed_hash,
            "sources": source_index,
            "profile_seed": profile_seed,
            "content_fetch_status": "POINTERS_VERIFIED_FETCH_RECEIPTS_REQUIRED"
        },
        "root": str(root),
        "bios": {
            "contract_sha256": contract_hash,
            "verified_files": checksum_files,
            "read_only": contract["security"]["read_only_bios"]
        },
        "resolved_paths": {
            "state_dir": str(state_dir),
            "spool_dir": str(spool_dir),
            "wal_db_path": str(db_path)
        },
        "storage": {
            "free_mb": free_mb,
            "minimum_free_mb": min_free,
            "database": db_probe
        },
        "spool": spool_probe,
        "lease": lease,
        "last_good_snapshot": snapshot,
        "session": {
            "session_id": session_id if session_id is not None else (lease or {}).get("session_id"),
            "reloaded_from_single_state_root": True,
            "source_reload_required": contract["boot_policy"]["require_source_reload"],
            "source_index_verified": True,
            "profile_seed_verified": True,
            "source_content_fetched_by_this_bootloader": False
        },
        "security": contract["security"],
        "model_routing": contract["model_routing"],
        "boot_policy": contract["boot_policy"],
        "recovery_policy": contract["recovery_policy"],
        "warnings": warnings
    }

def release_lease(root_arg: str | None, instance_id: str | None, pid: int | None) -> dict[str, Any]:
    root = find_gate_root(root_arg)
    lease_path = root / "state" / "lease.json"
    if not lease_path.exists():
        return {"status": "NO_LEASE"}
    lease = json.loads(lease_path.read_text(encoding="utf-8"))
    if lease.get("instance_id") != instance_id or int(lease.get("pid", 0)) != int(pid or 0):
        raise RuntimeError("LEASE_OWNER_MISMATCH")
    lease_path.unlink()
    return {"status": "LEASE_RELEASED", "instance_id": instance_id, "pid": pid}


def main() -> int:
    parser = argparse.ArgumentParser(description="HOME_SOL 00_GATE Windows-style bootloader")
    parser.add_argument("--root")
    parser.add_argument("--mode", choices=("preflight", "startup", "session", "heartbeat", "checkpoint", "release"), default="preflight")
    parser.add_argument("--session-id")
    parser.add_argument("--pid", type=int)
    parser.add_argument("--instance-id")
    args = parser.parse_args()
    try:
        if args.mode == "release":
            result = release_lease(args.root, args.instance_id, args.pid)
        else:
            result = run_boot(
                root_arg=args.root,
                mode=args.mode,
                session_id=args.session_id,
                pid=args.pid,
                instance_id=args.instance_id
            )
        print(json.dumps(result, ensure_ascii=False))
        return 0 if result.get("binary_result", 1) == 1 else 2
    except Exception as error:
        result = {
            "schema": SCHEMA_NAME,
            "status": "BLOCKED",
            "binary_result": 0,
            "mode": args.mode,
            "raw_error_type": type(error).__name__,
            "raw_error": str(error),
            "recovery_required": "WINDOWS_RECOVERY_FULL_REPLACE" in str(error)
        }
        print(json.dumps(result, ensure_ascii=False), file=sys.stdout)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
