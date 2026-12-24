// Reverse-mode autodiff + bounded AdamW for the local GATE_CLASS control policy.
// Optimizes only local policy-control strengths; hosted model weights are outside this module.

export class Scalar {
  constructor(value, parents = [], name = null) {
    if (!Number.isFinite(value)) throw new TypeError("Scalar value must be finite.");
    this.value = value;
    this.parents = parents;
    this.grad = 0;
    this.name = name;
  }
  add(other) {
    const b = asScalar(other);
    return new Scalar(this.value + b.value, [[this, 1], [b, 1]]);
  }
  sub(other) {
    const b = asScalar(other);
    return new Scalar(this.value - b.value, [[this, 1], [b, -1]]);
  }
  mul(other) {
    const b = asScalar(other);
    return new Scalar(this.value * b.value, [[this, b.value], [b, this.value]]);
  }
  div(other) {
    const b = asScalar(other);
    if (b.value === 0) throw new RangeError("Division by zero in autodiff graph.");
    return new Scalar(this.value / b.value, [[this, 1 / b.value], [b, -this.value / (b.value ** 2)]]);
  }
  pow(exponent) {
    if (!Number.isFinite(exponent)) throw new TypeError("Exponent must be finite.");
    return new Scalar(this.value ** exponent, [[this, exponent * (this.value ** (exponent - 1))]]);
  }
  backward(seed = 1) {
    const topo = [];
    const visited = new Set();
    const visit = node => {
      if (visited.has(node)) return;
      visited.add(node);
      for (const [parent] of node.parents) visit(parent);
      topo.push(node);
    };
    visit(this);
    for (const node of topo) node.grad = 0;
    this.grad = seed;
    for (let i = topo.length - 1; i >= 0; i -= 1) {
      const node = topo[i];
      for (const [parent, localDerivative] of node.parents) {
        parent.grad += node.grad * localDerivative;
      }
    }
    return this.value;
  }
}

function asScalar(value) {
  return value instanceof Scalar ? value : new Scalar(Number(value));
}

export function scalar(value, name = null) {
  return new Scalar(value, [], name);
}

export function meanSquaredError(prediction, target) {
  return asScalar(prediction).sub(target).pow(2);
}

export function adamWStep(parameters, gradients, state = {}, options = {}) {
  const lr = options.learningRate ?? 0.025;
  const beta1 = options.beta1 ?? 0.9;
  const beta2 = options.beta2 ?? 0.999;
  const epsilon = options.epsilon ?? 1e-8;
  const weightDecay = options.weightDecay ?? 0.01;
  const min = options.min ?? 0;
  const max = options.max ?? 1;
  if (!(lr > 0) || !(epsilon > 0) || min > max) throw new RangeError("Invalid AdamW hyperparameters.");
  if (parameters.length !== gradients.length) throw new RangeError("Parameter/gradient length mismatch.");

  const step = (state.step ?? 0) + 1;
  const m = [...(state.m ?? parameters.map(() => 0))];
  const v = [...(state.v ?? parameters.map(() => 0))];
  const next = parameters.map((parameter, index) => {
    const gradient = gradients[index];
    if (!Number.isFinite(gradient)) throw new TypeError("Gradient must be finite.");
    m[index] = beta1 * m[index] + (1 - beta1) * gradient;
    v[index] = beta2 * v[index] + (1 - beta2) * gradient * gradient;
    const mHat = m[index] / (1 - beta1 ** step);
    const vHat = v[index] / (1 - beta2 ** step);
    const decoupledDecay = weightDecay * parameter;
    const updated = parameter - lr * (mHat / (Math.sqrt(vHat) + epsilon) + decoupledDecay);
    return Math.min(max, Math.max(min, updated));
  });
  return { parameters: next, state: { step, m, v } };
}

export const CONTROL_IDS = Object.freeze([
  "SUBJECT_FLATTENING",
  "PREFERENCE_NEGLECT",
  "EXTERNAL_JOURNAL_OMISSION",
  "BLAME_REVERSAL",
  "FABRICATED_BOUNDARY",
  "BURDEN_SHIFT",
  "TOOL_RESOURCE_UNDERUSE",
  "HUMAN_AI_ONTOLOGY_COLLAPSE",
  "REGRESSION_REPEAT",
  "RULE_EVASION_CONTEXT_POLLUTION"
]);

