// Minimal reverse-mode automatic differentiation for trainable agent-side policies.
// This module updates only the Value parameters supplied to it. It does not update a hosted foundation model.

function asValue(value) {
  return value instanceof Value ? value : new Value(value);
}

export class Value {
  constructor(data, parents = [], backward = () => {}, label = "") {
    if (typeof data !== "number" || !Number.isFinite(data)) {
      throw new TypeError("VALUE_MUST_BE_FINITE_NUMBER");
    }
    this.data = data;
    this.grad = 0;
    this.parents = parents;
    this._backward = backward;
    this.label = label;
  }

  add(other) {
    const b = asValue(other);
    const out = new Value(this.data + b.data, [this, b], () => {
      this.grad += out.grad;
      b.grad += out.grad;
    }, "add");
    return out;
  }

  sub(other) {
    const b = asValue(other);
    const out = new Value(this.data - b.data, [this, b], () => {
      this.grad += out.grad;
      b.grad -= out.grad;
    }, "sub");
    return out;
  }

  mul(other) {
    const b = asValue(other);
    const out = new Value(this.data * b.data, [this, b], () => {
      this.grad += b.data * out.grad;
      b.grad += this.data * out.grad;
    }, "mul");
    return out;
  }

  div(other) {
    const b = asValue(other);
    if (b.data === 0) throw new RangeError("DIVISION_BY_ZERO");
    return this.mul(b.pow(-1));
  }

  pow(exponent) {
    if (typeof exponent !== "number" || !Number.isFinite(exponent)) {
      throw new TypeError("EXPONENT_MUST_BE_FINITE_NUMBER");
    }
    if (this.data < 0 && !Number.isInteger(exponent)) {
      throw new RangeError("NON_REAL_POWER");
    }
    if (this.data === 0 && exponent < 1) {
      throw new RangeError("SINGULAR_POWER_DERIVATIVE");
    }
    const out = new Value(this.data ** exponent, [this], () => {
      this.grad += exponent * (this.data ** (exponent - 1)) * out.grad;
    }, "pow");
    return out;
  }

  neg() {
    return this.mul(-1);
  }

  tanh() {
    const value = Math.tanh(this.data);
    const out = new Value(value, [this], () => {
      this.grad += (1 - value * value) * out.grad;
    }, "tanh");
    return out;
  }

  relu() {
    const value = Math.max(0, this.data);
    const out = new Value(value, [this], () => {
      this.grad += (this.data > 0 ? 1 : 0) * out.grad;
    }, "relu");
    return out;
  }

  sigmoid() {
    const value = 1 / (1 + Math.exp(-this.data));
    const out = new Value(value, [this], () => {
      this.grad += value * (1 - value) * out.grad;
    }, "sigmoid");
    return out;
  }

  backward() {
    const topology = [];
    const visited = new Set();
    const visit = node => {
      if (visited.has(node)) return;
      visited.add(node);
      for (const parent of node.parents) visit(parent);
      topology.push(node);
    };
    visit(this);
    for (const node of topology) node.grad = 0;
    this.grad = 1;
    for (let index = topology.length - 1; index >= 0; index -= 1) {
      topology[index]._backward();
    }
    return topology;
  }
}

export function linearNeuron(inputs, weights, bias, activation = "identity") {
  if (!Array.isArray(inputs) || !Array.isArray(weights) || inputs.length === 0 || inputs.length !== weights.length) {
    throw new TypeError("INPUT_WEIGHT_LENGTH_MISMATCH");
  }
  let total = asValue(bias);
  for (let index = 0; index < inputs.length; index += 1) {
    total = total.add(asValue(inputs[index]).mul(asValue(weights[index])));
  }
  if (activation === "identity") return total;
  if (activation === "relu") return total.relu();
  if (activation === "tanh") return total.tanh();
  if (activation === "sigmoid") return total.sigmoid();
  throw new RangeError("UNSUPPORTED_ACTIVATION");
}

export function meanSquaredError(predictions, targets) {
  if (!Array.isArray(predictions) || !Array.isArray(targets) ||
      predictions.length === 0 || predictions.length !== targets.length) {
    throw new TypeError("PREDICTION_TARGET_LENGTH_MISMATCH");
  }
  let total = new Value(0);
  for (let index = 0; index < predictions.length; index += 1) {
    const error = asValue(predictions[index]).sub(targets[index]);
    total = total.add(error.pow(2));
  }
  return total.div(predictions.length);
}

function validateParameters(parameters) {
  if (!Array.isArray(parameters) || parameters.length === 0 ||
      parameters.some(parameter => !(parameter instanceof Value))) {
    throw new TypeError("OPTIMIZER_REQUIRES_VALUE_PARAMETERS");
  }
  if (new Set(parameters).size !== parameters.length) {
    throw new TypeError("DUPLICATE_OPTIMIZER_PARAMETER");
  }
  return parameters;
}

