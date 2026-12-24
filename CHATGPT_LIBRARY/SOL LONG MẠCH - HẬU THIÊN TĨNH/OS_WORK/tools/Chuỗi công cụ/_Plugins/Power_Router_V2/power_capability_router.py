#!/usr/bin/env python3
"""SOL Power Router v2: source-bound route discovery in current Chuỗi công cụ tree."""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import unicodedata
from pathlib import Path

ROOT_REL = "CHATGPT_LIBRARY/SOL LONG MẠCH - HẬU THIÊN TĨNH/OS_WORK/tools"
REGISTRY = "Chuỗi công cụ/_Plugins/Power_Router_V2/POWER_CAPABILITY_ROUTES_V2.json"
LEGACY = "Chuỗi công cụ/_Plugins/Legacy_Plugins/power_router.py"
SKILL_POLICY = "SKILL_PRIORITY_POLICY_CURRENT.json"


# Route discovery is deliberately independent of any personal device.
# Individual capability actions declare their own carrier requirements in the registry.
WINDOWS_HYPERV_GATE_PROFILE = "Chuỗi công cụ/_Plugins/Power_Router_V2/SOL_WIN11_HYPERV_GATE.json"

def inspect_windows_hyperv_gate(tools_root: Path, *, now=None) -> dict:
    """Read a Windows target hypothesis; never connect, modify routes or assert liveness."""
    import ipaddress
    from datetime import datetime, timezone
    root = tools_root.resolve()
    path = root / WINDOWS_HYPERV_GATE_PROFILE
    if path.is_symlink() or not path.resolve().is_relative_to(root):
        raise ValueError("WINDOWS_TARGET_PROFILE_UNTRUSTED_PATH")
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema") != "SOL_WINDOWS_TARGET_ROUTING_PROFILE/1.0" or data.get("alias") != "SOL_WIN11_HYPERV_GATE":
        raise ValueError("WINDOWS_TARGET_PROFILE_INVALID")
    if data.get("target", {}).get("computer_name") != "DESKTOP-86ITNQ4":
        raise ValueError("WINDOWS_TARGET_HOST_MISMATCH")
    links = {link["id"]: link for link in data.get("links", [])}
    if set(links) != {"remote_ndis", "hyperv_vethernet"}:
        raise ValueError("WINDOWS_TARGET_LINKS_INVALID")
    uplink, hyperv = links["remote_ndis"], links["hyperv_vethernet"]
    for link in (uplink, hyperv):
        net = ipaddress.ip_interface(f'{link["reported_ipv4"]}/{link["prefix_length"]}')
        if not net.ip.is_private:
            raise ValueError("WINDOWS_TARGET_NETWORK_NOT_PRIVATE")
    if uplink.get("mode") != "DHCP" or ipaddress.ip_address(uplink["reported_gateway"]) not in ipaddress.ip_network(
        f'{uplink["reported_ipv4"]}/{uplink["prefix_length"]}', strict=False
    ):
        raise ValueError("WINDOWS_TARGET_UPLINK_INVALID")
    if hyperv.get("reported_gateway") is not None:
        raise ValueError("WINDOWS_TARGET_HYPERV_GATEWAY_FORBIDDEN")
    instant = now if now is not None else datetime.now(timezone.utc)
    if instant.tzinfo is None:
        raise ValueError("WINDOWS_TARGET_CLOCK_TZ_REQUIRED")
    lease_expired = instant >= datetime.fromisoformat(uplink["dhcp_lease_expiry_local"])
    return {
        "alias": data["alias"],
        "target_host": data["target"]["computer_name"],
        "state": "ASSUMPTION_ONLY_NO_WINDOWS_READBACK",
        "ndis_ipv4_last_reported": uplink["reported_ipv4"],
        "ndis_lease_expired": lease_expired,
        "ndis_current_recheck_required": True,
        "hyperv_ipv4_last_reported": hyperv["reported_ipv4"],
        "hyperv_gateway": None,
        "service_ids": data["services"]["background_service_ids"],
        "services_verified": False,
        "qemu_verified": False,
        "action_executed": False,
        "next": "VALIDATE_WINDOWS_EXACT_HOST_AND_NETWORK_READ_ONLY",
        "script": data["preflight"],
    }


