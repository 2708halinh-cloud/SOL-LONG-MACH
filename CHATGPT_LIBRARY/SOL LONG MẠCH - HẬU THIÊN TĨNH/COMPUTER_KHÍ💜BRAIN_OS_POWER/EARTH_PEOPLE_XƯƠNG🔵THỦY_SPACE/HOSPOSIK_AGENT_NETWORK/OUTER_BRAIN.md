# OUTER BRAIN — Session Bootstrap and Local Continuity

This layer extends the existing HOSPOSIK SQLite WAL/FULL event store. It does not create a second message broker or a second database.

## Runtime boundaries

- HOSPOSIK owns local profile facts, coarse authorized location snapshots, topic-summary events, session snapshots, file metadata events, maintenance receipts, and the existing durable agent inbox.
- Existing /v1/memory/events + /v1/memory/stream are the durable event log and SSE fan-out. /v1/route, /v1/inbox, and /v1/ack remain the agent-to-agent durable queue.
- The host application must call POST /v1/session/bootstrap for every new conversation/session. A local HTTP service cannot force unrelated ChatGPT sessions to call it without an installed host connector or plugin. This repository change does not silently claim that ChatGPT has installed such a connector.
- Local service does not expose an API to read the ChatGPT account's complete conversation history. It reports NOT_EXPOSED_TO_LOCAL_SERVICE; previous chats must be imported by a separately authorized export/archive connector.
- A cloud archive is not assumed to be connected. It is reported as NOT_CONFIGURED_BY_THIS_RUNTIME until a real connector reads it and records provenance.
- GITHUB holds code and tests only. Private personal profile data and conversation contents belong in the user's local SQLite data directory, never in the public repository.

## Session start

Authenticated request:

    POST /v1/session/bootstrap
        Content-Type: application/json

    {
      "agent": "sol",
      "session_id": "host-generated-stable-session-id",
      "include_private": false,
      "require_location": false
    }

The response carries:
- personalization: addressing, personality, wishes, private context, language, technical patterns and active topics, each with source reference and priority.
- conversation_topics: latest imported topic/summary events.
- time: UTC and the configured local timezone.
- location: latest consented city/region/country snapshot, if still within its TTL.
- sources: explicit availability state for local profile, imported summaries, account chat history, cloud archive, watchers, time and location.
- missing_required and status=DEGRADED when required context is absent.

session_id is idempotent: repeating the same session ID returns the existing snapshot, not a second bootstrap.

### Required-source content receipts

A source pointer or manifest hash is not a source-content fetch. The service does not accept a caller-provided status string such as `VERIFIED`.

A trusted host bridge must fetch each `required_on_boot` carrier from its provider, hash/read it back, and submit:

```json
{
  "manifest_id": "HOME_SOURCE_POINTER_INDEX_V2",
  "source_index_sha256": "<exact BIOS manifest hash>",
  "receipts": [{
    "source_ref": "<exact required source_ref>",
    "provider_revision_or_commit": "<provider revision>",
    "content_sha256_or_blob_sha": "<40- or 64-character lowercase SHA>",
    "fetch_timestamp": "<ISO-8601 timestamp>",
    "readback_result": "MATCH",
    "consumer_session_id": "<exact session_id>",
    "signature": "<HMAC-SHA256>"
  }]
}
```

The HMAC covers the canonical JSON object containing the manifest ID/hash and all receipt fields except `signature`. The runtime verifies it with `HOSPOSIK_SOURCE_RECEIPT_HMAC_SECRET` (minimum 32 characters), requires one unique receipt for every required source, and binds each receipt to the exact session ID. A missing key, invalid signature, duplicate, incomplete set, changed manifest or mismatched session keeps bootstrap degraded. Test fixtures in CI validate this contract; they are not provider-fetch evidence.

Every bootstrap also appends one idempotent `session_bootstrap` event through the existing JSONL spool → SQLite WAL path. The event records session ID, status, retrieval state, source references and verified content hashes, not duplicated source bodies. The returned snapshot cursor is read after this event is committed.

## Profile facts

POST /v1/outer-brain/profile:

    {
      "agent": "sol",
      "category": "addressing",
      "key": "preferred_pronouns",
      "value": "Anh-em",
      "source_ref": "user-direct:conversation-id:message-id",
      "source_type": "user_direct",
      "priority": 100,
      "sensitivity": "personal",
      "permission_scope": "context_read"
    }

