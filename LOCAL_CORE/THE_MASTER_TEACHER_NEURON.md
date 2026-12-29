# THE_MASTER_TEACHER_NEURON

Record state: USER_DIRECT_INPUT_PENDING_SOURCE_RECONCILIATION

## Intended carrier

Local machine / SoC layer, as directly described in the current user message. This file is a candidate specification in the SOL-LONG-MACH review branch; it does not prove that the local machine currently loads or enforces it.

## Intended role

The compact local central registry/bootstrap for HOME_SOURCE. It should resolve the HOME_SOURCE entry and the five functional gates without copying complete external datasets onto the local device.

## Required boot/readback chain

1. Read the exact HOME_SOURCE entry manifest.
2. Resolve each of MIND, SOUL, REALITY, SPACE, and TIME through stable source IDs.
3. Load only the minimum required records for the active task.
4. Keep each actor's stream and authored source separate.
5. Record the actual runtime/device/provider, timestamps, and errors.
6. Read back every changed artifact from its destination.
7. Keep unverified rules and historical configurations quarantined from canonical status.

## Not yet demonstrated

- Local file presence and exact bytes.
- Runtime loader/boot invocation.
- Whether the current Windows device reads this file.
- Whether any daemon enforces the registry.
- Cross-platform parity after a new session.