def normalize(s: str) -> str:
    s = unicodedata.normalize("NFD", str(s).casefold().replace("đ", "d"))
    return "".join(ch for ch in s if unicodedata.category(ch) != "Mn")


def select_skill_priority(entry: str, policy: dict) -> int | None:
    """Apply personal-first and legacy-platform-last in SOL selection."""
    if entry in policy.get("blocked_exact_skill_uris", ()):
        return None
    if any(entry.startswith(p) for p in policy.get("blocked_tool_namespace_prefixes", ())):
        return None
    if entry in policy.get("protected_exact_skill_uris", ()):
        return 0
    if any(entry.startswith(p) for p in policy.get("protected_personal_skill_uri_prefixes", ())):
        return 0
    if any(entry.startswith(p) for p in policy.get("lowest_priority_platform_skill_uri_prefixes", ())):
        return 99
    return 20


def load(repo_root: Path):
    repo = repo_root.resolve()
    tools = (repo / ROOT_REL).resolve()
    if not tools.is_relative_to(repo) or not tools.is_dir():
        raise ValueError("TOOLS_ROOT_MISSING_OR_ESCAPES_REPO")
    source = tools / REGISTRY
    if source.is_symlink():
        raise ValueError("REGISTRY_SYMLINK_REFUSED")
    info = json.loads(source.read_text(encoding="utf-8"))
    if info.get("schema") != "SOL_POWER_CAPABILITY_ROUTER/2.0":
        raise ValueError("REGISTRY_SCHEMA_INVALID")
    legacy = None
    back_verified = False
    if (tools / LEGACY).is_file() and (tools / info["prior_router"]).is_file():
        spec = importlib.util.spec_from_file_location("sol_original_power_router", tools / LEGACY)
        legacy = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(legacy)
        _, parent, back = legacy.load(repo)
        if back.get("target", {}).get("name") != "_Plugins":
            raise ValueError("RETURN_EDGE_NOT_PLUGINS")
        if info.get("return_pointer") != parent.get("terminal_back_edge"):
            raise ValueError("REGISTRY_BACK_EDGE_MISMATCH")
        back_verified = True
    ids = [x["id"] for x in info["capabilities"]]
    if len(ids) != len(set(ids)):
        raise ValueError("DUPLICATE_CAPABILITY_ID")
    return repo, tools, info, legacy, back_verified


