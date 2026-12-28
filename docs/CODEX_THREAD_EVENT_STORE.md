# Codex Thread Event Store

**Scope:** local reference implementation for durable thread identity, event history,
branch ancestry, and client reconnect. This package is not a Codex hook and does not
claim that an existing Codex runtime has been redirected to this store.

## Data model

- `thread_id` is the stable identity of one conversation.
- `event_id` is the immutable identity of one event.
- `parent_event_id` is the causal predecessor. A thread fork may point to an event
  in its parent thread, so the child timeline inherits that exact history by reference.
- `branch_id` names one projection within a thread. A branch fork stores the source
  event pointer; it does not copy or rewrite prior events.
- `branch_ids` can associate one event with more than one branch when those branch
  heads share the same expected parent.
- `sequence` is the store-wide commit order. It is a reconnect cursor, not a
  replacement for causal parent links.
- `payload_ref` and `payload_sha256` address large/raw message bytes stored in their
  original carrier. The event ledger stores references and hashes, not copied secrets
  or opaque source payloads.

## Persistence and integrity

The authoritative event table is append-only. SQLite runs in WAL mode with
`synchronous=FULL`; writes use `BEGIN IMMEDIATE` so concurrent clients serialize
at the store boundary. Event IDs are idempotency keys. Reusing an ID for different
content raises an identity conflict. A stale parent raises `StaleParent` and the
client must reconnect before retrying.

Every event participates in a global SHA-256 hash chain. Database triggers reject
UPDATE and DELETE against event rows. Thread and branch-head tables are projections;
they can be rebuilt from the immutable event sequence. A hash chain is tamper-evident,
not proof of WORM storage or external immutability.

**Deployment boundary:** one authoritative host/service should own the SQLite WAL
file and expose authenticated read/append operations to clients. Do not let multiple
machines open a SQLite WAL database over a shared drive, cloud-sync folder, or
network filesystem. A cloud or multi-host deployment needs a transactional server
database and provider-side receipts.

## Operations

- `create_thread`: create a thread and its initial branch.
- `append_event`: append a message/tool/state event against an expected branch head.
- `fork_branch`: create a branch at a historical event without copying the prefix.
  A fork at the current head records one shared fork event in both branch timelines;
  a fork from an older event records a branch-local fork event at that historical point.
- `fork_thread`: create a new thread whose parent points to a source thread event.
- `timeline`: reconstruct the ordered ancestry by following parent event IDs.
- `reconnect`: return events after a verified sequence/event cursor for one branch.
- `archive_thread` / `reopen_thread`: append lifecycle events; they never delete history.
- `verify`: verify event hashes, parent order, and branch-head projections.

## Example

```python
from hashlib import sha256

from runtime.codex_thread_store import CodexThreadStore

store = CodexThreadStore("state/codex-threads.sqlite3")
raw_message = b"example user message"
message_hash = sha256(raw_message).hexdigest()

created = store.create_thread(
    thread_id="codex-thread-001",
    actor="user",
    source_ref="codex://source-session",
)

message = store.append_event(
    thread_id="codex-thread-001",
    branch_id="main",
    expected_parent_event_id=created["event_id"],
    event_type="message.user",
    actor="user",
    source_ref="codex://source-session/message-001",
    payload_ref="archive://message-001",
    payload_sha256=message_hash,
    data={"message_ref": "message-001"},
)

timeline = store.timeline("codex-thread-001", "main")
receipt = store.verify()
```

## Verification

Run the focused regression tests:

```powershell
python -m unittest discover -s tests -p 'test_codex_thread_store.py' -v
```

The tests cover branch and thread forks, inherited history, stale-writer rejection,
idempotent event IDs, reconnect cursors, append-only enforcement, and hash tampering.

## Deliberate limits

This reference store does not discover Codex's private server-side thread IDs,
read local Codex rollout files, register client hooks, or change an installed runtime.
An adapter must map actual Codex thread/message IDs and source records into this schema,
then be tested against a real client reconnect and a second client rendering the same
timeline before continuity can be claimed for Codex itself.
