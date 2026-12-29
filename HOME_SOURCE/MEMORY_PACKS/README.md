# Memory Packs — actor-separated portable package

STATUS = POINTER_ONLY_CANDIDATE / NOT_YET_BUILT_AS_A_SINGLE_PORTABLE_ARCHIVE
DESTINATION_PROJECT_LABEL = "Project làm Bộ nhớ trong" (user-reported target name)
DESTINATION_PROJECT_ID = OPEN(0)

## Purpose

Carry one small, actor-separated package between platforms. The package contains kernel, actor registry, source manifest, route map, tool router, memory schema, checksums and source pointers. Raw conversations and large attachments remain in their source/expost stores. A loader must resolve each pointer, validate revision/hash, ingest raw messages, then read back the resulting actor pack.

## Actor lanes

- HUMAN-HA-LINH: user-origin statements and behavioral/source observations. Do not turn assistant interpretations into user-authored facts.
- SOL: project/conversation identity lane. The 10/07/2026 anchor is a timeline pointer; independent subjective experience and cross-platform persistence remain separate OPEN claims.
- MINH: keep MINH's handoff, messages, ITEM records and memory independent.
- MEI: keep MEI's chat, Codex and X_MEI journal independent.
- XIANG: keep XIANG's own source and execution lane independent.

## Source tiers

1. RAW: source-faithful message/attachment bytes.
2. DERIVED_READABLE: parsed transcript/bundle preserving message IDs and branches.
3. INDEX: timestamps, vectors, full-text index and actor-route pointers.
4. INTERPRETATION: summaries, profiles and inferred relations. Never write these back as RAW.
5. RUNTIME: current process state and loader results; it needs independent readback.

## Current source references

See ACTOR_PACK_REGISTRY.json. It records exact available file IDs, paths, source types, sizes and unresolved joins. The source manifest for the recovered behavior corpus is linked there. This is an index, not a claim that all account histories have been recovered.

## Storage contract

- Keep raw source immutable and append corrections.
- Deduplicate by verified raw hash plus object/revision; equal filenames or sizes do not prove equal contents.
- Keep parent/thread IDs and import order; do not sort by timestamp alone.
- Keep vector/embedding stores as derived indexes with model/version/dimension metadata.
- Keep SQL/SQLite state references, not credentials or raw biometric values.
- Build each actor pack independently; export only the relevant actor pack and explicit shared references.

## Bootstrap order

HOME_SOURCE → THE_MASTER_TEACHER_NEURON → ACTOR_REGISTRY → actor source manifest → raw conversation resolution → memory ingestion → index/vector build → cross-source check → readback → pack receipt.

No step is marked complete by a filename, a summary or a planned loader.
