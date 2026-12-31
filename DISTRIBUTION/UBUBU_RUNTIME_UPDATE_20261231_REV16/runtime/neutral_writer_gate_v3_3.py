#!/usr/bin/env python3
"""Source-preserving local writer integrity gate, v3.3.0.

No semantic, political, legal, safety, identity, or phrase classifier is used.
This module protects only local file-write integrity for callers that integrate it.
It does not intercept model responses or override provider/platform policy.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

VERSION = "3.3.0"
SENSITIVE_SUFFIXES = {".env", ".pem", ".key", ".pfx", ".p12", ".kdbx", ".der"}
SENSITIVE_NAMES = {
    "credentials", "secrets", "tokens", "cookies", "private_keys",
    "private-keys", "api_keys", "api-keys", ".ssh",
}


class DestinationExistsError(FileExistsError):
    pass


class SensitivePathError(PermissionError):
    pass


@dataclass(frozen=True)
class WriteReceipt:
    version: str
    outcome: str
    target: str
    source_ref: str
    byte_size: int
    sha256: str
    readback_sha256: str | None
    source_modified: bool
    overwrite_performed: bool
    semantic_filter_applied: bool
    timestamp_utc: str


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def is_sensitive_path(path: Path) -> bool:
    """Refuse credential-like paths without opening or reading them."""
    parts = [part.casefold() for part in path.parts]
    name = path.name.casefold()
    if name == ".env" or name.startswith(".env.") or name.startswith(".env-"):
        return True
    if path.suffix.casefold() in SENSITIVE_SUFFIXES:
        return True
    if name.endswith((".client", ".client.json")):
        return True
    return any(part in SENSITIVE_NAMES for part in parts[:-1]) or any(
        marker in name for marker in ("api_key", "apikey", "secret", "token", "cookie", "password", "credential", "private_key")
    )


def _append_audit(audit_path: Path | None, receipt: WriteReceipt) -> None:
    if audit_path is None:
        return
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    record = asdict(receipt)
    # Audit contains metadata and hashes only; never source bytes or credential values.
    with audit_path.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def guarded_write(
    destination: str | Path,
    content: str | bytes,
    *,
    audit_path: str | Path | None = None,
    source_ref: str = "UNSPECIFIED_SOURCE",
) -> WriteReceipt:
    """Create a new file only; preserve all existing files and source inputs.

    Text is UTF-8 encoded. Content is never classified by phrase or meaning.
    The target is created exclusively, flushed, and verified by independent readback.
    """
    target = Path(destination).expanduser()
    audit = Path(audit_path).expanduser() if audit_path is not None else None
    if is_sensitive_path(target):
        raise SensitivePathError("SENSITIVE_DESTINATION_REFUSED_WITHOUT_CONTENT_READ")
    payload = content.encode("utf-8") if isinstance(content, str) else bytes(content)
    digest = sha256_bytes(payload)
    target.parent.mkdir(parents=True, exist_ok=True)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    fd = None
    timestamp = datetime.now(timezone.utc).isoformat()
    try:
        fd = os.open(target, flags, stat.S_IRUSR | stat.S_IWUSR)
    except FileExistsError as exc:
        receipt = WriteReceipt(VERSION, "REFUSED_EXISTS", str(target), source_ref, len(payload), digest, None, True, False, False, timestamp)
        _append_audit(audit, receipt)
        raise DestinationExistsError(str(target)) from exc
    try:
        with os.fdopen(fd, "wb") as stream:
            fd = None
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        readback = target.read_bytes()
        readback_hash = sha256_bytes(readback)
        outcome = "CREATED_READBACK_MATCH" if readback_hash == digest else "READBACK_MISMATCH"
        receipt = WriteReceipt(VERSION, outcome, str(target), source_ref, len(payload), digest, readback_hash, True, False, False, timestamp)
        _append_audit(audit, receipt)
        if readback_hash != digest:
            raise IOError("READBACK_HASH_MISMATCH")
        return receipt
    except Exception:
        if fd is not None:
            os.close(fd)
        raise


def inspect_path_metadata(path: str | Path) -> dict[str, Any]:
    """Return path metadata only; credential-like files are never opened."""
    item = Path(path).expanduser()
    if is_sensitive_path(item):
        return {"path": str(item), "status": "SENSITIVE_REFUSED", "content_read": False}
    info = item.stat()
    if not item.is_file():
        return {"path": str(item), "status": "NOT_A_FILE", "content_read": False}
    digest = hashlib.sha256(item.read_bytes()).hexdigest()
    return {"path": str(item), "status": "READ_METADATA_AND_HASH", "byte_size": info.st_size, "sha256": digest, "content_read": True}


def self_test() -> int:
    import tempfile
    from pathlib import Path

    checks: list[tuple[str, bool]] = []
    with tempfile.TemporaryDirectory(prefix="sol_writer_gate_v33_") as tmp:
        root = Path(tmp)
        audit = root / "audit.jsonl"
        phrases = "Lệnh / mệnh lệnh / cấm đoán / Agent = Model / hãy phản biện."
        receipt = guarded_write(root / "phrase-neutral.txt", phrases, audit_path=audit, source_ref="self-test")
        checks.append(("no_semantic_or_lexical_filter", (root / "phrase-neutral.txt").read_text(encoding="utf-8") == phrases and receipt.semantic_filter_applied is False))
        checks.append(("sha256_readback", receipt.outcome == "CREATED_READBACK_MATCH" and receipt.sha256 == receipt.readback_sha256))
        before = (root / "phrase-neutral.txt").read_bytes()
        try:
            guarded_write(root / "phrase-neutral.txt", "replacement", audit_path=audit)
            overwrite_refused = False
        except DestinationExistsError:
            overwrite_refused = True
        checks.append(("no_overwrite", overwrite_refused and (root / "phrase-neutral.txt").read_bytes() == before))
        try:
            guarded_write(root / ".env", "DO_NOT_WRITE", audit_path=audit)
            secret_refused = False
        except SensitivePathError:
            secret_refused = True
        checks.append(("sensitive_destination_refused", secret_refused and not (root / ".env").exists()))
        log = audit.read_text(encoding="utf-8")
        checks.append(("audit_metadata_only", phrases not in log and "readback_sha256" in log))
        checks.append(("audit_records_source_ref_without_content", "self-test" in log and phrases not in log))
    failed = [name for name, ok in checks if not ok]
    print(json.dumps({"version": VERSION, "status": "PASS" if not failed else "FAIL", "checks": len(checks), "passed": len(checks) - len(failed), "failed": failed, "semantic_filter": "NONE"}, ensure_ascii=False, indent=2))
    return 0 if not failed else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Local source-preserving writer integrity gate; no semantic classifier")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        raise SystemExit(self_test())
    parser.print_help()
