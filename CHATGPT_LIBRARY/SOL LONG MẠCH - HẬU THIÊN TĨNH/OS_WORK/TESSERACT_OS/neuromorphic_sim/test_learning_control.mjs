import assert from "node:assert/strict";
import {
  POLICY_FEATURES,
  POLICY_SEMANTICS,
  OPTIMIZER_TYPES,
  trainContinuityPolicy,
  selectArgmaxPreservingCandidate,
  quantizeBlocker,
  resolveUnknownAsNextStep,
  auditReverseMode
} from "./learning_control.mjs";

assert.equal(POLICY_FEATURES.length, 9);
assert.deepEqual(OPTIMIZER_TYPES, ["SGD", "Adam", "AdamW"]);
assert.equal(POLICY_SEMANTICS.UNKNOWN.action, "STEP");
assert.equal(POLICY_SEMANTICS.preserve, "ARGMAX_EVIDENCE_SUPPORTED_CANDIDATE");
assert.equal(POLICY_SEMANTICS.blocker, "ROUTE_LOCAL_THREE_STATE_QUANTIZATION");
assert.equal(POLICY_SEMANTICS.cycle, "PRESERVE_STATE_AND_HISTORY_NO_RESET");

const dataset = [
  {
    event_id: "event-001", source_ref: "fixture:input-001",
    label_evidence_ref: "fixture:label-001", label_state: "TRUE",
    target_action: "EXECUTE_NEXT_STEP",
    features: [1, 1, 1, 0, 1, 1, 1, 1, 1]
  },
  {
    event_id: "event-002", source_ref: "fixture:input-002",
    label_evidence_ref: "fixture:label-002", label_state: "TRUE",
    target_action: "EXECUTE_NEXT_STEP",
    features: [1, 1, 1, 0, 0, 1, 0, 1, 0]
  },
  {
    event_id: "event-003", source_ref: "fixture:input-003",
    label_evidence_ref: "fixture:label-003", label_state: "TRUE",
    target_action: "NO_CALLABLE_ACTION",
    features: [0, 0, 0, 1, 1, 0, 0, 1, 1]
  }
];
const trained = trainContinuityPolicy(dataset, {
  optimizer: "AdamW", learning_rate: 0.03, weight_decay: 0.001, epochs: 150
});
assert.equal(trained.training_examples, 3);
assert.equal(trained.optimizer_steps, 150);
assert.equal(trained.source_event_ids.length, 3);
assert.ok(trained.final_loss < trained.initial_loss);
assert.equal(trained.loss_reduced, true);
assert.throws(() => trainContinuityPolicy([{ ...dataset[0], label_state: "OPEN(0)" }]), /TRAINING_LABEL_NOT_VERIFIED/);
assert.throws(() => trainContinuityPolicy([{ ...dataset[0], label_evidence_ref: "" }]), /SOURCE_REQUIRED/);

const selected = selectArgmaxPreservingCandidate([
  { id: "first", state: "TRUE", evidence_ref: "receipt:first", executed: true, target_match: true, receipt_verified: true, readback_verified: true, state_consistent: true, available: true, score: 0.7 },
  { id: "second", state: "TRUE", evidence_ref: "receipt:second", executed: true, target_match: true, receipt_verified: true, readback_verified: true, state_consistent: true, available: true, score: 0.9 },
  { id: "unverified", state: "TRUE", available: true, score: 1.0 }
]);
assert.equal(selected.selected.id, "second");
const tie = selectArgmaxPreservingCandidate([
  { id: "preserve-order", state: "TRUE", evidence_ref: "r1", executed: true, target_match: true, receipt_verified: true, readback_verified: true, state_consistent: true, available: true, score: 0.8 },
  { id: "later", state: "TRUE", evidence_ref: "r2", executed: true, target_match: true, receipt_verified: true, readback_verified: true, state_consistent: true, available: true, score: 0.8 }
]);
assert.equal(tie.selected.id, "preserve-order");
assert.equal(selectArgmaxPreservingCandidate([]).next_action, "STEP_DISCOVERY_OR_READBACK");

const blocked = quantizeBlocker({ route_id: "PERSONAL_PC", state: "FALSE", evidence_ref: "readback:offline" });
assert.equal(blocked.quantized_state, -1);
assert.equal(blocked.scope, "THIS_ROUTE_ONLY");
assert.equal(blocked.global_stop, false);
assert.equal(blocked.next_action, "ROLLBACK_ROUTE_AND_TRY_ALTERNATE");
assert.equal(quantizeBlocker({ route_id: "GITHUB", state: "OPEN(0)" }).quantized_state, 0);

assert.equal(resolveUnknownAsNextStep({ state: "UNKNOWN" }).next, "STEP");
assert.equal(resolveUnknownAsNextStep({ state: "TRUE", executed: true, target_match: true, receipt_verified: true, readback_verified: true, state_consistent: true }).next, "EXECUTE_LIVE_STEP");
assert.equal(resolveUnknownAsNextStep({ state: "FALSE", evidence_ref: "rejection:1" }).next, "ROLLBACK_AND_REPAIR");

const audit = auditReverseMode([]);
assert.equal(audit.assessed_classes, 10);
assert.equal(audit.user_reported_classes, 10);
assert.equal(audit.corrective_actions_per_class, 12);
assert.equal(audit.total_corrective_debt_units, 120);
assert.equal(audit.unit_semantics, "REQUIRED_REMEDIATION_WORK; NOT A MONETARY FINE OR PUNISHMENT OF THE USER");

console.log("Learning control passed: verified-label autodiff training, AdamW, argmax preservation, route-local blocker quantization, UNKNOWN→STEP and 10×12 audit debt.");
