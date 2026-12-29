# Workflow Automation design: HOSPOSIK repeat loop

Workflow Automation was used to map the work and generate a recipe. Its recipe tool returns a design only; it does not query DNS, probe the device, call Cloudflare DNS/Tunnel APIs, or deploy HOSPOSIK.

The actual recurring source-level executor is GitHub Actions:
- push/manual CI on the source branch;
- every-15-minute endpoint and Cloudflare DNS-over-HTTPS probe once this workflow is on the repository default branch;
- integration tests for local DNS, SQLite persistence, agent routing, SSE, authenticated WebSocket and browser-ticket handoff;
- JSON probe receipt uploaded to the workflow run as an artifact.

The loop remains OPEN until the exact origin, DNS/TLS route, authenticated WebSocket and same-event readback all pass. A scheduled probe repeats observation; each source repair still requires its own CI run and receipt.