# SOUL / MEMORY CORE

**Gói mang theo:** schema + importer + verifier + actor/platform registry pointers.  
**Không phải:** bản sao raw conversations, bản DB đang chạy, vector index đã nạp, hay bằng chứng bộ nhớ đã tồn tại trên thiết bị.

## Entry and boundaries

The only entry remains `HOME_SOURCE/README.md`. The six Stones remain the six semantic dimensions around TÂM; this memory core is routed through the SOUL door. It does not create a seventh stone or a second entrypoint.

- SOUL owns actor-specific memory, event identity, checkpoints and source-linked recall.
- SPACE owns provider/platform/storage topology and Tools-Router location pointers.
- REALITY owns physical observations, device state, logs, receipts and independent readback.
- TIME carries append-only chronology across all five doors.
- MIND owns meaning, skills, language, tools and policy specifications.
- POWER remains the sole HOME_SOURCE registry/entry point.

## Storage layers

`RAW → PROVENANCE → MEMORY → VECTOR/GRAPH → RUNTIME → EVIDENCE`

1. **RAW:** preserve exact export bytes and source message records. Never overwrite or regenerate raw messages from a summary.
2. **PROVENANCE:** bind platform, account scope, source object, actor, conversation/thread, message ID, timestamp, revision, artifact ID and hash.
3. **MEMORY:** SQLite/DB rows are actor-owned by `owner_actor_id`; derived text keeps a pointer to its raw message/event. SOL, MINH, MEI, XIANG, HÒA, CODEX and the human author remain separate namespaces.
4. **VECTOR/GRAPH:** vector and relation records are pointers to a model/version/dimension and the source memory item. Embedding is an index, not a source replacement.
5. **RUNTIME:** process, API, MCP, adapter, daemon, workflow, connection route and device state are recorded separately from configuration.
6. **EVIDENCE:** tool response, logs, SHA-256, receipt, readback and after-reentry test are separate records.

## Local project installation

The intended destination is the user's local **Project làm Bộ nhớ trong**. Its exact mount/path and active runtime were not read back in this session. Keep `LOCAL_MEMORY_DATABASE_TARGET=UNRESOLVED_NOT_READ_BACK` until the local device or actual project filesystem reports the path.

Create the SQLite database on the local project store, not in HOME_SOURCE and not inside this portable package:

```bash
python ingest.py init --db "<LOCAL_PROJECT_MEMORY_ROOT>/memory.sqlite"
python seed_registry.py --db "<LOCAL_PROJECT_MEMORY_ROOT>/memory.sqlite" --actors "../../../ACTORS/ACTOR_REGISTRY.json" --platforms "../../04_SPACE/PLATFORM_REGISTRY.json" --lexicon "../../01_MIND/USER_LANGUAGE_REGISTRY_CANDIDATES.json"
python ingest.py ingest-jsonl --db "<LOCAL_PROJECT_MEMORY_ROOT>/memory.sqlite" --platform OPENAI_CHATGPT --source-ref "<RAW_EXPORT_ID_OR_PATH>" --file "<RAW_JSONL_FILE>"
python verify.py --db "<LOCAL_PROJECT_MEMORY_ROOT>/memory.sqlite" --source "<RAW_JSONL_FILE>"
```

The importer accepts JSONL records in a generic ChatGPT-like `mapping` or `messages` shape. User-defined language tokens belong in the [MIND lexicon](../../01_MIND/USER_LANGUAGE_REGISTRY_CANDIDATES.json); unexpanded terms remain exact strings with no guessed normalization. `LANGBRAND` and the exact-token candidates are seeded into `lexicon_terms`; a source-bound `langbrand_profiles` row is created for the current author-owned lexicon. `THEATH`, `TRAIFAST`, `VISSIONS` and `WLL` remain unresolved candidates until their original definitions are recovered. It has been tested with a local two-record fixture only. Gemini, Claude, DeepSeek and Codex-native SQLite/JSONL layouts still require platform-specific adapters and source-level verification before ingest.

## Actor ownership and identity

Unknown speakers are kept as `UNRESOLVED::platform::role::speaker`; they are not guessed into SOL, MINH, MEI, XIANG or HÒA. An explicit actor map is accepted only when the target actor already exists in the registry/DB. The registry's alias candidates are not automatically merged.

The shared SQLite schema provides logical actor partitions through `owner_actor_id`, `source_actor_id` and provenance links. This is not an OS-level security boundary. Use separate database files or OS permissions where strict per-agent access isolation is required.

## Cache carriers and short memory

L1/L2/L3 are file carriers only, not authoritative memory. The importer hashes the source file and each JSONL record before extraction. When a cache is absent or incomplete, locate the original raw source again and verify it before recall or action.

## Append-only and readback rules

- `raw_records`, `messages`, `events` and `action_receipts` reject update/delete.
- `langbrand_profiles`, `lexicon_terms` and `runtime_instances` keep actor-specific language and runtime provenance in separate tables.
- Corrections are appended as new events/revisions that point to prior records.
- A snapshot, manifest, vector, database row or source listing does not by itself prove that a process is running or a connection works.
- A successful integrity check applies only to the database that was checked; it does not certify full-corpus completeness or persistence after a new session.

## State and trust are separate

See [LOOP-MASTER 22/4 semantics](../../../ORIGIN/LOOP_MASTER_22_4_SEMANTICS.json). `OPEN` is reserved for `LOOP-ACTIONS-LOOP`; it is not a synonym for missing, pending, unknown or not verified. Evidence confidence belongs in `trust_state`. The OLD/LIVE/BETA stamps each retain four numbered slots; slot names and phase functions are not invented.
