# Continuity State Guard

This read-only validator enforces the graph and evidence invariants used by the E02 reconstruction. It is designed for CI and local package checks; it does not connect to devices, write to HOME_SOURCE, alter provider data, launch daemons, or modify account credentials.

## Invariants

- One owner node and one logical HOME anchor. \`HOME_SOURCE\` and \`HOME_SOL\` are aliases of that same HOME node.
- Exactly three physical device nodes for this topology: Windows PC, Redmi Note 14 Pro 5G, Xiaomi 12.
- FTP, USB, ADB and Bluetooth remain typed connection edges. They cannot create device identities.
- A Bluetooth endpoint without a readback remains unbound. An unexecuted FTP discovery script remains a route candidate, not a live connection.
- \`OPEN\` is checked in separate domains: signal ingress, origin coordinate, ternary relation, task state, and quarantined historical equivalences.
- A previous conclusion is reusable only when the complete source-plus-semantic \`delta_hash\` is identical.
- The earlier journal must be a byte-prefix of the later journal. Manifest paths are checked against traversal, and every listed file is re-hashed.

## Run

\`\`\`bash
python runtime/continuity_state_guard.py validate /path/to/R000_X_LT_DEVICE_STATE_E02
python -m unittest discover -s tests -p 'test_continuity_state_guard.py' -v
\`\`\`

## Status semantics

A PASS verifies only the package supplied to the validator. It does not establish that Windows, Android, FTP, ADB, Bluetooth, a router, a daemon, or a remote provider is live. Runtime activation requires provider-side observation and exact-target readback.