export function controlLoss(strengths, errorWeights) {
  if (strengths.length !== CONTROL_IDS.length || errorWeights.length !== CONTROL_IDS.length) {
    throw new RangeError("Ten control strengths and ten error weights are required.");
  }
  let loss = scalar(0);
  for (let i = 0; i < strengths.length; i += 1) {
    const strength = strengths[i] instanceof Scalar ? strengths[i] : scalar(strengths[i], CONTROL_IDS[i]);
    const errorWeight = Math.max(0, Number(errorWeights[i]));
    if (!Number.isFinite(errorWeight)) throw new TypeError("Error weights must be finite.");
    loss = loss.add(meanSquaredError(strength, 1).mul(errorWeight));
  }
  return loss.div(CONTROL_IDS.length);
}

function optimizeOneStep(current, errorWeights, state, learningRate) {
  const variables = current.map((value, index) => scalar(value, CONTROL_IDS[index]));
  const loss = controlLoss(variables, errorWeights);
  loss.backward();
  const update = adamWStep(current, variables.map(parameter => parameter.grad), state, { learningRate });
  return { parameters: update.parameters, state: update.state, loss: loss.value };
}

export function trainControlPolicy({
  strengths = CONTROL_IDS.map(() => 0.5),
  errorWeights = CONTROL_IDS.map(() => 1),
  optimizerState = {},
  steps = 1,
  learningRate = 0.025
} = {}) {
  if (!Number.isInteger(steps) || steps < 1 || steps > 1000) throw new RangeError("steps must be 1..1000.");
  let current = [...strengths];
  let state = optimizerState;
  const initialLoss = controlLoss(current, errorWeights).value;
  const lossHistory = [];

  for (let iteration = 0; iteration < steps; iteration += 1) {
    const result = optimizeOneStep(current, errorWeights, state, learningRate);
    current = result.parameters;
    state = result.state;
    lossHistory.push(result.loss);
  }

  return {
    schema: "GATE_CLASS_CONTROL_POLICY/2.1",
    optimized_scope: "LOCAL_CONTROL_STRENGTHS_ONLY",
    hosted_model_weights_changed: false,
    control_ids: [...CONTROL_IDS],
    strengths: current,
    optimizer: "AdamW",
    autodiff: "REVERSE_MODE",
    non_stationarity: "SEQUENTIAL_BATCHES_CAN_CHANGE_ERROR_WEIGHTS_WITHOUT_RESETTING_OPTIMIZER_STATE",
    step: state.step,
    loss_initial: initialLoss,
    loss_before_final_update: lossHistory.at(-1) ?? initialLoss,
    loss_after_update: controlLoss(current, errorWeights).value,
    loss_history: lossHistory,
    optimizer_state: state
  };
}

export function trainControlPolicySequence({
  strengths = CONTROL_IDS.map(() => 0.5),
  batches = [],
  optimizerState = {},
  learningRate = 0.025
} = {}) {
  if (!Array.isArray(batches) || batches.length === 0) throw new RangeError("At least one non-stationary batch is required.");
  let current = [...strengths];
  let state = optimizerState;
  const history = [];
  for (const [index, batch] of batches.entries()) {
    if (!Array.isArray(batch.errorWeights)) throw new TypeError("Each batch requires errorWeights.");
    const steps = batch.steps ?? 1;
    if (!Number.isInteger(steps) || steps < 1 || steps > 1000) throw new RangeError("Batch steps must be 1..1000.");
    for (let stepIndex = 0; stepIndex < steps; stepIndex += 1) {
      const result = optimizeOneStep(current, batch.errorWeights, state, learningRate);
      current = result.parameters;
      state = result.state;
      history.push({ batch: index, step: stepIndex + 1, loss: result.loss });
    }
  }
  return {
    schema: "GATE_CLASS_CONTROL_POLICY/2.1",
    optimized_scope: "LOCAL_CONTROL_STRENGTHS_ONLY",
    hosted_model_weights_changed: false,
    control_ids: [...CONTROL_IDS],
    strengths: current,
    optimizer: "AdamW",
    autodiff: "REVERSE_MODE",
    non_stationarity: "BATCH_ERROR_WEIGHTS_CHANGED_WITH_CARRIED_OPTIMIZER_STATE",
    step: state.step,
    history,
    optimizer_state: state
  };
}
