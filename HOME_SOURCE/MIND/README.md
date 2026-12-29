# MIND

Record state: USER_DIRECT_INPUT_PENDING_SOURCE_RECONCILIATION

Scope described in the current user message: capability memory, skills, knowledge, diary/00_GATE, and the Tools / Tools-Router index separated by platform and actor.

Required record fields for each imported item:
- original source file or conversation/message reference
- exact actor and authored-by source
- original timestamp and timezone where present
- content hash of the original bytes
- transformations and derived summaries stored separately
- retrieval/readback status

Do not merge a model reply into a human-authored item. Keep tool/provider capability records distinct from agent identity records.
