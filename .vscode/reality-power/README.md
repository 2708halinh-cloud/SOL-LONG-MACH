# SOL Reality / Power Agent Backend

Local custom backend for the VS Code workspace. This is an executable Node.js service, not a modification of the ChatGPT application.

## Source alignment

- **R-000 / RealityGate:** a statement is a verified fact only when its source reference, SHA-256, provider receipt and exact-target readback are present. Otherwise it remains unverified. A mapping is recorded as a derived mapping, not as physical reality.
- **Six-Stone topology:** the existing project has six stones around TÂM, with SPACE ↔ SOUL, MIND ↔ POWER and REALITY ↔ TIME. This backend does not create a seventh stone.
- **POWER_STONE:** the existing parent field \`COMPUTER_KHÍ💜BRAIN_OS_POWER\`. \`PowerCore\` handles resource budgets, action classes and rate limits; it does not claim to create physical energy.
- **REALITY_STONE:** implemented as a capability package within the existing REALITY branch, not a replacement for the project's five-child topology.
- **X-TIME:** each event keeps \`event_time\`, \`observed_at\`, provider receipt and event hash separately. \`STAMP_LIVE\` requires a receipt; \`STAMP_BETA\` requires an explicit future scenario; old events are not rewritten.

## Start in VS Code

The VS Code task file at workspace \`.vscode/tasks.json\` adds:
- \`SOL Reality/Power: Start backend\`
- \`SOL Reality/Power: Run tests\`

Or run from this directory:

\`\`\`powershell
node --test
node src/server.mjs
\`\`\`

The service binds to \`127.0.0.1:8789\` only.

## Function / Tool Calling

\`GET /tools\` exposes JSON Schemas.
\`POST /tools/call\` accepts:

\`\`\`json
{
  "name": "search_workspace",
  "arguments": {
    "query": "R-000",
    "scope": "drive",
    "limit": 20
  }
}
\`\`\`

For \`scope=drive\`, this first implementation searches the configured local workspace filesystem. Its provider is explicitly reported as \`LOCAL_FILESYSTEM_WORKSPACE\`; it does **not** impersonate Google Drive. \`mail\` and \`chat\` return \`AUTH_UNBOUND\` until a real authenticated adapter is connected.

\`record_observation\` appends an event to the event log. It does not edit or delete original source files.

## Persistence design

1. **Event Sourcing:** append-only JSONL events with separate event time, observation time, actor, source pointer, payload reference and previous-event hash. Replay rebuilds an index projection.
2. **Content-Addressable Storage:** payloads are SHA-256-addressed and written once. Duplicate payloads reuse the same blob; a read verifies its hash.
3. **Temporal RAG:** the initial retriever is timestamp-filtered lexical retrieval. A vector adapter can be injected. Until a real embedding provider is bound, responses explicitly say \`NOT_BOUND_NO_EMBEDDINGS_CLAIMED\`; no fake vectors are generated.
4. **PowerCore:** action allowlist, request-size ceiling and rate budget.
5. **RealityGate:** verified fact, derived mapping and simulation preview are distinct result types.

## Safety and unlock

- Destructive actions (\`delete_all\`, \`erase_history\`, \`destroy_universe\`, \`reset_source\`, \`overwrite_source\`, \`rewrite_past\`) are hard-denied.
- “Reality bending” and “illusion” are simulation previews only. They cannot alter physical laws, hide evidence or change provider state.
- The supplied passphrase is **not stored in source, config, logs, Git or this README**. The unlock endpoint stays LOCKED until a real OS secure-store verifier is bound. A chat message or environment variable is not accepted as proof of authorization.
- The event ledger is append-only; removing an item from a projection never deletes its original source or CAS blob.

## Provider integrations

The repo contains X-TIME and Template Creator source instructions. This backend keeps provider state explicit:
- local workspace search: callable;
- Google Drive HOME_SOURCE: not connected to this backend;
- mail/chat: auth unbound;
- Firecrawl and Plugin Creator: connection required before their tools can run;
- Template Creator: a reusable plugin template is included, while the source skill remains the integration guide.

No Firecrawl crawl, Plugin Creator session or Google Drive write is claimed by this local build.
