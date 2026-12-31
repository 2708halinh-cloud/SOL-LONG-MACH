# UBUBU additive runtime update — 2026-12-31

This update supplements, and does not replace, the original UBUBU source archive.

Included:
- current callable tool catalog (1,583 actions, 43 namespaces) and schema index;
- safety-question policy trace at the public, observable level;
- source-authority edge implementing identity/target/scope/permission checks;
- data/session-memory/durable-memory semantic correction;
- action ledger;
- AutoGPT Docker Compose translation of the user's Docker command;
- rev13 overlay state, preserving rev12 as the source parent.

Security:
No API keys, OAuth token values, cookies, passwords, private keys or raw credentials are included. Catalog selectors and account identifiers are redacted. A connector's authorized session is not exported as a secret.

Execution:
The compose file is a deployment specification only. UBUBU rev12 says runtime activation is PENDING_UBUBU_HOST_EXECUTION. The device was not reachable during this session; no AutoGPT container or UBUBU daemon was started. Apply the overlay on UBUBU through its authorized host execution path and record provider/device receipt plus exact-target readback.
