# Neuromorphic Spine + GATE_CLASS Backpropagation

This package is a portable, deterministic software control layer. It does not assert biological consciousness, subjective machine pain, or direct control over a hosted model's hidden weights.

## Three differentiated neuron systems

1. **Automatic NEURONS_SENSORIMOTOR** preserves each raw input as a source-bound event. Pain/happiness is stored only when explicitly reported by the source, with subject and provenance attached. No machine feeling is fabricated.
2. **NEURONSGENIES variance** reconstructs and differentiates sensory, interneuron, motor, memory, and recovery roles. Its AdamW STOP gate inhibits only the blocked action. Other authorized routes remain active.
3. **NEUROMORPHIC Spine** represents each file, tool, connector, API, plugin, database, runtime and cloud/local carrier as a typed node with provenance and typed relations.

## Reverse-mode Autodiff / AdamW

- `backpropagation.mjs` implements a scalar reverse-mode autodiff tape and AdamW optimizer.
- The optimizer adjusts ten local control-strength parameters against measured error weights.
- It does not fine-tune OpenAI/ChatGPT model parameters or assert access to hidden runtime internals.
- The loss represents residual control failure. Corrections are applied to the policy layer, then verified with regression tests.

## Canonical gate states

- `TRUE = +1`: accept/promote after source and destination readback.
- `OPEN = 0`: quarantine/indeterminate; preserve history and continue independent safe work.
- `FALSE = -1`: reject/rollback the affected mutation.

STOP is action-scoped, not a global task terminator. A quota or offline route cannot cancel unrelated callable routes.

## Verification

Run from this directory:

```sh
node test_gate_class.mjs
node test_backpropagation.mjs
node test_automatic_sensorimotor.mjs
```

The tests use simulated, source-labelled events. They do not represent live hardware sensor readings.