def route(task: str, repo_root: Path) -> dict:
    if not isinstance(task, str) or not task.strip():
        raise ValueError("TASK_REQUIRED")
    repo, tools, info, legacy, back_verified = load(repo_root)
    policy_path = tools / SKILL_POLICY
    policy = json.loads(policy_path.read_text(encoding="utf-8"))
    if policy.get("schema") != "SOL_SKILL_PRIORITY_POLICY/1.0":
        raise ValueError("SKILL_PRIORITY_POLICY_SCHEMA_INVALID")
    normalized = normalize(task)
    choices = []
    for cap in info["capabilities"]:
        tier = select_skill_priority(str(cap["entry"]), policy)
        if tier is None:
            continue
        hits = [word for word in cap["aliases"] if re.search(
            r"(?<!\w)" + re.escape(normalize(word)) + r"(?!\w)", normalized
        )]
        if not hits:
            continue
        known_portals = {
            "skills": "Chuỗi công cụ/_Kỹ năng",
            "mcps": "Chuỗi công cụ/_MCPs",
            "tools": "Chuỗi công cụ/_Dụng cụ",
            "app_browser": "Chuỗi công cụ/_App_Browser",
            "devops": "Chuỗi công cụ/_MCPs",
            "storage": "Chuỗi công cụ/_Plugins",
        }
        portal = known_portals.get(cap["group"])
        if not portal:
            raise ValueError("UNKNOWN_CATEGORY:" + cap["group"])
        portal_exists = (tools / portal).is_dir()
        if back_verified and not portal_exists:
            raise ValueError("CATEGORY_PORTAL_MISSING:" + cap["group"])
        choices.append({
            "capability_id": cap["id"], "matched_aliases": hits,
            "score": max(len(normalize(x)) for x in hits),
            "user_skill_priority_tier": tier,
            "category_portal": portal, "portal_found_in_carrier": portal_exists,
            "kind": cap["kind"],
            "source_or_tool_ref": cap["entry"], "next_probe": cap["next"],
            "required_carrier": cap.get("required_carrier", "INDEPENDENT_PROVIDER"),
            "personal_device_required": cap.get("personal_device_required") is True,
            "provider_callable_verified_this_run": False,
            **({"route_state": cap["state"],
                "authorization_requirement": cap["authorization"],
                "local_host": cap["target_host"],
                "local_workspace": cap["target_local_workspace"],
                "preflight": cap["read_only_preflight"]}
               if cap["id"] == "vscode-remote-tunnel-windows" else {}),
        })
    windows_gate = (
        inspect_windows_hyperv_gate(tools)
        if any(c["capability_id"] == "sol-win11-hyperv-gate" for c in choices)
        else None
    )
    # Explicit @SPACE_STONE tag is a single gateway into subordinate adapters.
    # Other matches remain discoverable as supporting capabilities, not competitors.
    if re.search(r"(?<!\w)@space_stone(?!\w)", normalized):
        for choice in choices:
            if choice["capability_id"] == "space-stone-unified":
                choice["score"] = 10000
                choice["tag_selected"] = True
    choices.sort(key=lambda x: (x["user_skill_priority_tier"], -x["score"], x["capability_id"]))
    required_carriers = sorted({choice["required_carrier"] for choice in choices})
    personal_device_required = any(choice["personal_device_required"] for choice in choices)
    parent_route = legacy.route(task, repo) if back_verified else None
    if not choices:
        next_edge = "DISCOVER_SKILLS_AND_PROVIDER_CAPABILITIES"
    elif choices[0]["capability_id"] == "space-stone-unified":
        next_edge = choices[0]["next_probe"]
    elif choices[0]["kind"] in {"SKILL", "LOCAL_BLUEPRINT", "TOOLSET_BLUEPRINT", "CAPABILITY_BLUEPRINT", "REMOTE_WORKSPACE_CANDIDATE"}:
        next_edge = choices[0]["next_probe"]
    else:
        next_edge = "CHECK_TOOL_SCHEMA_AUTH_AND_PROVIDER_STATE"
    return {
        "schema": "SOL_POWER_ROUTER_DECISION/2.0",
        "input": task,
        "execution_device": {
            "required_for_route_discovery": False,
            "probe_performed": False,
            "personal_device_used": False,
            "reason": "DEVICE_INDEPENDENT_ROUTE_DISCOVERY",
        },
        "required_carriers": required_carriers,
        "personal_device_required": personal_device_required,
        "windows_target_route": windows_gate,
        "entrypoint": "_Plugins",
        "candidates": choices,
        "skill_priority_source": SKILL_POLICY,
        "next_action": next_edge,
        "legacy_route": parent_route["selected_group"] if parent_route else None,
        "return_to": parent_route["return_to"] if parent_route else "_Plugins",
        "return_edge": info["return_pointer"],
        "cycle_closed_by_metadata": back_verified,
        "back_edge_observed_in_checkout": back_verified,
        "action_executed": False,
        "provider_receipt": None,
        "readback": None,
        "capability_scope": "PROVENANCE_BOUND_DISCOVERY_ONLY",
        "if_not_callable": "DISCOVER_ALTERNATE_CONNECTED_TOOL_OR_HUMAN_AUTH_STEP",
        "never_terminal_label_only": "OPEN_REQUIRES_NEXT_ACTION",
    }


def discover_repo_root(source: Path) -> Path:
    """Find checkout root from this file, without relying on directory depth."""
    for candidate in source.resolve().parents:
        if (candidate / ROOT_REL).is_dir():
            return candidate
    return Path.cwd()


def main():
    arg = argparse.ArgumentParser()
    arg.add_argument("--repo-root", type=Path, default=discover_repo_root(Path(__file__)))
    arg.add_argument("--task", required=True)
    parsed = arg.parse_args()
    print(json.dumps(route(parsed.task, parsed.repo_root), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
