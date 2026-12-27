#!/usr/bin/env python3
"""Read-only integrity gates for a HOME/SOL continuity package.

This module validates a derived package. It does not modify HOME_SOURCE,
provider data, devices, accounts, services, or the source journal.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
from typing import Any


class IntegrityError(ValueError):
    """Raised when a continuity invariant is violated."""


def canonical_json(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def compute_delta_hash(source_digest_material: dict[str, Any]) -> str:
    return sha256_bytes(canonical_json(source_digest_material))


def require(condition: bool, message: str) -> None:
    if not condition:
        raise IntegrityError(message)


def safe_relative_path(value: str) -> PurePosixPath:
    path = PurePosixPath(value)
    require(not path.is_absolute(), f"MANIFEST_ABSOLUTE_PATH:{value}")
    require(".." not in path.parts, f"MANIFEST_PATH_TRAVERSAL:{value}")
    return path


def validate_manifest(root: Path) -> dict[str, Any]:
    manifest_path = root / "MANIFEST_SHA256.json"
    require(manifest_path.is_file(), "MANIFEST_MISSING")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    checked = 0
    for rel, expected in manifest.items():
        relative = safe_relative_path(rel)
        target = (root / Path(*relative.parts)).resolve()
        require(target.is_relative_to(root.resolve()), f"MANIFEST_PATH_ESCAPE:{rel}")
        require(target.is_file(), f"MANIFEST_FILE_MISSING:{rel}")
        require(target.stat().st_size == expected["bytes"], f"MANIFEST_SIZE_MISMATCH:{rel}")
        require(sha256_file(target) == expected["sha256"], f"MANIFEST_HASH_MISMATCH:{rel}")
        checked += 1
    return {"status": "PASS", "files_checked": checked}


def validate_epoch(root: Path) -> dict[str, Any]:
    epoch = json.loads((root / "STATE_EPOCH.json").read_text(encoding="utf-8"))
    material = epoch.get("source_digest_material")
    require(isinstance(material, dict), "EPOCH_SOURCE_DIGEST_MATERIAL_MISSING")
    actual = compute_delta_hash(material)
    require(actual == epoch.get("delta_hash"), "EPOCH_DELTA_HASH_MISMATCH")
    return {"status": "PASS", "epoch_id": epoch["epoch_id"], "delta_hash": actual}


def validate_identity_registry(root: Path) -> dict[str, Any]:
    registry = json.loads((root / "devices/DEVICE_IDENTITY_REGISTRY.json").read_text(encoding="utf-8"))
    owner = registry.get("owner", {})
    home = registry.get("home", {})
    devices = registry.get("devices", [])
    ids = [item.get("device_node_id") for item in devices]
    require(owner.get("canonical_owner_ref") == "OWNER_HOME_0001", "OWNER_NODE_ID_INVALID")
    require(owner.get("disposition_right") == "SOLE_OWNER_DISPOSITION", "OWNER_DISPOSITION_RIGHT_INVALID")
    require(owner.get("other_owner_nodes") == 0, "MULTIPLE_OWNER_NODES_DECLARED")
    require(home.get("logical_home_id") == "HOME_SOL_0001", "HOME_NODE_ID_INVALID")
    require(home.get("canonical_source_label") == "HOME_SOURCE", "HOME_SOURCE_NOT_CANONICAL_LABEL")
    require("HOME_SOL" in home.get("aliases", []), "HOME_SOL_ALIAS_MISSING")
    require(home.get("relation") == "SAME_LOGICAL_HOME_ANCHOR", "HOME_ALIAS_RELATION_INVALID")
    require(home.get("owner_ref") == owner.get("canonical_owner_ref"), "HOME_OWNER_EDGE_INVALID")
    require(len(devices) == 3, "PHYSICAL_DEVICE_COUNT_NOT_THREE")
    require(None not in ids and len(set(ids)) == 3, "DEVICE_NODE_ID_COLLISION")
    for device in devices:
        require(device.get("owner_ref") == owner.get("canonical_owner_ref"),
                f"DEVICE_OWNER_EDGE_INVALID:{device.get('device_node_id')}")
    return {"status": "PASS", "owner_nodes": 1, "home_nodes": 1, "physical_devices": 3}


def validate_connection_edges(root: Path) -> dict[str, Any]:
    registry = json.loads((root / "devices/DEVICE_IDENTITY_REGISTRY.json").read_text(encoding="utf-8"))
    devices = {item["device_node_id"] for item in registry.get("devices", [])}
    edges = registry.get("connection_protocols", [])
    protocols = {edge.get("protocol") for edge in edges}
    require(protocols == {"FTP", "USB", "ADB", "Bluetooth"}, "CONNECTION_PROTOCOL_SET_MISMATCH")
    require(len(edges) == 4, "CONNECTION_PROTOCOL_EDGE_COUNT_MISMATCH")
    for edge in edges:
        require("device_node_id" not in edge and "new_device_id" not in edge,
                f"PROTOCOL_MISMODELED_AS_DEVICE:{edge.get('protocol')}")
        source = edge.get("from_device_id")
        target = edge.get("to_device_id")
        state = str(edge.get("state", ""))
        if source is not None:
            require(source in devices, f"EDGE_SOURCE_NOT_REGISTERED:{edge.get('protocol')}")
        if target is not None:
            require(target in devices, f"EDGE_TARGET_NOT_REGISTERED:{edge.get('protocol')}")
        if edge.get("protocol") == "Bluetooth" and "NO_READBACK" in state:
            require(source is None and target is None,
                    "UNOBSERVED_BLUETOOTH_EDGE_MUST_NOT_INVENT_ENDPOINTS")
        else:
            require(source is not None and target is not None,
                    f"CONNECTION_EDGE_ENDPOINT_MISSING:{edge.get('protocol')}")
    return {"status": "PASS", "connection_edges": len(edges), "protocols": sorted(protocols)}


def validate_open_domains(root: Path) -> dict[str, Any]:
    contract = json.loads((root / "architecture/OPEN_STATE_CONTRACT.json").read_text(encoding="utf-8"))
    domains = {item.get("domain"): item.get("meaning", "") for item in contract.get("domains", [])}
    required = {"SIGNAL_INGRESS", "ORIGIN_COORDINATE", "TERNARY_RELATION", "TASK_STATE", "HISTORICAL_QUARANTINE"}
    require(required.issubset(domains), "OPEN_DOMAIN_MISSING")
    require("not pending" not in domains["SIGNAL_INGRESS"].lower(), "INGRESS_DOMAIN_CORRUPTED")
    require("not a task completion label" in domains["TASK_STATE"], "TASK_INGRESS_CONFLATION")
    require("quarantined" in domains["HISTORICAL_QUARANTINE"].lower(), "HISTORICAL_EQUIVALENCE_NOT_QUARANTINED")
    return {"status": "PASS", "domains": sorted(required)}


def validate_journal_pair(root: Path) -> dict[str, Any]:
    current = (root / "sources/NHAT_KY_DONG_X.jsonl").read_bytes()
    predecessor = (root / "sources/NHAT_KY_DONG_X(1).jsonl").read_bytes()
    require(current.startswith(predecessor), "JOURNAL_PREDECESSOR_NOT_BYTE_PREFIX")
    return {
        "status": "PASS",
        "predecessor_bytes": len(predecessor),
        "current_bytes": len(current),
        "appended_bytes": len(current) - len(predecessor),
        "append_only": True,
    }


def validate_api_archive(root: Path) -> dict[str, Any]:
    api_path = root / "api_zip/Api.zip"
    actual = sha256_file(api_path)
    expected = json.loads((root / "provenance/API_ZIP_FORENSIC_AUDIT.json").read_text(encoding="utf-8"))["sha256"]
    require(actual == expected, "API_ARCHIVE_HASH_MISMATCH")
    return {"status": "PASS", "sha256": actual}


def validate_package(root: Path) -> dict[str, Any]:
    root = root.resolve()
    checks = {
        "manifest": validate_manifest(root),
        "epoch": validate_epoch(root),
        "identity": validate_identity_registry(root),
        "connection_edges": validate_connection_edges(root),
        "open_domains": validate_open_domains(root),
        "journal_pair": validate_journal_pair(root),
        "api_archive": validate_api_archive(root),
    }
    return {"status": "PASS", "epoch_id": checks["epoch"]["epoch_id"], "checks": checks}


def reusable_prior_conclusion(prior_delta_hash: str, current_delta_hash: str) -> bool:
    """A prior conclusion is reusable only when the source+semantic digest is identical."""
    return bool(prior_delta_hash) and prior_delta_hash == current_delta_hash


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    validate = sub.add_parser("validate", help="Read-only package validation")
    validate.add_argument("package", type=Path)
    args = parser.parse_args(argv)
    try:
        result = validate_package(args.package)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (IntegrityError, OSError, KeyError, ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"status": "FAIL", "error_type": type(exc).__name__, "error": str(exc)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
