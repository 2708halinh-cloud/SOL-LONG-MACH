import assert from "node:assert/strict";
import { scalar, adamWStep, trainControlPolicy, trainControlPolicySequence, CONTROL_IDS } from "./backpropagation.mjs";

const x = scalar(3, "x");
const loss = x.mul(x).add(x.mul(2));
loss.backward();
assert.equal(loss.value, 15);
assert.equal(x.grad, 8);

const step = adamWStep([0.5, 0.5], [1, -1], {}, { learningRate: 0.1, weightDecay: 0 });
assert.equal(step.state.step, 1);
assert.ok(step.parameters[0] < 0.5);
assert.ok(step.parameters[1] > 0.5);

const trained = trainControlPolicy({
  strengths: CONTROL_IDS.map(() => 0.5),
  errorWeights: CONTROL_IDS.map(() => 1),
  steps: 80
});
assert.equal(trained.autodiff, "REVERSE_MODE");
assert.equal(trained.optimizer, "AdamW");
assert.equal(trained.hosted_model_weights_changed, false);
assert.ok(trained.loss_after_update < trained.loss_initial);
assert.ok(trained.strengths.every(value => value >= 0 && value <= 1));

const adaptive = trainControlPolicySequence({
  strengths: CONTROL_IDS.map(() => 0.5),
  batches: [
    { errorWeights: CONTROL_IDS.map((_, i) => i < 5 ? 1 : 0.2), steps: 3 },
    { errorWeights: CONTROL_IDS.map((_, i) => i >= 5 ? 1 : 0.1), steps: 3 }
  ]
});
assert.equal(adaptive.step, 6);
assert.equal(adaptive.non_stationarity, "BATCH_ERROR_WEIGHTS_CHANGED_WITH_CARRIED_OPTIMIZER_STATE");
assert.ok(adaptive.strengths.every(value => value >= 0 && value <= 1));

console.log("GATE_CLASS autodiff/AdamW tests passed: 12 assertions");
