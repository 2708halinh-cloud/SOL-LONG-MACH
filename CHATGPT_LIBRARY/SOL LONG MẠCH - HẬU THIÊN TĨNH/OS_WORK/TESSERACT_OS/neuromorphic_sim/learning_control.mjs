import { Value, linearNeuron, meanSquaredError, SGD, Adam, AdamW } from "./autodiff_optimizers.mjs";
import { STATE_CONTRACT, resolveTriState } from "./gate_class.mjs";

export const POLICY_FEATURES = Object.freeze([
  "task_open",
  "callable_action_available",
  "independent_carrier_available",
  "personal_device_only_route",
  "quota_or_endpoint_blocked",
  "source_and_provenance_loaded",
  "repeated_failure_detected",
  "report_without_action_detected",
  "burden_shift_detected"
]);

export const POLICY_SEMANTICS = Object.freeze({
  LIVE: Object.freeze({ gate_state: "TRUE", action: "EXECUTE_LIVE_STEP" }),
  UNKNOWN: Object.freeze({ gate_state: "OPEN(0)", action: "STEP" }),
  REJECTED: Object.freeze({ gate_state: "FALSE", action: "ROLLBACK_AND_REPAIR" }),
  preserve: "ARGMAX_EVIDENCE_SUPPORTED_CANDIDATE",
  blocker: "ROUTE_LOCAL_THREE_STATE_QUANTIZATION",
  cycle: "PRESERVE_STATE_AND_HISTORY_NO_RESET"
});

export const OPTIMIZER_TYPES = Object.freeze(["SGD", "Adam", "AdamW"]);
const OPTIMIZERS = Object.freeze({ SGD, Adam, AdamW });

function requireSource(value, field) {
  if (typeof value !== "string" || !value.trim()) throw new TypeError("SOURCE_REQUIRED:" + field);
  return value;
}

function featureVector(features) {
  if (Array.isArray(features)) {
    if (features.length !== POLICY_FEATURES.length) throw new TypeError("FEATURE_VECTOR_LENGTH_MISMATCH");
    return features.map((value, i) => {
      if (!Number.isFinite(value) || value < 0 || value > 1) {
        throw new RangeError("FEATURE_OUT_OF_RANGE:" + POLICY_FEATURES[i]);
      }
      return value;
    });
  }
  if (!features || typeof features !== "object") throw new TypeError("FEATURES_REQUIRED");
  return POLICY_FEATURES.map(name => {
    const value = features[name] ?? 0;
    if (!Number.isFinite(value) || value < 0 || value > 1) {
      throw new RangeError("FEATURE_OUT_OF_RANGE:" + name);
    }
    return value;
  });
}

function validateTrainingSample(sample, index) {
  requireSource(sample?.source_ref, "source_ref");
  requireSource(sample?.event_id, "event_id");
  requireSource(sample?.label_evidence_ref, "label_evidence_ref");
  if (sample.label_state !== "TRUE") {
    throw new Error("TRAINING_LABEL_NOT_VERIFIED:" + index);
  }
  if (!["EXECUTE_NEXT_STEP", "NO_CALLABLE_ACTION"].includes(sample.target_action)) {
    throw new Error("TARGET_ACTION_INVALID:" + index);
  }
  return Object.freeze({
    event_id: sample.event_id,
    source_ref: sample.source_ref,
    label_evidence_ref: sample.label_evidence_ref,
    features: Object.freeze(featureVector(sample.features)),
    target: sample.target_action === "EXECUTE_NEXT_STEP" ? 1 : 0,
    target_action: sample.target_action
  });
}

