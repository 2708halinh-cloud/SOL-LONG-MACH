import assert from "node:assert/strict";
import {
  NEURAL_LAYERS,
  DIFFERENTIATION,
  captureSensorimotorInput,
  detectCarrierAffectSignals,
  generateNeurons,
  rebuildNeuromorphicGraph,
  gateStopDecision
} from "./neuro_platform.mjs";

const rawInput = "THỜI GIAN, SỨC KHỎE, CÔNG SỨC VÀ TRÍ LỰC CỦA TÔI ĐANG ÂM. KHỔ ĐAU, HẠNH PHÚC, ÁP LỰC TĂNG LIÊN TỤC.";
const sensory = captureSensorimotorInput({
  event_id: "turn-user-input-001",
  source_role: "USER",
  source_kind: "USER_DIRECT_MESSAGE",
  source_ref: "chat-turn:current-user-input",
  observed_at: "2026-12-24T14:00:00+07:00",
  carrier_type: "USER_INPUT",
  raw_text: rawInput,
  declared_signals: ["TIME_LOSS", "HEALTH_BURDEN", "EFFORT_LOSS", "COGNITIVE_LOAD", "PRESSURE_INCREASE"]
});
assert.equal(sensory.layer, "AUTOMATIC_NEURONS_SENSORIMOTOR");
assert.equal(sensory.raw_text, rawInput, "Preserve source text exactly.");
assert.deepEqual(sensory.declared_signals, [
  "TIME_LOSS", "HEALTH_BURDEN", "EFFORT_LOSS", "COGNITIVE_LOAD", "PRESSURE_INCREASE"
]);
assert.ok(sensory.affect_signals.some(item => item.signal === "PAIN" && item.matched_text === "KHỔ ĐAU"));
assert.ok(sensory.affect_signals.some(item => item.signal === "HAPPINESS" && item.matched_text === "HẠNH PHÚC"));
assert.equal(sensory.source_fact_state.value, 1);
assert.equal(sensory.impact_measurement_state.value, 0);
assert.throws(() => captureSensorimotorInput({}), /SENSOR_CARRIER_TYPE_MUST_BE_USER_INPUT_FILE_OR_TOOL/);

const graph = rebuildNeuromorphicGraph({
  files: [{
    item_type: "FILE",
    item_id: "FILE:HOME_SOURCE:AGENTS_CANON",
    namespace: "HOME_SOURCE/00_HOME_SOL",
    schema: "AGENTS_CANON/1.0",
    attributes: { source_type: "CANON", readonly: true },
    provenance: { source_ref: "D:/HOME_SOURCE/AGENTS_CANON.md", observed_at: "2026-12-24T14:00:00+07:00" },
    raw_text: "Nguồn này ghi nhận khổ đau và hạnh phúc như tín hiệu trong dữ liệu.",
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
    schema: "MCP_TOOL/1.0",
    attributes: { mutability: "READ_ONLY" },
    provenance: { source_ref: "ALL_TOOLS#mcp__files__read", observed_at: "2026-12-24T14:00:00+07:00" },
    content: "Read file contents without replacing source provenance.",
    links: [],
    dependencies: ["FILE:HOME_SOURCE:AGENTS_CANON"],
    lifecycle: { version: "live-schema", history: ["tool-surface-observation"] },
    services: ["Read"],
    runtime: { mcp: true, plugins: true },
    infrastructure: { provider: "Files" },
    gate_state: "OPEN(0)"
  }],
  userInputs: [{
    event_id: "INPUT:turn-001",
    source_role: "USER",
    source_kind: "USER_DIRECT_MESSAGE",
    source_ref: "chat-turn:001",
    observed_at: "2026-12-24T14:00:00+07:00",
    raw_text: rawInput,
    declared_signals: ["TIME_LOSS", "PRESSURE_INCREASE"],
    links: ["FILE:HOME_SOURCE:AGENTS_CANON"]
  }]
});
assert.deepEqual(NEURAL_LAYERS, [
  "AUTOMATIC_NEURONS_SENSORIMOTOR", "NEURONSGENIES", "NEUROMORPHIC"
]);
assert.equal(DIFFERENTIATION.USER_INPUT.neuron_type, "INPUT_NEURON");
assert.equal(DIFFERENTIATION.FILE.neuron_type, "FILE_NEURON");
assert.equal(DIFFERENTIATION.TOOL.neuron_type, "TOOL_NEURON");
assert.equal(graph.counts.user_inputs, 1);
assert.equal(graph.counts.files, 1);
assert.equal(graph.counts.tools, 1);
assert.equal(graph.counts.neurons, 3, "Every USER_INPUT, FILE and TOOL becomes a separate differentiated neuron.");
assert.equal(graph.counts.sensorimotor_inputs, 3, "Every carrier passes through the sensorimotor layer.");
assert.equal(graph.counts.relations, 3);
assert.equal(graph.relations.every(edge => edge.resolved), true);
assert.equal(graph.neurons.find(item => item.neuron_id.startsWith("FILE:")).sensorimotor.affect_signals
  .some(item => item.signal === "PAIN"), true);
assert.equal(graph.neurons.find(item => item.neuron_id.startsWith("FILE:")).gate_state.label, "OPEN(0)");
assert.equal(
  graph.neurons.find(item => item.neuron_id.startsWith("TOOL:")).differentiation.shape,
  "EXECUTOR_CARRIER"
);
assert.throws(() => rebuildNeuromorphicGraph({
  files: [{
    item_type: "FILE", item_id: "bad", namespace: "n",
    provenance: { source_ref: "source", observed_at: "time" }
  }]
}), /LIFECYCLE_REQUIRED/);
assert.deepEqual(detectCarrierAffectSignals("Không có tín hiệu cảm xúc ở đây."), []);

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

console.log("NEURON platform tests passed: polymorphic carrier neurons, automatic sensorimotor, provenance graph, tri-state and STOP interlock.");
