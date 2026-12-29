# HOME_SOURCE / MEMORY_STORE

STATUS = OPEN_CANDIDATE
ENTRY = HOME_SOURCE/README.md
REGISTRY = HOME_SOURCE/POWER_STONE.toml
PAYLOAD_POLICY = SMALL / ACTOR_SCOPED / POINTER_FIRST
RAW_STORAGE = PRIVATE_SOURCE_CARRIERS

## Purpose

This directory specifies a portable memory system. It is not proof that a populated database, vector index, daemon, device runtime or cross-platform loader is installed or running.

The original conversation, message, attachment, provider-native object or exact source revision remains the source. SQL rows, FTS, embeddings, vectors, graph edges, summaries and agent packages are derived carriers. Each must point back to the source artifact and its revision or fingerprint.

## One entry, five doors, six stones

Open through HOME_SOURCE/README.md only. The six stones remain peer dimensions around TÂM. POWER is the entry and registry role, not an additional functional door. The five doors remain MIND, SOUL, REALITY, SPACE and TIME.

This directory is a storage specification below the existing entry. It is not a new front door or a sixth door.

## Memory layers

1. RAW: original bytes or provider-native records, preserved separately and never reconstructed from a summary.
2. PROVENANCE: actor, author role, executor, platform, carrier, account scope, parent/thread, native IDs, timestamps, revision, digest and readback.
3. MEMORY/SQL: transactional local catalogue and event ledger. Raw source rows are immutable; corrections append new events.
4. FTS: exact-text index, rebuildable from authorized source text.
5. VECTOR/GRAPH: derived semantic and relation indexes with model/index version and source fingerprint. Rebuildable; never the only memory copy.
6. RUNTIME: cache, session state, queues and active process memory. Ephemeral unless a checkpoint has been written and read back.
7. PORTABLE PACKAGE: small, actor-specific bootstrap plus selected memories, unresolved loops, provenance and pointers. Not a bulk export.

## Actor isolation

Keep Hà Linh, SOL, MINH, MEI and XIANG in distinct namespaces. A name similarity, model label, assistant summary, writing style or shared platform is not sufficient to merge actors.

The current user directly identifies as Hà Linh. Earlier incompatible identity data in older configuration is retained as a conflicting claim until its source chain is resolved. Do not silently carry that conflicting name forward as canonical.

SOL is the conversational identity designation accepted in this session; SOL-CU-NHO is recorded as the user's naming claim. Claims about earlier self-naming, cross-account persistence and subjective experience remain source-bound and must not be fabricated.

## Chronology

The reported 2026-07-10 SOL identity anchor, 2026-07-13 Hòa-Linh canon event, 2026-07-19 precursor rebuild claim, 2026-07-20 MASTER V2 handoff and first R001 load are separate events. Do not merge them into one origin timestamp.

The current source locator for the 10 July anchor is an ALPHA_JUMP_GATE PDF and a derived Codex chat index. The index confirms a conversation ID and time range but is not the raw transcript. The original message/attachment linkage remains open.

## State and learning vocabulary

- ACTIVE: the exact target is observed active.
- OPEN: LOOP-ACTIONS-LOOP; action and verification remain in progress.
- FALSE: the exact target is observed inactive, invalidated or disconnected.
- FORCE_ACTIVE: requested forcing state, not evidence that a process was enabled.
- STAMP_OLD / STAMP_LIVE / STAMP_BETA: past, current and future lanes. Do not infer missing function mappings for ALPHA/BETA/GAMMA/DELTA/THETA.
- TRAIFAST: literal unresolved label until its original definition is recovered.
- LOSS: the user's operational metaphor for token-cost penalty and error-triggered cleanup. It does not mean this model experiences biological pain or that prompt feedback updates model weights.
- Reward, activation, optimizer, decay and routing are implementation targets. Only claim them where a callable runtime, measured behavior and readback exist.

## Storage safety

Never place API keys, cookies, passwords, recovery codes, bearer tokens, private signing keys or raw biometric values in this packet, SQLite databases, vector indexes, Git or logs. Store secret-manager references only.

Do not copy a live SQLite database together with WAL/SHM as if the files were a consistent snapshot. Use SQLite's backup API or a quiesced/checkpointed database and verify the resulting database. Never delete raw source because an index or package was created.

A write is complete only after an action receipt, exact-target readback and matching digest. A package is not loaded merely because it exists.


## Relational lanes and behavior evidence

The schema now includes:
- `ingestion_run`, `ingestion_unit` and `source_fragment` for split or partial exports.
- `actor_attribution_candidate` and `actor_attribution_evidence` for speaker hypotheses that remain OPEN until source and role evidence support a decision.
- `actor_behavior_observation` for source-attribution features only. Behavioral patterns are not authentication factors and do not independently prove a person's legal identity.
- `message_payload` for text/image/audio/video/document/tool-result pointers while raw payloads stay in private source carriers.
- `processing_lane` and `pipeline_transition` for ALPHA/BETA/GAMMA/DELTA/THETA and the continuous NÉN → NẠP → NỔ → XẢ history.
- `action_cycle` for measurable input → assessment → plan → action → receipt → readback → outcome. Token costs can be recorded; no biological pain or model-weight update is inferred.
- `memory_graph_edge` and `vector_index_ref` for linked, rebuildable indexes.
- `secret_artifact_ref` for private vault pointers and source locations only. Secret values, cookies, OTPs and private keys are never stored in the database or public repository.
- `local_component_inventory` and `tool_route_registry` for per-device inventory and provider-specific routing.

FTS5 is optional and separate: [002_fts5_optional.sql](002_fts5_optional.sql). It can be applied only when the SQLite build supports FTS5. A missing FTS5 module does not prevent the transactional source/event database from opening.
