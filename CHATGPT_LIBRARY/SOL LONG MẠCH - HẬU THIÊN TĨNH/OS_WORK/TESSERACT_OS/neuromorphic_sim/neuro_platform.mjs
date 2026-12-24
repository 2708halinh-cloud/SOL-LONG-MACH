import { STATE_CONTRACT, resolveTriState } from "./gate_class.mjs";

export const NEURAL_LAYERS = Object.freeze([
  "NEURONS_SENSORIMOTOR",
  "NEURONSGENIES",
  "NEUROMORPHIC"
]);

const VALID_TYPES = new Set(["FILE", "TOOL"]);
const VALID_STATE_VALUES = new Set([-1, 0, 1]);

function requireText(value, field) {
  if (typeof value !== "string" || !value.trim()) {
    throw new TypeError("REQUIRED_TEXT:" + field);
  }
  return value;
}

function stateValue(value) {
  if (value === "TRUE" || value === "OPEN(0)" || value === "FALSE") {
    if (value === "TRUE") return 1;
    if (value === "FALSE") return -1;
    return 0;
  }
  if (VALID_STATE_VALUES.has(value)) return value;
  return 0;
}

export function captureSensorimotorInput(event) {
  if (!event || event.source_role !== "USER" || event.source_kind !== "USER_DIRECT_MESSAGE") {
    throw new TypeError("SENSOR_INPUT_MUST_BE_A_DIRECT_USER_EVENT");
  }
  const eventId = requireText(event.event_id, "event_id");
  const sourceRef = requireText(event.source_ref, "source_ref");
  const observedAt = requireText(event.observed_at, "observed_at");
  const rawText = requireText(event.raw_text, "raw_text");
  const declaredSignals = Array.isArray(event.declared_signals)
    ? event.declared_signals.map(value => requireText(value, "declared_signal"))
    : [];

  return Object.freeze({
    layer: "NEURONS_SENSORIMOTOR",
    neuron_id: "SENSOR:" + eventId,
    source_role: "USER",
    source_kind: "USER_DIRECT_MESSAGE",
    source_ref: sourceRef,
    observed_at: observedAt,
    raw_text: rawText,
    declared_signals: Object.freeze(declaredSignals),
    source_fact_state: STATE_CONTRACT.states.TRUE,
    impact_measurement_state: STATE_CONTRACT.states.OPEN,
    affect_semantics: "USER_DECLARED_SIGNAL; NOT_MODEL_QUALIA"
  });
}

function createItemNeuron(item, expectedType) {
  if (!item || item.item_type !== expectedType) {
    throw new TypeError("ITEM_TYPE_MISMATCH:" + expectedType);
  }
  const itemId = requireText(item.item_id, "item_id");
  const namespace = requireText(item.namespace, "namespace");
  const provenance = item.provenance;
  if (!provenance || typeof provenance !== "object") {
    throw new TypeError("PROVENANCE_REQUIRED:" + itemId);
  }
  const sourceRef = requireText(provenance.source_ref, "provenance.source_ref");
  const observedAt = requireText(provenance.observed_at, "provenance.observed_at");
  const lifecycle = item.lifecycle;
  if (!lifecycle || typeof lifecycle !== "object") {
    throw new TypeError("LIFECYCLE_REQUIRED:" + itemId);
  }
  const version = requireText(lifecycle.version, "lifecycle.version");
  const history = Array.isArray(lifecycle.history) ? [...lifecycle.history] : [];
  const links = Array.isArray(item.links) ? [...item.links] : [];
  const dependencies = Array.isArray(item.dependencies) ? [...item.dependencies] : [];
  const rawState = item.gate_state ?? "OPEN(0)";
  const resolvedState = resolveTriState({
    verdict: rawState === "TRUE" ? "TRUE" : rawState === "FALSE" ? "FALSE" : "OPEN",
    evidence_ref: item.state_evidence_ref,
    executed: item.executed === true,
    target_match: item.target_match === true,
    receipt_verified: item.receipt_verified === true,
    readback_verified: item.readback_verified === true,
    state_consistent: item.state_consistent === true
  });

  return Object.freeze({
    neuron_id: itemId,
    neuron_type: expectedType,
    identity: Object.freeze({ item_id: itemId, namespace }),
    provenance: Object.freeze({
      source_ref: sourceRef,
      observed_at: observedAt,
      actor: item.actor ?? null,
      source_hash: item.source_hash ?? null
    }),
    relations: Object.freeze({ links, dependencies }),
    lifecycle: Object.freeze({ version, history }),
    system_services: Object.freeze(Array.isArray(item.services) ? [...item.services] : []),
    integration_runtime: Object.freeze({
      mcp: item.runtime?.mcp ?? false,
      plugins: item.runtime?.plugins ?? false,
      api: item.runtime?.api ?? false,
      cli: item.runtime?.cli ?? false,
      agents: item.runtime?.agents ?? false
    }),
    infrastructure: Object.freeze({
      carrier: item.infrastructure?.carrier ?? null,
      database: item.infrastructure?.database ?? null,
      object_storage: item.infrastructure?.object_storage ?? null,
      provider: item.infrastructure?.provider ?? null
    }),
    gate_state: Object.freeze({
      value: resolvedState.value,
      label: resolvedState.value === 1 ? "TRUE" : resolvedState.value === -1 ? "FALSE" : "OPEN(0)",
      gate: resolvedState.gate
    })
  });
}

export function rebuildNeuromorphicGraph({ files = [], tools = [] } = {}) {
  const neurons = [
    ...files.map(item => createItemNeuron(item, "FILE")),
    ...tools.map(item => createItemNeuron(item, "TOOL"))
  ];
  const ids = new Set(neurons.map(item => item.neuron_id));
  if (ids.size !== neurons.length) throw new TypeError("DUPLICATE_NEURON_ID");

  const relations = [];
  for (const neuron of neurons) {
    for (const target of neuron.relations.links) {
      relations.push({
        from: neuron.neuron_id,
        to: requireText(target, "link_target"),
        kind: "LINK",
        resolved: ids.has(target)
      });
    }
    for (const target of neuron.relations.dependencies) {
      relations.push({
        from: neuron.neuron_id,
        to: requireText(target, "dependency_target"),
        kind: "DEPENDENCY",
        resolved: ids.has(target)
      });
    }
  }

  return Object.freeze({
    schema: "SOL_NEUROMORPHIC_ITEM_GRAPH/1.0",
    layers: NEURAL_LAYERS,
    counts: Object.freeze({
      files: files.length,
      tools: tools.length,
      neurons: neurons.length,
      relations: relations.length
    }),
    neurons: Object.freeze(neurons),
    relations: Object.freeze(relations)
  });
}

export function gateStopDecision(tasks = []) {
  const normalized = tasks.map(task => ({
    task_id: requireText(task.task_id, "task_id"),
    state_value: stateValue(task.state)
  }));
  const unfinished = normalized.filter(task => task.state_value !== 1);
  if (unfinished.length === 0) {
    return Object.freeze({
      allow_stop: true,
      gate_state: STATE_CONTRACT.states.TRUE,
      next_action: "OBJECTIVE_READBACK_COMPLETE",
      unfinished_task_ids: []
    });
  }

  const rejected = unfinished.some(task => task.state_value === -1);
  return Object.freeze({
    allow_stop: false,
    gate_state: STATE_CONTRACT.states.OPEN,
    next_action: rejected ? "ROLLBACK_AND_REPAIR_REJECTED_EDGE" : "EXECUTE_NEXT_CALLABLE_EDGE",
    unfinished_task_ids: unfinished.map(task => task.task_id)
  });
}
