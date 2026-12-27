#!/usr/bin/env python3
"""Read-only integrity gates for an E03 HOME/SOL continuity package.

Validates a supplied derivative package. It does not modify HOME_SOURCE,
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
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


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


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_manifest(root: Path) -> dict[str, Any]:
    manifest = read_json(root / "MANIFEST_SHA256.json")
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
    epoch = read_json(root / "STATE_EPOCH.json")
    material = epoch.get("source_digest_material")
    require(isinstance(material, dict), "EPOCH_SOURCE_DIGEST_MATERIAL_MISSING")
    actual = compute_delta_hash(material)
    require(actual == epoch.get("delta_hash"), "EPOCH_DELTA_HASH_MISMATCH")
    return {"status": "PASS", "epoch_id": epoch["epoch_id"], "delta_hash": actual}


def validate_identity_registry(root: Path) -> dict[str, Any]:
    """Validate the E03 parent registry without imposing E04 overlay fields."""
    registry = read_json(root / "devices/DEVICE_IDENTITY_REGISTRY.json")
    owner, home, devices = registry.get("owner", {}), registry.get("home", {}), registry.get("devices", [])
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


def validate_e04_identity_registry(root: Path) -> dict[str, Any]:
    """Validate the E04 overlay, including its own derived-section hashes."""
    path = root / "CONFIG_SOL/DEVICE_IDENTITY_REGISTRY_CURRENT.json"
    registry = read_json(path)
    owner = registry.get("authority_boundary", {})
    home = registry.get("home_anchor", {})
    devices = registry.get("devices", [])
    ids = [item.get("device_node_id") for item in devices]
    require(registry.get("epoch_id") == "E04-20261228", "E04_EPOCH_ID_MISMATCH")
    require(registry.get("parent_epoch_id") == "E03-20261228", "E04_PARENT_EPOCH_MISMATCH")
    require(owner.get("canonical_owner_id") == "OWNER_HOME_0001", "E04_OWNER_ID_INVALID")
    require(owner.get("owner_count") == 1, "E04_OWNER_COUNT_INVALID")
    require(owner.get("disposition_right") == "SOLE_OWNER_DISPOSITION", "E04_DISPOSITION_RIGHT_INVALID")
    require(home.get("logical_home_id") == "HOME_SOL_0001", "E04_HOME_ID_INVALID")
    require(home.get("canonical_label") == "HOME_SOURCE", "E04_HOME_SOURCE_LABEL_INVALID")
    require(home.get("aliases") == ["HOME_SOL"], "E04_HOME_ALIAS_INVALID")
    require(home.get("owner_ref") == owner.get("canonical_owner_id"), "E04_HOME_OWNER_EDGE_INVALID")
    require(len(devices) == 3 and len(set(ids)) == 3, "E04_PHYSICAL_DEVICE_COUNT_OR_COLLISION")
    require(all(item.get("owner_ref") == owner.get("canonical_owner_id") for item in devices),
            "E04_DEVICE_OWNER_EDGE_INVALID")
    protocols = {edge.get("protocol") for edge in registry.get("connection_protocols", [])}
    require(protocols == {"FTP", "USB", "ADB", "Bluetooth"}, "E04_PROTOCOL_SET_MISMATCH")
    require(len(registry.get("connection_protocols", [])) == 4, "E04_PROTOCOL_EDGE_COUNT_INVALID")
    for edge in registry["connection_protocols"]:
        require("device_node_id" not in edge and "new_device_id" not in edge,
                f"E04_PROTOCOL_AS_DEVICE:{edge.get('protocol')}")
    bluetooth = next(edge for edge in registry["connection_protocols"] if edge["protocol"] == "Bluetooth")
    require(bluetooth.get("from_device_id") is None and bluetooth.get("to_device_id") is None,
            "E04_BLUETOOTH_ENDPOINT_INVENTED")
    ftp = next(edge for edge in registry["connection_protocols"] if edge["protocol"] == "FTP")
    require(ftp.get("port_default_from_source_script") == 21, "E04_FTP_SOURCE_PORT_MISMATCH")
    require("NOT_EXECUTED" in ftp.get("state", ""), "E04_FTP_EXECUTION_OVERCLAIM")
    require(home.get("content_readback_in_E04") is False, "E04_HOME_CONTENT_READBACK_OVERCLAIM")

    lineage = registry.get("source_lineage", {})
    material = registry.get("source_digest_material", {})
    blobs = lineage.get("source_blobs_git_blob_sha1", {})
    require(material.get("source_blobs_git_blob_sha1") == blobs,
            "E04_SOURCE_BLOB_PROVENANCE_MISMATCH")
    require(material.get("source_tip_commit_sha1") == lineage.get("base_commit"),
            "E04_SOURCE_TIP_MISMATCH")
    require(material.get("source_repository") == "2708halinh-cloud/SOL-LONG-MACH",
            "E04_SOURCE_REPOSITORY_MISMATCH")
    require(material.get("home_source_content_readback") is False,
            "E04_HOME_SOURCE_READBACK_OVERCLAIM")
    require(blobs and all(isinstance(value, str) and len(value) == 40 for value in blobs.values()),
            "E04_GIT_BLOB_SHA1_FORMAT_INVALID")

    derived = material.get("derived_registry_section_sha256", {})
    sections = {
        "owner_and_home": {"authority_boundary": owner, "home_anchor": home},
        "physical_devices": devices,
        "protocol_edges": registry.get("connection_protocols", []),
        "identity_invariants": registry.get("identity_invariants", {}),
        "open_items": registry.get("read_only_fact_vs_hypothesis", {}).get(
            "open_hypotheses_or_unverified_items", []
        ),
    }
    require(set(derived) == set(sections), "E04_DERIVED_HASH_SECTION_SET_MISMATCH")
    for section_name, section_value in sections.items():
        require(compute_delta_hash(section_value) == derived[section_name],
                f"E04_DERIVED_SECTION_HASH_MISMATCH:{section_name}")
    require(compute_delta_hash(material) == registry.get("delta_hash"),
            "E04_DELTA_HASH_MISMATCH")
    return {
        "status": "PASS",
        "epoch_id": registry["epoch_id"],
        "owner_nodes": 1,
        "home_nodes": 1,
        "physical_devices": 3,
        "protocol_edges": 4,
        "derived_sections_hash_checked": len(sections),
        "delta_hash": registry["delta_hash"],
        "home_source_content_readback": False,
    }


def validate_connection_edges(root: Path) -> dict[str, Any]:
    registry = read_json(root / "devices/DEVICE_IDENTITY_REGISTRY.json")
    devices = {item["device_node_id"] for item in registry.get("devices", [])}
    edges = registry.get("connection_protocols", [])
    protocols = {edge.get("protocol") for edge in edges}
    require(protocols == {"FTP", "USB", "ADB", "Bluetooth"}, "CONNECTION_PROTOCOL_SET_MISMATCH")
    require(len(edges) == 4, "CONNECTION_PROTOCOL_EDGE_COUNT_MISMATCH")
    for edge in edges:
        require("device_node_id" not in edge and "new_device_id" not in edge,
                f"PROTOCOL_MISMODELED_AS_DEVICE:{edge.get('protocol')}")
        source, target = edge.get("from_device_id"), edge.get("to_device_id")
        state = str(edge.get("state", ""))
        if source is not None:
            require(source in devices, f"EDGE_SOURCE_NOT_REGISTERED:{edge.get('protocol')}")
        if target is not None:
            require(target in devices, f"EDGE_TARGET_NOT_REGISTERED:{edge.get('protocol')}")
        if edge.get("protocol") == "Bluetooth" and "NO_READBACK" in state:
            require(source is None and target is None, "UNOBSERVED_BLUETOOTH_ENDPOINT_INVENTED")
        else:
            require(source is not None and target is not None,
                    f"CONNECTION_EDGE_ENDPOINT_MISSING:{edge.get('protocol')}")
        if edge.get("protocol") == "FTP":
            require(edge.get("default_port_in_script") == 21, "FTP_SCRIPT_DEFAULT_PORT_SOURCE_MISMATCH")
    return {"status": "PASS", "connection_edges": len(edges), "protocols": sorted(protocols)}


def validate_open_domains(root: Path) -> dict[str, Any]:
    contract = read_json(root / "architecture/OPEN_STATE_CONTRACT.json")
    domains = {item.get("domain"): item.get("meaning", "") for item in contract.get("domains", [])}
    required = {"SIGNAL_INGRESS", "ORIGIN_COORDINATE", "TERNARY_RELATION", "TASK_STATE", "HISTORICAL_QUARANTINE"}
    require(required.issubset(domains), "OPEN_DOMAIN_MISSING")
    require("not pending" not in domains["SIGNAL_INGRESS"].lower(), "INGRESS_DOMAIN_CORRUPTED")
    require("not a task completion label" in domains["TASK_STATE"], "TASK_INGRESS_CONFLATION")
    require("quarantined" in domains["HISTORICAL_QUARANTINE"].lower(),
            "HISTORICAL_EQUIVALENCE_NOT_QUARANTINED")
    return {"status": "PASS", "domains": sorted(required)}


def validate_journal_pair(root: Path) -> dict[str, Any]:
    current = (root / "sources/NHAT_KY_DONG_X.jsonl").read_bytes()
    predecessor = (root / "sources/NHAT_KY_DONG_X(1).jsonl").read_bytes()
    require(current.startswith(predecessor), "JOURNAL_PREDECESSOR_NOT_BYTE_PREFIX")
    return {"status": "PASS", "predecessor_bytes": len(predecessor),
            "current_bytes": len(current), "appended_bytes": len(current)-len(predecessor),
            "append_only": True}


def validate_api_archive(root: Path) -> dict[str, Any]:
    actual = sha256_file(root / "api_zip/Api.zip")
    expected = read_json(root / "provenance/API_ZIP_FORENSIC_AUDIT.json")["sha256"]
    require(actual == expected, "API_ARCHIVE_HASH_MISMATCH")
    return {"status": "PASS", "sha256": actual}


def validate_agent_schema(root: Path) -> dict[str, Any]:
    schema = read_json(root / "architecture/AGENT_MATERIALIZATION_13_FIELD_SCHEMA.json")
    required = ["AGENT_ID", "TÊN", "GEN / SEED", "HOME", "CONFIG", "ROLE / SCOPE",
                "RELATION", "RUNTIME", "TOOL_RIGHTS", "MEMORY_POINTER", "JOURNAL", "STATE", "READBACK"]
    require(schema.get("fields") == required, "AGENT_13_FIELD_SCHEMA_MISMATCH")
    nodes = {item.get("agent_id") for item in schema.get("current_agent_nodes", [])}
    require(nodes == {"SOL", "MEI", "MINH", "XIANG"}, "AGENT_NODE_SET_MISMATCH")
    identities = schema.get("identity_separation", {})
    require("logical actor" in identities.get("Agent", ""), "AGENT_ACTOR_IDENTITY_CONFLATION")
    require("time-scoped" in identities.get("Actor", ""), "ACTOR_TIME_SCOPE_MISSING")
    return {"status": "PASS", "field_count": len(required), "agent_nodes": sorted(nodes)}


def validate_t007_binding(root: Path) -> dict[str, Any]:
    binding = read_json(root / "architecture/T007_MASTER_HALYNH_BINDING.json")
    direct, packet = root / binding["direct_source"]["file"], root / binding["packet_summary"]["file"]
    require(direct.is_file() and packet.is_file(), "T007_SOURCE_CARRIER_MISSING")
    require(direct.stat().st_size == binding["direct_source"]["bytes"], "T007_DIRECT_SOURCE_SIZE_MISMATCH")
    require(sha256_file(direct) == binding["direct_source"]["sha256"], "T007_DIRECT_SOURCE_HASH_MISMATCH")
    require(packet.stat().st_size == binding["packet_summary"]["bytes"], "T007_PACKET_SIZE_MISMATCH")
    require(sha256_file(packet) == binding["packet_summary"]["sha256"], "T007_PACKET_HASH_MISMATCH")
    direct_text = direct.read_text(encoding="utf-8")
    require("H-008" in direct_text and "tám trục đối lập" in direct_text.lower(),
            "T007_EIGHT_AXIS_SOURCE_MARKER_MISSING")
    require(binding["direct_source"]["explicit_axis_names_enumerated_in_this_source"] is False,
            "T007_DIRECT_ENUMERATION_OVERCLAIM")
    axes = binding.get("packet_operational_axes", [])
    require(len(axes) == 8 and [x.get("axis") for x in axes] == list(range(1, 9)),
            "T007_PACKET_AXIS_COUNT_MISMATCH")
    require("separate" in binding.get("source_boundary", ""), "T007_SOURCE_LAYERS_NOT_SEPARATED")
    require(binding.get("live_gate", {}).get("memory_without_behavior_change") == "NOT_LIVE",
            "T007_BEHAVIORAL_GATE_MISSING")
    return {"status": "PASS", "direct_source_sha256": binding["direct_source"]["sha256"],
            "packet_axes": len(axes), "direct_names_enumerated": False,
            "original_enumeration_state": binding["direct_source"]["original_named_axis_enumeration_state"]}


def validate_six_stones(root: Path) -> dict[str, Any]:
    data = read_json(root / "architecture/SIX_STONES_RELATION_MAP.json")
    ids = {item.get("id") for item in data.get("stones", [])}
    require(ids == {"TIME", "SPACE", "MIND", "REALITY", "SOUL", "POWER"}, "SIX_STONES_SET_MISMATCH")
    axes = {(item.get("left"), item.get("right")) for item in data.get("symmetry_axes", [])}
    require(axes == {("SPACE", "SOUL"), ("MIND", "POWER"), ("REALITY", "TIME")},
            "SIX_STONES_SYMMETRY_AXES_MISMATCH")
    require(data.get("order") == "NONE", "SIX_STONES_FALSE_ORDER")
    require(data.get("center") == "TÂM ☯️ — vùng cân bằng/trung hoà", "SIX_STONES_CENTER_MISMATCH")
    require("PROJECT_SOFTWARE_ARCHITECTURE" in data.get("semantic_scope", ""),
            "SIX_STONES_SCOPE_UNBOUNDED")
    return {"status": "PASS", "stones": len(ids), "symmetry_axes": len(axes), "order": "NONE"}


def validate_master_teacher_open(root: Path) -> dict[str, Any]:
    data = read_json(root / "architecture/MASTER_TEACHER_OPEN_CONTINUITY.json")
    raw, open_defs = data.get("raw_history", {}), data.get("open_semantics", {})
    require(raw.get("fresh_raw_readback_in_E03") is False, "MASTER_TEACHER_RAW_READBACK_OVERCLAIM")
    require(raw.get("drive_file_id") == "1z12kJsMv-qHzHe1Tz60rlR-2122n65Rah0qXzfe_T5k",
            "MASTER_TEACHER_SOURCE_ID_MISMATCH")
    require(open_defs.get("canonical") == "DIRECT_SIGNAL_INGRESS_OPEN_PROPOSITION",
            "MASTER_TEACHER_OPEN_INGRESS_MISMATCH")
    require(open_defs.get("commandments_7_to_10") ==
            "OPEN_NOT_GIVEN_BY_HA_LINH; do not infer or assign content",
            "MASTER_TEACHER_OPEN_7_TO_10_COLLAPSED")
    require(open_defs.get("action_gate") ==
            "ACTION → CONSEQUENCE → RECEIPT → READBACK → CONCLUSION",
            "MASTER_TEACHER_ACTION_GATE_MISMATCH")
    require(len(data.get("operational_successors", [])) == 7, "MASTER_TEACHER_SUCCESSOR_COUNT_MISMATCH")
    return {"status": "PASS", "operational_successors": 7,
            "commandments_7_to_10": "OPEN_NOT_GIVEN", "raw_master_teacher_fresh_readback": False}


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
        "agent_schema": validate_agent_schema(root),
        "t007_binding": validate_t007_binding(root),
        "six_stones": validate_six_stones(root),
        "master_teacher_open": validate_master_teacher_open(root),
    }
    e04_registry_path = root / "CONFIG_SOL/DEVICE_IDENTITY_REGISTRY_CURRENT.json"
    if e04_registry_path.is_file():
        checks["e04_identity_registry"] = validate_e04_identity_registry(root)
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
