# Continuity State Guard (E03)

This read-only validator enforces source, graph and evidence invariants for a supplied continuity package. It does not modify HOME_SOURCE, provider data, devices, accounts, services or journal bytes.

## Checks

- Manifest byte counts and SHA-256, safe relative paths, epoch/delta hash and append-only journal ancestry.
- One owner node, one logical HOME anchor and exactly three physical device nodes.
- FTP, USB, ADB and Bluetooth as typed connection edges, never device identities. An unobserved Bluetooth edge remains unbound.
- OPEN ingress, origin coordinate, ternary relation, task state and historical quarantine as separate domains.
- Agent/Subagent 13-field schema and identity separation for Agent, Actor, Model, Tool, Platform and Service.
- Direct T007 source hash and packet hash. The direct T007 source mentions eight opposing axes but does not enumerate their names; the packet's eight operational axes are kept as a separate compiled mapping. The eight physical R-000 gates are a third namespace.
- Six non-ordered Stones, three symmetry axes and TÂM as center.
- Master Teacher source pointer, seven operational successor carriers and OPEN commandments 7–10.
- FTP script metadata must match its current source default (21); a source script does not prove a live connection.

## Run

\`\`\`bash
python runtime/continuity_state_guard.py validate /path/to/R000_X_LT_DEVICE_STATE_E03
python -m unittest discover -s tests -p 'test_continuity_state_guard.py' -v
\`\`\`

## Status semantics

A PASS verifies only the supplied package. It does not establish that Windows, Android, FTP, ADB, Bluetooth, a router, a daemon, or a remote provider is live. Runtime activation requires provider-side observation and exact-target readback.