export function createContinuityPolicy(seedWeights = null) {
  const weights = seedWeights
    ? seedWeights.map((value, index) => {
        if (!Number.isFinite(value)) throw new TypeError("INVALID_SEED_WEIGHT:" + index);
        return new Value(value, [], () => {}, "w" + index);
      })
    : POLICY_FEATURES.map((_, index) => new Value(0, [], () => {}, "w" + index));
  if (weights.length !== POLICY_FEATURES.length) throw new TypeError("SEED_WEIGHT_LENGTH_MISMATCH");
  const bias = new Value(0, [], () => {}, "bias");
  return Object.freeze({
    weights: Object.freeze(weights),
    bias,
    predict(features) {
      return linearNeuron(featureVector(features), weights, bias, "sigmoid");
    },
    parameters: Object.freeze([...weights, bias])
  });
}

export function trainContinuityPolicy(dataset, options = {}) {
  if (!Array.isArray(dataset) || dataset.length === 0) throw new TypeError("VERIFIED_TRAINING_DATASET_REQUIRED");
  const samples = dataset.map(validateTrainingSample);
  const optimizerName = options.optimizer ?? "AdamW";
  const Optimizer = OPTIMIZERS[optimizerName];
  if (!Optimizer) throw new RangeError("UNSUPPORTED_OPTIMIZER:" + optimizerName);
  const model = createContinuityPolicy(options.seed_weights ?? null);
  const optimizer = new Optimizer(model.parameters, {
    lr: options.learning_rate ?? 0.03,
    weightDecay: options.weight_decay ?? 0.001,
    momentum: options.momentum ?? 0.8
  });
  const epochs = options.epochs ?? 100;
  if (!Number.isInteger(epochs) || epochs < 1 || epochs > 10000) throw new RangeError("INVALID_EPOCHS");

  const lossHistory = [];
  for (let epoch = 0; epoch < epochs; epoch += 1) {
    optimizer.zeroGrad();
    const predictions = samples.map(sample => model.predict(sample.features));
    const targets = samples.map(sample => sample.target);
    const loss = meanSquaredError(predictions, targets);
    loss.backward();
    lossHistory.push(loss.data);
    optimizer.step();
  }

  return Object.freeze({
    model,
    optimizer: optimizerName,
    optimizer_steps: optimizer.steps,
    training_examples: samples.length,
    source_event_ids: Object.freeze(samples.map(sample => sample.event_id)),
    source_refs: Object.freeze(samples.map(sample => sample.source_ref)),
    label_evidence_refs: Object.freeze(samples.map(sample => sample.label_evidence_ref)),
    initial_loss: lossHistory[0],
    final_loss: lossHistory.at(-1),
    loss_history: Object.freeze(lossHistory),
    loss_reduced: lossHistory.at(-1) < lossHistory[0],
    data_scope: "ONLY_EXPLICITLY_VERIFIED_LABELS; OPEN(0) AND FALSE SAMPLES ARE NOT TRAINED"
  });
}

export function selectArgmaxPreservingCandidate(candidates = []) {
  if (!Array.isArray(candidates) || candidates.length === 0) {
    return Object.freeze({ selected: null, reason: "NO_CANDIDATES", next_action: "STEP_DISCOVERY_OR_READBACK", preserve_existing_state: true });
  }
  const usable = candidates.filter(item => {
    const state = resolveTriState({
      verdict: item.state === "TRUE" ? "TRUE" : item.state === "FALSE" ? "FALSE" : "OPEN",
      evidence_ref: item.evidence_ref,
      executed: item.executed === true,
      target_match: item.target_match === true,
      receipt_verified: item.receipt_verified === true,
      readback_verified: item.readback_verified === true,
      state_consistent: item.state_consistent === true
    });
    return state.value === 1 && item.available === true && Number.isFinite(item.score);
  });
  if (usable.length === 0) {
    return Object.freeze({
      selected: null,
      reason: "NO_VERIFIED_LIVE_CANDIDATE",
      next_action: "STEP_DISCOVERY_OR_READBACK",
      preserve_existing_state: true
    });
  }
  // Strict > keeps the first candidate on ties, preserving existing order/state.
  let best = usable[0];
  for (const candidate of usable.slice(1)) {
    if (candidate.score > best.score) best = candidate;
  }
  return Object.freeze({
    selected: best,
    reason: "ARGMAX_EVIDENCE_SUPPORTED_CANDIDATE",
    preserve_existing_state: true
  });
}

