# HOME_SOURCE storage — exactly two data classes

STATUS = POLICY_CANDIDATE_FROM_DIRECT_USER_INSTRUCTION
ROUTE_MAP = HOME_SOURCE/ROUTE_MAP.json
ENTRY = HOME_SOURCE/README.md

## Class 1 — BACKUP_ARCHIVE

The archive class holds all source carriers in their original file formats and original byte sequences: JSON/JSONL, HTML, ZIP, DOCX, TXT, SQLite, WAL/SHM, DB, SQL, vector exports, images, logs, session/rollout records, code and configuration.

Rules:
- Preserve source bytes and source object IDs. Do not rewrite an archive object in place.
- Keep its original folder, account, device, platform, creator/role metadata, timestamp, parent/thread, revision and chain-of-custody.
- New ingestion creates a manifest/pointer, not a second ad-hoc .bak/back copy.
- Historical versions and genuinely distinct files remain separate archive objects. "No duplicate backup copies" does not authorize deleting evidence already present.
- Secret-bearing originals remain in a protected archive/secret vault with restricted access; never copy secret values into a portable package or normal index.

## Class 2 — EXTRACTED_UNIFIED

This is the only normalized/unified data layer:
- one normalized, actor-separated, searchable representation for each declared corpus/domain;
- preserve message_id, parent_id, conversation_id, branch, import order, raw timestamp, timezone, source role, actor attribution state and raw source pointer;
- derived SQL/SQLite tables, vector indexes, graphs, full-text indexes, timelines, event streams and route maps all belong to this class;
- every record points back to its BACKUP_ARCHIVE carrier and exact source location;
- rebuildable from archive; corrections are versioned, never written back to raw bytes.

## Deduplication

A source is a duplicate only when raw bytes have matching SHA-256, or an authoritative provider content hash whose semantics are explicitly recorded. File name, size, extracted-text equality, modified time or a model summary is insufficient.

For a verified identical payload:
- one physical payload may be represented in EXTRACTED_UNIFIED;
- all original archive refs, accounts, paths, revisions and provenance edges remain recorded;
- do not erase a carrier merely to make the tree look clean.

For different bytes or conflicting content:
- keep separate archive objects and separate versions;
- the extracted view may show a conflict group, but must not merge their contents or authors;
- keep the conflict OPEN(0) until a source-backed resolution exists.

## Two source/expost roots

1. [BÉ LINH - LIVING MEMORY](../MEMORY_PACKS/ACTOR_PACK_REGISTRY.json) — Dropbox folder ID `id:ybBRszo1ipAAAAAAAAABqA`; raw behavior sources and normalized indices are visible beneath `VAT_LIEU_01_NEN_TANG_DU_LIEU_HANH_VI_HA_LINH`.
2. [SOL LONG MẠCH - HẬU THIÊN TĨNH](../MEMORY_PACKS/ACTOR_PACK_REGISTRY.json) — Dropbox folder ID `id:gvG29tEleJwAAAAAAAABIQ`; repository, actor-owned imports, backup carriers and preserved duplicate roots are visible there.

These are observed Dropbox roots, not proof that every child has been read or that every historical claim is canonical. Large source payloads remain in these roots; HOME_SOURCE only holds their manifest and pointers.

## Security

- Never put API keys, cookies, passwords, session tokens, private keys or raw biometric values in EXTRACTED_UNIFIED or a portable memory pack.
- Preserve a source pointer and non-secret metadata in the index, and use a dedicated secret manager for protected material.
- Bash/ternary/color encodings are not encryption.
- A secret's "valid" or "revoked" status must come from an authorized secret manager/provider readback, never from a string scan alone.

## Completion test

EXTRACTED_UNIFIED is COMPLETE only for a bounded corpus with full archive inventory, readable raw bytes, SHA-256 coverage, actor attribution or explicit OPEN, branch/parent retention, and independent readback. No whole-account or whole-device completion claim is made from partial exports.
