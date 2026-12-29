# HOSPOSIK LOOP — WORKFLOW AUTOMATION

- Monitoring interval: every 15 minutes.
- Retry policy: up to 3 retries at 1, 5 and 15 minutes for transient network failures.
- Deterministic HTTP 407 is not retried; it goes to the proxy-authentication branch.
- Duplicate guard for event-driven notifications: `payload.event_id`.
- Workflow map estimate: 15 minutes/run, 60 runs/month, 38% automatable, 5.7 automated hours/month.
- Actual executor: GitHub Actions workflow `.github/workflows/hosposik-agent-network.yml`.
- Each scheduled run appends a probe JSON under `CURRENT_RUNTIME/PROBES/` and a SHA-256-linked line to `CURRENT_RUNTIME/PROBE_CHAIN.jsonl`.
- OPEN keeps the loop active. A proxy TCP connection is never counted as an origin connection.
- Workflow Automation creates the design/map; GitHub Actions performs the recurring checks.
- No proxy credentials, HOSPOSIK token, cookies or private keys are written to these artifacts.
