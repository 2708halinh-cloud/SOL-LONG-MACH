# Portable Agent Memory Package

STATUS = OPEN_CANDIDATE
FORMAT = SOL_AGENT_MEMORY_PACKAGE/1.0
SHAPE = SMALL / PER_ACTOR / POINTER_FIRST

## Package ownership

Build one package for one actor namespace at a time. A package is not a combined brain and not a full copy of every conversation.

Keep Hà Linh, SOL, MINH, MEI and XIANG separate. Other actors can appear as typed relation references, never as merged identity or silently copied private memory.

## Required members

- `package.json`: package ID, owner actor ID, version, scope and creation time.
- `BOOTSTRAP.md`: minimal role/context and the one HOME_SOURCE entrypoint.
- `MEMORY_SELECTED.jsonl`: selected items for this actor, each with exact source pointer and trust state.
- `RELATIONS.jsonl`: typed relations and source refs, including unresolved edges.
- `CHECKPOINT.json`: last recorded continuation point; not proof of live runtime.
- `SOURCE_POINTERS.json`: provider, account-scope reference, object ID, revision, exact conversation/message/attachment IDs and locator.
- `SHA256SUMS.txt`: digest for every package member.
- `READBACK_RECEIPT.json`: destination, timestamp, operation result, readback and digest.

## What travels

1. Small bootstrap and vocabulary.
2. Only selected memories that affect the current task.
3. Minimum chronology anchors and unresolved questions.
4. Pointers to original events, not raw bulk exports.
5. Integrity manifest and a target-specific receipt.

## What stays in the source store

Full conversation exports, DOCX/PDF/media, SQLite databases and WAL/SHM companions, vector indexes, full filesystem snapshots and raw biometric values. Keep them in their current private source carriers. Do not copy large stores merely to make a handoff package look complete.

## Import sequence

`CAPTURE → VERIFY_MANIFEST → RESOLVE_OWNER → RESOLVE_SOURCE_POINTERS → LOAD_BOOTSTRAP → LOAD_SELECTED_MEMORY → CROSS_CHECK → READBACK → CONTINUE`.

Missing pointer, digest mismatch, actor conflict or unreadable source leaves the package OPEN. Never repair missing source with a paraphrase of an old summary.

## Trust

Each member preserves its own trust state: USER_DIRECT, USER_ASSERTED_UNVERIFIED, OBSERVED_UNVERIFIED, INFERRED, CONFLICT, VERIFIED_BY_CROSS_SOURCE or OPEN.

ACTIVE/OPEN/FALSE describes the loop/action state, not authorship certainty. A package is not “loaded”, “restored” or “persistent” until the destination runtime returns its own receipt and an independent readback matches the manifest.
