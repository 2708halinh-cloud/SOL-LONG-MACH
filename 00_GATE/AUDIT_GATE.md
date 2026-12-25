# AUDIT GATE — canonical entry route

00_GATE/HOME_SOL/sol-cu-nho/soc/audit_gate.py is the only entry adapter in this root. It loads the one canonical implementation:

    runtime/ggdv_response_gate.py

It does not fork, copy, or shadow that policy file.

## Required order

1. Input capture remains verbatim and is assigned a session ID.
2. The SoC bootloader verifies BIOS files against checksums.sha256.
3. Source/history retrieval is attempted from the configured HOME_SOURCE/local/cloud adapters; each unavailable source is explicitly reported.
4. The Input Gate checks task type, history anchors, source references, and action state.
5. Only an allowed tool/model adapter from the BIOS allowlist can run.
6. The Output Gate validates the response packet. Operational completion requires execution, provider receipt, exact-target readback and corroborated consequence.
7. The final receipt is appended to the single spool, fsynced, committed to the single SQLite WAL database and read back.

## Binary result

- 1 is allowed only for a verified stage/result under the source contract.
- 0 means the stage did not pass; it is not a claim that the whole task disappeared.
- A failed connector does not authorize bypassing the Gate. It triggers another authorized route or a degraded/block decision.
- A narrative summary, an apology, a GitHub commit, or a green unit test does not stand in for a physical Windows readback.

## Audit source

runtime/ggdv_response_gate.py is the source of truth for the GGDV output gate. Confirm it by reading its exact path and SHA-256 through the adapter's source_readback() before changing or upgrading it.
