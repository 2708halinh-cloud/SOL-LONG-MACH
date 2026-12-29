#!/usr/bin/env python3
"""Seed distinct actors, platforms and user-authored language terms.

No aliases are merged. Language records retain their exact source token and
definition. This seeds registry candidates; it does not prove runtime persistence.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def stable_id(prefix: str, *parts: str) -> str:
    payload = "\x1f".join(parts).encode("utf-8")
    return prefix + "_" + hashlib.sha256(payload).hexdigest()[:24]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", required=True, type=Path)
    parser.add_argument("--actors", required=True, type=Path)
    parser.add_argument("--platforms", required=True, type=Path)
    parser.add_argument("--lexicon", type=Path)
    args = parser.parse_args()
    if not args.db.is_file():
        print(json.dumps({"database_state":"FALSE","error":"DB_MISSING"}))
        return 2

    actor_doc = json.loads(args.actors.read_text(encoding="utf-8"))
    platform_doc = json.loads(args.platforms.read_text(encoding="utf-8"))
    actors = list(actor_doc.get("human_subjects", [])) + list(actor_doc.get("agent_entities", []))
    lexicon_doc = json.loads(args.lexicon.read_text(encoding="utf-8")) if args.lexicon else None
    conn = sqlite3.connect(args.db)
    conn.execute("PRAGMA foreign_keys=ON")
    inserted_actors = inserted_platforms = alias_candidates = 0
    inserted_terms = inserted_profiles = 0
    lexicon_source_id = None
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
                        stable_id("ALIAS",actor_id,alias["alias_text"],alias["source_ref"]),
                        actor_id, alias["alias_text"], alias.get("platform_id"), alias["source_ref"],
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

            if lexicon_doc is not None:
                owner_actor_id = lexicon_doc.get("owner_actor_id","HUMAN_HALINH")
                if not conn.execute("SELECT 1 FROM actors WHERE actor_id=?", (owner_actor_id,)).fetchone():
                    raise ValueError(f"Lexicon owner actor is not in the actor registry: {owner_actor_id}")
                raw_lexicon = args.lexicon.read_bytes()
                lexicon_hash = sha256_bytes(raw_lexicon)
                source_id = stable_id("SRC_LANGLEX",str(args.lexicon),lexicon_hash)
                lexicon_source_id = source_id
                conn.execute("""INSERT OR IGNORE INTO platforms
                  (platform_id,provider_name,surface_name,export_format,trust_state)
                  VALUES(?,?,?,?,?)""", (
                    "HOME_SOURCE_PROJECT","HOME_SOURCE","User-authored HOME_SOURCE registry",
                    "JSON","USER_DIRECT_CURRENT_TURN"))
                inserted_platforms += conn.execute("SELECT changes()").fetchone()[0]
                conn.execute("""INSERT OR IGNORE INTO source_objects
                  (source_id,platform_id,source_actor_id,source_kind,source_locator,file_name,mime_type,
                   byte_size,sha256,imported_at_utc,import_status,trust_state,raw_access_state)
                  VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""", (
                    source_id,"HOME_SOURCE_PROJECT",owner_actor_id,"USER_LANGUAGE_REGISTRY_JSON",
                    str(args.lexicon),args.lexicon.name,"application/json",len(raw_lexicon),lexicon_hash,
                    now_utc(),"REGISTERED_AS_SOURCE","USER_DIRECT_CURRENT_TURN","READ_AND_HASHED"))
                langbrand_term = None
                for term in lexicon_doc.get("terms", []):
                    token = term["exact_token"]
                    if token == "LANGBRAND":
                        langbrand_term = term
                    term_id = stable_id("LEX",owner_actor_id,token,source_id)
                    conn.execute("""INSERT OR IGNORE INTO lexicon_terms
                      (term_id,exact_token,owner_actor_id,source_id,user_definition,usage_context,
                       definition_state,normalization_target,created_at_utc,trust_state)
                      VALUES(?,?,?,?,?,?,?,?,?,?)""", (
                        term_id,token,owner_actor_id,source_id,
                        term.get("definition_user_direct"),term.get("usage_context"),
                        term.get("definition_state","UNRESOLVED_NOT_INTERPRETED"),
                        term.get("normalization_target"),now_utc(),
                        term.get("trust_state","UNVERIFIED_PENDING_SOURCE_RECONCILIATION")))
                    inserted_terms += conn.execute("SELECT changes()").fetchone()[0]

                if langbrand_term is not None:
                    profile_id = stable_id("LANGBRAND",owner_actor_id,source_id)
                    profile_payload = {
                        "profile_name":"LANGBRAND",
                        "user_definition":langbrand_term.get("definition_user_direct"),
                        "definition_state":langbrand_term.get("definition_state"),
                        "normalization_policy":lexicon_doc.get("normalization_policy"),
                        "source_registry":str(args.lexicon)
                    }
                    conn.execute("""INSERT OR IGNORE INTO langbrand_profiles
                      (langbrand_id,owner_actor_id,profile_name,language_stack_json,lexicon_ref,
                       source_id,revision,created_at_utc,trust_state)
                      VALUES(?,?,?,?,?,?,?,?,?)""", (
                        profile_id,owner_actor_id,"LANGBRAND",
                        json.dumps(profile_payload,ensure_ascii=False,sort_keys=True),
                        source_id,source_id,1,now_utc(),
                        langbrand_term.get("trust_state","USER_DIRECT_CURRENT_TURN")))
                    inserted_profiles += conn.execute("SELECT changes()").fetchone()[0]
    finally:
        conn.close()

    print(json.dumps({
        "state":"SEEDED_REGISTRY_CANDIDATES",
        "actors_inserted":inserted_actors,
        "platforms_inserted":inserted_platforms,
        "alias_candidates_inserted":alias_candidates,
        "language_terms_inserted":inserted_terms,
        "lexicon_source_id":lexicon_source_id,
        "langbrand_profiles_inserted":inserted_profiles,
        "aliases_auto_merged":0
    },ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
