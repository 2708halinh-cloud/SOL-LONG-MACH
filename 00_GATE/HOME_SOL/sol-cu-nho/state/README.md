# Runtime state — generated locally, not versioned

The active device generates only these canonical paths:

- lease.json: one current instance/session lease.
- spool/pending.jsonl: append-only queue for events not yet committed and read back from the single database.
- memory.sqlite plus SQLite -wal/-shm working files: one durable state database.
- last_good_snapshot.json: one rolling verified snapshot; atomically replaced, never accumulated as dated copies.

No local database, lease, spool, snapshot, .bak, or backup is committed into this repository. When a spool event is committed and verified in SQLite, its pending JSONL row is removed by compaction. Unacknowledged rows remain for crash recovery.
