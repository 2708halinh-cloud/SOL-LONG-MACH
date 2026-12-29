#!/usr/bin/env python3
"""Seed distinct source-labelled actors and platforms into the local SOL memory DB.

No aliases are merged. This records registry claims; it does not prove identity,
cross-platform equivalence, runtime persistence, or authorization.
"""
from __future__ import annotations
import argparse
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", required=True, type=Path)
    parser.add_argument("--actors", required=True, type=Path)
    parser.add_argument("--platforms", required=True, type=Path)
    args = parser.parse_args()
    if not args.db.is_file():
        print(json.dumps({"database_state":"FALSE","error":"DB_MISSING"}))
        return 2
    actor_doc = json.loads(args.actors.read_text(encoding="utf-8"))
    platform_doc = json.loads(args.platforms.read_text(encoding="utf-8"))
    actors = list(actor_doc.get("human_subjects", [])) + list(actor_doc.get("agent_entities", []))
    conn = sqlite3.connect(args.db)
    conn.execute("PRAGMA foreign_keys=ON")
    inserted_actors = inserted_platforms = alias_candidates = 0
    try:
        with conn:
            for actor in actors:
                actor_id = actor["actor_id"]
                conn.execute("""INSERT OR IGNORE INTO actors
                  (actor_id,entity_type,display_label,description,provenance_ref,trust_state,effective_trust_state,created_at_utc)
                  VALUES(?,?,?,?,?,?,?,?)""", (
                    actor_id, actor.get("entity_type","UNVERIFIED_ENTITY"), actor.get("display_name",actor_id),
                    actor.get("role_claim") or actor.get("role_user_asserted"),
                    actor.get("source_ref") or actor.get("source_basis"),
                    actor.get("trust_state","UNVERIFIED"),
                    actor.get("effective_trust_state","UNVERIFIED_PENDING_SOURCE_RECONCILIATION"), now_utc()))
                inserted_actors += conn.execute("SELECT changes()").fetchone()[0]
                for alias in actor.get("alias_candidates", []):
                    conn.execute("""INSERT OR IGNORE INTO actor_alias_candidates
                      (alias_id,actor_id,alias_text,platform_id,source_ref,confirmation_state,created_at_utc)
                      VALUES(?,?,?,?,?,?,?)""", (
                        f"ALIAS::{actor_id}::{alias['alias_text']}", actor_id, alias["alias_text"],
                        alias.get("platform_id"), alias["source_ref"],
                        alias.get("confirmation_state","UNVERIFIED"), now_utc()))
                    alias_candidates += conn.execute("SELECT changes()").fetchone()[0]
            for platform in platform_doc.get("platforms", []):
                conn.execute("""INSERT OR IGNORE INTO platforms
                  (platform_id,provider_name,surface_name,account_scope_ref,export_format,adapter_id,adapter_version,trust_state)
                  VALUES(?,?,?,?,?,?,?,?)""", (
                    platform["platform_id"], platform.get("provider_name",platform["platform_id"]),
                    platform.get("surface_name"), platform.get("account_scope_ref"),
                    platform.get("export_format"), platform.get("adapter_id"), platform.get("adapter_version"),
                    platform.get("trust_state","OBSERVED_UNVERIFIED")))
                inserted_platforms += conn.execute("SELECT changes()").fetchone()[0]
    finally:
        conn.close()
    print(json.dumps({
        "state":"SEEDED_REGISTRY_CANDIDATES",
        "actors_inserted":inserted_actors,
        "platforms_inserted":inserted_platforms,
        "alias_candidates_inserted":alias_candidates,
        "aliases_auto_merged":0
    },ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
