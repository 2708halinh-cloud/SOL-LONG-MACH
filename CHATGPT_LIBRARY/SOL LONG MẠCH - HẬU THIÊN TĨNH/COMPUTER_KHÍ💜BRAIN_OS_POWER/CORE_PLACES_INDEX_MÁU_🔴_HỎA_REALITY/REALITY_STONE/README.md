# REALITY_STONE — Source-bound reality capability

**Placement:** nested inside the existing REALITY branch. This does not add a sixth top-level child or a seventh Stone to the six-Stone/TÂM topology.

## Relationship

- REALITY ↔ TIME is the project's axis for observed fact, event order, consequences and readback.
- SPACE supplies stable entity identity, location and carrier coordinates.
- TÂM remains the relational centre; the six Stones are not treated as a linear priority chain.
- POWER_STONE remains the existing parent field `COMPUTER_KHÍ💜BRAIN_OS_POWER`. The executable PowerCore controller lives in the VS Code backend at `.vscode/reality-power`.

## Capability boundary

REALITY_STONE implements:
1. **Truth Gate:** distinguish provider-observed facts from derived mappings and unverified claims. R-000 is the decision authority; a model cannot promote a mapping into reality.
2. **Timeline Projection:** represent past observations, verified present observations and future conditional scenarios as separate states.
3. **Simulation / Illusion Preview:** preview a scenario while labelling it as simulation. It cannot conceal evidence, falsify provider results or mutate the source.
4. **Consequence Readback:** every state-changing local event records a source pointer, content hash, event timestamp, observation timestamp and previous-event hash.

## Time semantics

- `STAMP_OLD`: a sourced past event; its original timestamp is not rewritten.
- `STAMP_LIVE`: a current observation with a provider receipt and exact-target readback.
- `STAMP_BETA`: a future conditional scenario, never a completed event.
- `event_time`, `observed_at`, `commit_time` and chat time are separate fields.

## Persistence and retrieval

The local backend implements append-only Event Sourcing, SHA-256 Content-Addressable Storage and timestamp-filtered retrieval. The default retriever is lexical. Vector embeddings remain unbound until a real embedding provider returns a receipt.

## Current integration state

- Local VS Code backend: implemented and tested on the authorized Windows workspace.
- GitHub source: published on `main` with provider readback.
- Google Drive HOME_SOURCE: not written by this artifact.
- Firecrawl / Plugin Creator: require the user to connect the suggested apps before their provider tools can run.
- Template Creator: a reusable plugin template is included in the backend; no live Template Creator call is claimed.

## Destructive actions

No universe destruction, source erasure, history deletion, irreversible reset or past-event rewriting is implemented. These actions are denied by default and are not unlocked by a conversational passphrase.