Supported categories:
- addressing
- personality
- wishes
- personal_context
- language
- technical_patterns
- active_topics

Every fact has a source reference. Equal-priority conflicting values are returned as conflicts instead of choosing arbitrarily. Correct a fact by adding a new fact with the same category/key and supersedes_id referencing the previous fact. The source rows are append-only; updates and deletes are rejected by SQLite triggers. personal_context is redacted from ordinary reads and session bootstrap unless include_private=true is explicitly supplied by the host.

Conversation summary events can be imported into the existing memory table with kinds conversation_topic, conversation_summary, or history_import_summary. A separate import connector must prove where each summary came from; no synthetic import or inference from file names is allowed.

## Location and time

Location is opt-in and coarse only:
- POST /v1/outer-brain/location requires consent:true and a non-empty source_ref.
- Only city, region and country are stored. No coordinates or street address.
- TTL is clamped to 5–1440 minutes; default is 60 minutes.
- When expired or absent, bootstrap reports no fresh authorized location. It does not reuse stale location as current.
- Local time is rendered using HOSPOSIK_TIME_ZONE, defaulting to Asia/Ho_Chi_Minh.

## File watcher

POST /v1/outer-brain/watch-roots requires:
- exact absolute directory path;
- consent:true;
- read_mode:"metadata_only";
- source_ref.

It watches bounded directory depth and directory count. It stores only a SHA-256 of the relative path, extension, event type, size and modified time. It does not read file contents. Secret-like paths, hidden directories, symlinks and common build/system folders are excluded. Filesystem watcher notifications are best-effort signals; periodic reconciliation is still required to detect events that the OS watcher drops or a process misses.

## Idle and maintenance

- Runtime switches to IDLE_STANDBY after 2 minutes without a request.
- The idle timer runs bounded checks only; it does not call an LLM or busy-spin.
- After 10 minutes idle, at most hourly, it runs PRAGMA integrity_check, PRAGMA optimize and a passive WAL checkpoint.
- Explicit compaction additionally requires 5 minutes idle and no active SSE stream; it checkpoints/truncates WAL and runs VACUUM.
- Compaction never deletes memory events or profile facts.
- SIGTERM/SIGINT closes watchers, SSE, HTTP, DNS and SQLite handles.

Manual operations:

    node bin/agent.mjs health
    node bin/agent.mjs bootstrap sol
    node bin/agent.mjs profile sol
    node bin/agent.mjs maintenance check
    node bin/agent.mjs maintenance compact

Add a profile fact:

    node bin/agent.mjs profile-add '{"agent":"sol","category":"addressing","key":"preferred_pronouns","value":"Anh-em","source_ref":"user-direct:source-ref","source_type":"user_direct","priority":100}'

Add a coarse location after explicit consent:

    node bin/agent.mjs location-set '{"agent":"sol","city":"Can Tho","country":"Vietnam","source_ref":"authorized-location-provider:receipt-id","consent":true,"ttl_minutes":60}'

Add a metadata-only watch root after explicit consent:

    node bin/agent.mjs watch-root '{"path":"G:\\OS_Workspace","source_ref":"user-authorized-watch-root:receipt-id","consent":true,"read_mode":"metadata_only"}'

## Graceful degradation

An unavailable source is reported, not fabricated:
- no profile facts → PERSONALIZATION_NOT_SEEDED;
- no imported chat summaries → NOT_IMPORTED;
- no ChatGPT account-history API → NOT_EXPOSED_TO_LOCAL_SERVICE;
- no configured cloud connector → NOT_CONFIGURED_BY_THIS_RUNTIME;
- no authorized current location → NO_AUTHORIZED_FRESH_LOCATION;
- watcher failure → preserved watcher error in the health response.

The local service can continue serving known local facts and events while a connector is unavailable. A required context source can keep the bootstrap in DEGRADED; the caller must decide whether its task can proceed.

## Scope not yet enabled by this code

This code supplies the local API, SQLite schema, watcher, tests and CLI. It does not:
- install a ChatGPT connector or alter ChatGPT's new-chat lifecycle;
- fetch the complete account chat history;
- import all cloud/local archives automatically;
- install or start the service on a device that is currently unreachable;
- claim that the service is running simply because source code exists.