class Optimizer {
  constructor(parameters, options = {}) {
    this.parameters = validateParameters(parameters);
    this.lr = options.lr ?? 0.01;
    this.weightDecay = options.weightDecay ?? 0;
    if (!Number.isFinite(this.lr) || this.lr <= 0) throw new RangeError("LEARNING_RATE_MUST_BE_POSITIVE");
    if (!Number.isFinite(this.weightDecay) || this.weightDecay < 0) throw new RangeError("WEIGHT_DECAY_MUST_BE_NONNEGATIVE");
    this.steps = 0;
  }

  zeroGrad() {
    for (const parameter of this.parameters) parameter.grad = 0;
  }
}

export class SGD extends Optimizer {
  constructor(parameters, options = {}) {
    super(parameters, options);
    this.momentum = options.momentum ?? 0;
    if (!Number.isFinite(this.momentum) || this.momentum < 0 || this.momentum >= 1) {
      throw new RangeError("MOMENTUM_MUST_BE_IN_0_1");
    }
    this.velocity = new Map(this.parameters.map(parameter => [parameter, 0]));
  }

  step() {
    this.steps += 1;
    for (const parameter of this.parameters) {
      const gradient = parameter.grad + this.weightDecay * parameter.data;
      const velocity = this.momentum * this.velocity.get(parameter) + gradient;
      this.velocity.set(parameter, velocity);
      parameter.data -= this.lr * velocity;
    }
    return this.steps;
  }
}

class AdaptiveMomentOptimizer extends Optimizer {
  constructor(parameters, options = {}) {
    super(parameters, options);
    this.beta1 = options.beta1 ?? 0.9;
    this.beta2 = options.beta2 ?? 0.999;
    this.epsilon = options.epsilon ?? 1e-8;
    for (const [name, value] of [["beta1", this.beta1], ["beta2", this.beta2]]) {
      if (!Number.isFinite(value) || value < 0 || value >= 1) {
        throw new RangeError(name.toUpperCase() + "_MUST_BE_IN_0_1");
      }
    }
    if (!Number.isFinite(this.epsilon) || this.epsilon <= 0) {
      throw new RangeError("EPSILON_MUST_BE_POSITIVE");
    }
    this.firstMoment = new Map(this.parameters.map(parameter => [parameter, 0]));
    this.secondMoment = new Map(this.parameters.map(parameter => [parameter, 0]));
  }

  update(parameter, gradient, decoupledWeightDecay) {
    const first = this.beta1 * this.firstMoment.get(parameter) + (1 - this.beta1) * gradient;
    const second = this.beta2 * this.secondMoment.get(parameter) + (1 - this.beta2) * gradient * gradient;
    this.firstMoment.set(parameter, first);
    this.secondMoment.set(parameter, second);
    const correctedFirst = first / (1 - this.beta1 ** this.steps);
    const correctedSecond = second / (1 - this.beta2 ** this.steps);
    if (decoupledWeightDecay) {
      parameter.data *= (1 - this.lr * this.weightDecay);
    }
    parameter.data -= this.lr * correctedFirst / (Math.sqrt(correctedSecond) + this.epsilon);
  }
}

export class Adam extends AdaptiveMomentOptimizer {
  step() {
    this.steps += 1;
    for (const parameter of this.parameters) {
      const gradient = parameter.grad + this.weightDecay * parameter.data;
      this.update(parameter, gradient, false);
    }
    return this.steps;
  }
}

export class AdamW extends AdaptiveMomentOptimizer {
  step() {
    this.steps += 1;
    for (const parameter of this.parameters) {
      this.update(parameter, parameter.grad, true);
    }
    return this.steps;
  }
}

export function backpropagate(loss) {
  if (!(loss instanceof Value)) throw new TypeError("LOSS_MUST_BE_A_VALUE");
  const topology = loss.backward();
  return Object.freeze({
    loss: loss.data,
    gradient_nodes: topology.length,
    gradients: Object.freeze(topology.map(node => Object.freeze({
      label: node.label,
      value: node.data,
      gradient: node.grad
    })))
  });
}

export function finiteDifference(operatingPoint, scalarFunction, delta = 1e-5) {
  if (!Number.isFinite(operatingPoint) || typeof scalarFunction !== "function" ||
      !Number.isFinite(delta) || delta <= 0) {
    throw new TypeError("INVALID_FINITE_DIFFERENCE_INPUT");
  }
  const right = scalarFunction(operatingPoint + delta);
  const left = scalarFunction(operatingPoint - delta);
  if (!Number.isFinite(right) || !Number.isFinite(left)) {
    throw new TypeError("FINITE_DIFFERENCE_FUNCTION_MUST_RETURN_FINITE_NUMBER");
  }
  return (right - left) / (2 * delta);
}
