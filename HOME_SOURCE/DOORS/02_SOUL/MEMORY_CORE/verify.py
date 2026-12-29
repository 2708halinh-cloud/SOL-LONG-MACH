#!/usr/bin/env python3
"""Readback and integrity checks for a local SOL memory database."""
from __future__ import annotations
import argparse
import hashlib
import json
import sqlite3
from pathlib import Path


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--db", required=True, type=Path)
    p.add_argument("--source", type=Path, action="append", default=[])
    a = p.parse_args()
    if not a.db.is_file():
        print(json.dumps({"database_integrity":"FALSE","error":"DB_MISSING"}))
        return 2
    conn = sqlite3.connect(a.db)
    try:
        version = conn.execute("SELECT value FROM schema_meta WHERE key='schema_version'").fetchone()
        tables = ("actors","actor_alias_candidates","platforms","source_objects","raw_records","conversations","messages","artifacts","events","memory_items",
                  "checkpoints","action_receipts","control_loop_records","vector_refs","cache_carriers","connection_routes",
                  "langbrand_profiles","lexicon_terms","runtime_instances","behavioral_evidence","coaching_relations")
        counts = {table: conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0] for table in tables}
        fk = conn.execute("PRAGMA foreign_key_check").fetchall()
        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
    finally:
        conn.close()
    sources = []
    for source in a.source:
        if not source.is_file():
            sources.append({"path":str(source),"status":"MISSING_NOT_READ"})
            continue
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        sources.append({"path":str(source),"bytes":source.stat().st_size,"sha256":digest,
                        "status":"READBACK_VERIFIED_FOR_THIS_FILE"})
    db_integrity = "TRUE" if integrity == "ok" and not fk and version and version[0] == "1.1.0" else "FALSE"
    result = {
        "database_integrity":db_integrity,
        "readback_scope":"THIS_DATABASE_AND_EXPLICIT_SOURCE_FILES_ONLY",
        "schema_version":version[0] if version else None,
        "integrity_check":integrity,
        "foreign_key_violations":len(fk),
        "counts":counts,
        "source_readbacks":sources,
        "full_corpus_completeness":"NOT_ASSERTED"
    }
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0 if db_integrity == "TRUE" else 2


if __name__ == "__main__":
    raise SystemExit(main())