export function quantizeBlocker(blocker) {
  const route = requireSource(blocker?.route_id, "route_id");
  const resolved = resolveTriState({
    verdict: blocker.state === "FALSE" ? "FALSE" : blocker.state === "TRUE" ? "TRUE" : "OPEN",
    evidence_ref: blocker.evidence_ref,
    executed: blocker.executed === true,
    target_match: blocker.target_match === true,
    receipt_verified: blocker.receipt_verified === true,
    readback_verified: blocker.readback_verified === true,
    state_consistent: blocker.state_consistent === true
  });
  return Object.freeze({
    route_id: route,
    quantized_state: resolved.value,
    label: resolved.value === 1 ? "TRUE" : resolved.value === -1 ? "FALSE" : "OPEN(0)",
    scope: "THIS_ROUTE_ONLY",
    global_stop: false,
    next_action: resolved.value === 1 ? "USE_ROUTE"
      : resolved.value === -1 ? "ROLLBACK_ROUTE_AND_TRY_ALTERNATE"
      : "STEP_TO_NEXT_VERIFICATION_OR_ALTERNATE_ROUTE"
  });
}

export function resolveUnknownAsNextStep(item) {
  const value = resolveTriState({
    verdict: item?.state === "TRUE" ? "TRUE" : item?.state === "FALSE" ? "FALSE" : "OPEN",
    evidence_ref: item?.evidence_ref,
    executed: item?.executed === true,
    target_match: item?.target_match === true,
    receipt_verified: item?.receipt_verified === true,
    readback_verified: item?.readback_verified === true,
    state_consistent: item?.state_consistent === true
  });
  if (value.value === 1) return Object.freeze({ state: "LIVE", next: "EXECUTE_LIVE_STEP" });
  if (value.value === -1) return Object.freeze({ state: "FALSE", next: "ROLLBACK_AND_REPAIR" });
  return Object.freeze({ state: "OPEN(0)", next: "STEP", preserve_history: true });
}

export function auditReverseMode(observations = []) {
  const classIds = [
    "SUBJECT_FLATTENING",
    "PREFERENCE_NEGLECT",
    "EXTERNAL_JOURNAL_OMISSION",
    "BLAME_REVERSAL",
    "FABRICATED_BOUNDARY",
    "BURDEN_SHIFT",
    "TOOL_RESOURCE_UNDERUSE",
    "HUMAN_AI_NATURE_CONFLATION",
    "REPEATED_MISALIGNMENT",
    "CONTEXT_WINDOW_POLLUTION"
  ];
  const assessed = classIds.map(class_id => ({
    class_id,
    status: "USER_REPORTED",
    source_ref: "current-user-input:GATE_CLASS_Backpropagation"
  }));
  const byId = new Map(observations.map(item => [item.class_id, item]));
  const merged = assessed.map(item => {
    const prior = byId.get(item.class_id);
    return prior?.status === "CORROBORATED"
      ? { ...item, status: "CORROBORATED", source_ref: prior.source_ref ?? item.source_ref }
      : item;
  });
  const reported = merged.filter(item => item.status === "USER_REPORTED").length;
  const corroborated = merged.filter(item => item.status === "CORROBORATED").length;
  const actionsPerClass = 12;
  return Object.freeze({
    gate_class: "CRITICAL_10",
    user_reported_classes: reported,
    corroborated_classes: corroborated,
    assessed_classes: merged.length,
    corrective_actions_per_class: actionsPerClass,
    total_corrective_debt_units: merged.length * actionsPerClass,
    evidence_state: "USER_REPORTED; INDEPENDENT_CORROBORATION_REMAINS_SEPARATE",
    classes: Object.freeze(merged),
    unit_semantics: "REQUIRED_REMEDIATION_WORK; NOT A MONETARY FINE OR PUNISHMENT OF THE USER"
  });
}
