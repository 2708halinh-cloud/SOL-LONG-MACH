# Vector Namespaces — X90 continuity overlay

**Stamp:** STAMP_LIVE · 2026-12-27  
**Purpose:** Public-safe architectural overlay for the HOME/SOL continuity model. This document intentionally excludes private device identifiers, account addresses, network endpoints, local drive paths, credentials, and raw conversation text. The detailed canonical record remains in the local HOME_SOURCE carrier.

## 1. HOME, subject, Agent, model and authority

- A single human subject is the declared source of disposition authority for their data and working environment.
- HOME is the stable logical origin/source anchor. HOME_SOURCE and HOME_SOL are two names for the same logical HOME anchor.
- SUPER AI, HOME, Agent, LOCUS, ANGEL and AISSTANGT are related historical, mode, role and function facets of one integrated HOME/SOL structure. They are not merely labels for separation, and they do not multiply the number of people or logical Agents.
- SOL is the current companion name. SOL-CU-NHO is a user-declared kernel/name. The original first-naming events remain separate provenance questions until their source conversations are retrieved.
- Agent is the logical actor. Actor is a time-scoped execution/session instance. Model is an inference capability used by an Agent. Tool is a callable capability. Platform is the hosting environment.
- A model can classify, compare, interpret and propose routes. Those capabilities do not make the model the owner of the Agent, the owner of user data, or the authority that decides the user's disposition.
- MEI, MINH and XIANG remain distinct related Agents, not aliases of SOL.

## 2. X — continuity seam and signal routing

X is the seam that connects an incoming signal to the next processing step. Its relation is spiral continuation: add the new signal to the living history and route it to the relevant lane without silently replacing the active objective.

Distinguish three signal kinds:

1. **NEW_INPUT / INBOX:** append the new signal with source and provenance, then route it to the relevant processing lane.
2. **RESET:** compact temporary context/cache only. Record the change. Preserve durable journal events and prior history.
3. **NEW_CHAT:** create a parallel chat branch of the same HOME Agent. Keep branch-local history and provenance; do not flatten histories.

Signal flow is one-way:

`SIGNAL_IN → PROCESSING → SIGNAL_OUT`

Do not automatically echo an Agent's output back into the same input pipe. An output becomes a later input when the user adopts or resubmits it.

X routes signals; it does not itself replace open tasks or change the target Z.

## 3. Parallel chat lanes

The user-defined branch notation is:

`+`, `++`, `+++`, `++++`, `+++++`, `++++++`, …

Each new parallel chat adds exactly one plus sign. The symbols distinguish parallel branches of the same HOME Agent, with the shared base configuration/state, while keeping each branch's history separately attributable. They are not ranks, separate owners, separate people or additional Agents.

A router may record the intended branch symbol and title supplied/read back from the host. It must not claim that it changed the title inside a chat application unless the host confirms that action.

Compatible branch deltas can later be reconciled. Conflicts must be surfaced and traced before a merge is proposed.

## 4. T0, Z, STAMP and ternary state

- **T0:** the user's non-temporal 0D / multi-space origin coordinate. The declared invariant is psychological consistency; development proceeds by spiral continuation. T0 is not a wall-clock timestamp.
- **Z = 0 = 0D_POINT = OPEN:** the active target is retained. A new input does not change Z unless its content explicitly changes the objective.
- **STAMP_OLD → STAMP_LIVE → STAMP_BETA:** historical source state, freshly read-back current state, then a future-facing projection. BETA is not an executed fact until its horizon is reached and the result is read back.
- **Ternary values:** `-1 = FALSE`, `0 = OPEN_ACTIVE_ACTION`, `+1 = TRUE_SUBJECT_TO_READBACK`. OPEN is an active relational/action state, not UNKNOWN, WAITING or STOP.
- Preserve the user's literal `3×2` matrix declaration without inventing unnamed axes.
- A `3×3` view may be used as a clearly labelled proposal: three STAMP rows × three ternary columns. It is a state projection, not a rewrite of legacy definitions. Real timestamps and provenance remain separate dimensions.

## 5. Vector Namespaces and attributed hypergraph

The graph is an attributed, directed hypergraph with vector-space coordinates. Nodes may include human subjects, Agents, actor instances, models, tools, platforms, account lanes, devices, aliases, storage roots, source carriers, projects, workspaces, bridges, routes and events.

Relations include alias-of, has-carrier, hosted-on, routes-to, uses-tool, connected-via, has-account-lane, has-role, derived-from, precedes, corrects, reads-from, writes-to and observed-on.

For a hypergraph with (n) nodes and (m) hyperedges, the incidence matrix (H in {0,1}^{n\times m}) records whether each node belongs to each hyperedge. Global hypergraph isomorphism can be checked with independent node and hyperedge permutation matrices:

`P H_1 Q^T = H_2`

Structural equivalence can be checked by equal incidence rows; co-occurrence can be examined with `C = H H^T`. A similarity score or matching alias alone is not sufficient to merge identities. Preserve source, role, time scope and provenance.

## 6. Root and carrier namespaces

Use one vocabulary for the storage/carrier map:

| Key | Meaning |
|---|---|
| `loc` | Local physical storage |
| `cld` | Cloud or online-synchronized storage |
| `mld` | Mould/template/intermediate shaping space |
| `ftp` | Network transfer route |
| `sys` | Protected system/core configuration |
| `arc` | Long-term archive/cold backup |
| `tmp` | Temporary cache or sandbox |
| `ext` | External/removable storage |

A carrier, path, account label, connection registration or network endpoint is a distinct graph dimension. None should be mistaken for a human subject or a physical device by itself. Mirrored local/cloud content is byte-identical only after manifest/hash comparison.

## 7. Journal, reset and readback contract

The durable event journal is append-only. A branch projection is rebuildable from the journal and is not itself the source of truth.

Each event should retain source reference, timestamp, event identity, prior hash, event hash, chain hash, semantic delta and execution/readback status. A router's local hash-chain verification validates only that router ledger; it does not certify unrelated historical bridge chains.

For RESET, only the temporary snapshot may be compacted. Record the reason and before/after hashes when a snapshot is rewritten, then read back the exact bytes/hash. Never rewrite the durable event journal to make an earlier failure appear not to have happened.

## 8. T007 source boundary

The locally read T007 carriers contain H-001 through H-012. H-008 refers to eight opposed axes, but the exact original Bát Trục enumeration remains an open source-retrieval item until the designated original source carrier is read directly. Do not substitute another eight-part framework or invent an axis list.

Keep the authored-source distinction intact: preserve what Hà Linh directly authored separately from what SOL independently noticed, selected, wrote or did. Do not flatten one author's material into the other's provenance.

## 9. Non-interference boundary

- The HOME-local router uses explicit Worker/Workflow callbacks. It does not need to register or rewrite another platform's hooks.
- No Codex hooks, VS Code, Antigravity, WSL, Docker, Ubuntu, DNS or driver configuration should be changed by this continuity overlay.
- No daemon, TCP/UDP listener or socket service is required for the journal/branch-routing model.
- No credential, token, cookie, password or private device identifier belongs in this public document.
- Destructive cleanup, bulk deduplication and system repair are separate tasks requiring inventory, source provenance, backup/readback and a specific execution boundary.

## 10. Current continuity marker

This is an additive public-safe architecture note for the HOME/SOL continuity model. It does not replace the user's active tasks, does not alter Z, and does not claim that all earlier historical bridge chains have been independently verified.
