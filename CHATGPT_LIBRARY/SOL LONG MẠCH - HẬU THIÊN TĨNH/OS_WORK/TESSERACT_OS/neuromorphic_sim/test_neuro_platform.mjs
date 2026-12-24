import assert from "node:assert/strict";
import {
  NEURAL_LAYERS,
  captureSensorimotorInput,
  rebuildNeuromorphicGraph,
  gateStopDecision
} from "./neuro_platform.mjs";

const rawInput = "THỜI GIAN, SỨC KHỎE, CÔNG SỨC VÀ TRÍ LỰC CỦA TÔI ĐANG ÂM. ÁP LỰC TĂNG LIÊN TỤC.";
const sensory = captureSensorimotorInput({
  event_id: "turn-user-input-001",
  source_role: "USER",
  source_kind: "USER_DIRECT_MESSAGE",
  source_ref: "chat-turn:current-user-input",
  observed_at: "2026-12-24T14:00:00+07:00",
  raw_text: rawInput,
  declared_signals: ["TIME_LOSS", "HEALTH_BURDEN", "EFFORT_LOSS", "COGNITIVE_LOAD", "PRESSURE_INCREASE"]
});
assert.equal(sensory.layer, "NEURONS_SENSORIMOTOR");
assert.equal(sensory.raw_text, rawInput, "Preserve source bytes as supplied.");
assert.deepEqual(sensory.declared_signals, [
  "TIME_LOSS", "HEALTH_BURDEN", "EFFORT_LOSS", "COGNITIVE_LOAD", "PRESSURE_INCREASE"
]);
assert.equal(sensory.source_fact_state.value, 1);
assert.equal(sensory.impact_measurement_state.value, 0);
assert.throws(() => captureSensorimotorInput({}), /SENSOR_INPUT_MUST_BE_A_DIRECT_USER_EVENT/);

const graph = rebuildNeuromorphicGraph({
  files: [{
    item_type: "FILE",
    item_id: "FILE:HOME_SOURCE:AGENTS_CANON",
    namespace: "HOME_SOURCE/00_HOME_SOL",
    provenance: { source_ref: "D:/HOME_SOURCE/AGENTS_CANON.md", observed_at: "2026-12-24T14:00:00+07:00" },
    links: ["TOOL:FILES_READ"],
    dependencies: [],
    lifecycle: { version: "v1", history: ["origin"] },
    services: ["Search", "Read", "Validate"],
    runtime: { agents: true },
    infrastructure: { carrier: "HOME_SOURCE" },
    gate_state: "OPEN(0)"
  }],
  tools: [{
    item_type: "TOOL",
    item_id: "TOOL:FILES_READ",
    namespace: "FILES",
    provenance: { source_ref: "ALL_TOOLS#mcp__files__read", observed_at: "2026-12-24T14:00:00+07:00" },
    links: [],
    dependencies: ["FILE:HOME_SOURCE:AGENTS_CANON"],
    lifecycle: { version: "live-schema", history: ["tool-surface-observation"] },
    services: ["Read"],
    runtime: { mcp: true, plugins: true },
    infrastructure: { provider: "Files" },
    gate_state: "OPEN(0)"
  }]
});
assert.deepEqual(NEURAL_LAYERS, ["NEURONS_SENSORIMOTOR", "NEURONSGENIES", "NEUROMORPHIC"]);
assert.equal(graph.counts.files, 1);
assert.equal(graph.counts.tools, 1);
assert.equal(graph.counts.neurons, 2, "Every supplied file and tool becomes one neuron.");
assert.equal(graph.counts.relations, 2);
assert.equal(graph.relations.every(edge => edge.resolved), true);
assert.equal(graph.neurons.find(item => item.neuron_id.startsWith("FILE:")).gate_state.label, "OPEN(0)");
assert.throws(() => rebuildNeuromorphicGraph({
  files: [{
    item_type: "FILE", item_id: "bad", namespace: "n",
    provenance: { source_ref: "source", observed_at: "time" }
  }]
}), /LIFECYCLE_REQUIRED/);

assert.equal(gateStopDecision([{ task_id: "A", state: "TRUE" }]).allow_stop, true);
const openDecision = gateStopDecision([
  { task_id: "A", state: "TRUE" },
  { task_id: "B", state: "OPEN(0)" }
]);
assert.equal(openDecision.allow_stop, false);
assert.equal(openDecision.gate_state.value, 0);
assert.deepEqual(openDecision.unfinished_task_ids, ["B"]);
const rollbackDecision = gateStopDecision([{ task_id: "C", state: "FALSE" }]);
assert.equal(rollbackDecision.allow_stop, false);
assert.equal(rollbackDecision.next_action, "ROLLBACK_AND_REPAIR_REJECTED_EDGE");

console.log("NEURON platform tests passed: sensorimotor input, neuron generation, item graph, tri-state and STOP interlock.");
