import assert from "node:assert/strict";
import {
  Value, linearNeuron, meanSquaredError,
  SGD, Adam, AdamW, backpropagate, finiteDifference
} from "./autodiff_optimizers.mjs";

const x = new Value(2, [], () => {}, "x");
const loss = x.pow(2).add(x.mul(3));
const gradient = backpropagate(loss);
assert.equal(loss.data, 10);
assert.equal(x.grad, 7);
assert.ok(Math.abs(x.grad - finiteDifference(2, value => value * value + 3 * value)) < 1e-6);
assert.ok(gradient.gradient_nodes >= 4);

const w = new Value(2, [], () => {}, "weight");
const b = new Value(1, [], () => {}, "bias");
const output = linearNeuron([new Value(3)], [w], b, "identity");
assert.equal(output.data, 7);
output.backward();
assert.equal(w.grad, 3);
assert.equal(b.grad, 1);

function train(OptimizerType, options, iterations) {
  const parameter = new Value(-2, [], () => {}, "parameter");
  const optimizer = new OptimizerType([parameter], options);
  const history = [];
  for (let step = 0; step < iterations; step += 1) {
    optimizer.zeroGrad();
    const objective = parameter.sub(3).pow(2);
    objective.backward();
    history.push(objective.data);
    optimizer.step();
  }
  return { parameter, history, optimizer };
}

const sgd = train(SGD, { lr: 0.08, momentum: 0.7 }, 100);
assert.ok(Math.abs(sgd.parameter.data - 3) < 1e-5);
assert.ok(sgd.history.at(-1) < sgd.history[0]);

const adam = train(Adam, { lr: 0.05 }, 500);
assert.ok(Math.abs(adam.parameter.data - 3) < 0.01);
assert.ok(adam.history.at(-1) < adam.history[0]);

const adamwParameter = new Value(2);
const adamw = new AdamW([adamwParameter], { lr: 0.1, weightDecay: 0.2 });
adamw.zeroGrad();
adamwParameter.grad = 0;
adamw.step();
assert.ok(Math.abs(adamwParameter.data - 1.96) < 1e-10, "AdamW applies decoupled weight decay.");

assert.throws(() => new SGD([], {}), /OPTIMIZER_REQUIRES_VALUE_PARAMETERS/);
assert.throws(() => new Adam([w, w], {}), /DUPLICATE_OPTIMIZER_PARAMETER/);
assert.throws(() => linearNeuron([1, 2], [1], 0), /INPUT_WEIGHT_LENGTH_MISMATCH/);

console.log("Autodiff tests passed: reverse-mode chain rule, finite-difference check, neuron gradients, SGD, Adam and AdamW.");
