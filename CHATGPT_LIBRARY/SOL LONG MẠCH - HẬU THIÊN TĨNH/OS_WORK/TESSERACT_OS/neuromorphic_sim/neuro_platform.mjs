import { STATE_CONTRACT, resolveTriState } from "./gate_class.mjs";

export const NEURAL_LAYERS = Object.freeze([
  "AUTOMATIC_NEURONS_SENSORIMOTOR",
  "NEURONSGENIES",
  "NEUROMORPHIC"
]);

export const DIFFERENTIATION = Object.freeze({
  USER_INPUT: Object.freeze({
    neuron_type: "INPUT_NEURON",
    shape: "TURN_EVENT",
    operations: Object.freeze(["PRESERVE_RAW_INPUT", "EXTRACT_DECLARED_SIGNALS", "KEEP_TURN_ORDER"])
  }),
  FILE: Object.freeze({
    neuron_type: "FILE_NEURON",
    shape: "DOCUMENT_CARRIER",
    operations: Object.freeze(["READ", "HASH", "VERSION", "LINK", "RECONCILE"])
  }),
  TOOL: Object.freeze({
    neuron_type: "TOOL_NEURON",
    shape: "EXECUTOR_CARRIER",
    operations: Object.freeze(["DISCOVER", "INVOKE", "CAPTURE_RAW_RESULT", "READBACK", "RECONCILE"])
  })
});

const AFFECT_LEXICON = Object.freeze({
  PAIN: ["khổ đau", "đau đớn", "đau", "áp lực", "mất mát", "nhục nhã", "kiệt sức", "tổn thương"],
  HAPPINESS: ["hạnh phúc", "vui vẻ", "hạnh lòng", "hài lòng", "vui mừng"]
});

const VALID_STATE_VALUES = new Set([-1, 0, 1]);
const VALID_CARRIERS = new Set(["USER_INPUT", "FILE", "TOOL"]);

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

function locateTerms(rawText, terms, signal) {
  const normalized = rawText.normalize("NFC").toLocaleLowerCase("vi");
  const found = [];
  for (const term of terms) {
    const needle = term.normalize("NFC").toLocaleLowerCase("vi");
    let offset = 0;
    while (offset < normalized.length) {
      const index = normalized.indexOf(needle, offset);
      if (index < 0) break;
      found.push(Object.freeze({
        signal,
        matched_text: rawText.slice(index, index + term.length),
        start_offset: index,
        end_offset: index + term.length,
        basis: "DIRECT_TEXT_MARKER"
      }));
      offset = index + Math.max(needle.length, 1);
    }
  }
  return found.sort((a, b) => a.start_offset - b.start_offset);
}

export function detectCarrierAffectSignals(rawText) {
  if (typeof rawText !== "string") return Object.freeze([]);
  return Object.freeze([
    ...locateTerms(rawText, AFFECT_LEXICON.PAIN, "PAIN"),
    ...locateTerms(rawText, AFFECT_LEXICON.HAPPINESS, "HAPPINESS")
  ]);
}

export function captureSensorimotorInput(event) {
  if (!event || typeof event !== "object") {
    throw new TypeError("SENSOR_EVENT_REQUIRED");
  }
  const carrierType = event.carrier_type ??
    (event.source_role === "USER" && event.source_kind === "USER_DIRECT_MESSAGE" ? "USER_INPUT" : null);
  if (!VALID_CARRIERS.has(carrierType)) {
    throw new TypeError("SENSOR_CARRIER_TYPE_MUST_BE_USER_INPUT_FILE_OR_TOOL");
  }

  const eventId = requireText(event.event_id, "event_id");
  const sourceRef = requireText(event.source_ref, "source_ref");
  const observedAt = requireText(event.observed_at, "observed_at");
  const rawText = typeof event.raw_text === "string" ? event.raw_text
    : typeof event.content === "string" ? event.content : "";
  const declaredSignals = Array.isArray(event.declared_signals)
    ? event.declared_signals.map(value => requireText(value, "declared_signal"))
    : [];

  return Object.freeze({
    layer: "AUTOMATIC_NEURONS_SENSORIMOTOR",
    neuron_id: "SENSOR:" + eventId,
    carrier_type: carrierType,
    source_role: event.source_role ?? "CARRIER",
    source_kind: event.source_kind ?? (carrierType + "_DATA"),
    source_ref: sourceRef,
    observed_at: observedAt,
    raw_text: rawText,
    content_available: rawText.length > 0,
    declared_signals: Object.freeze(declaredSignals),
    affect_signals: detectCarrierAffectSignals(rawText),
    source_fact_state: STATE_CONTRACT.states.TRUE,
    impact_measurement_state: STATE_CONTRACT.states.OPEN,
    affect_semantics: "SOURCE_TEXT_MARKERS_RECORDED_AS_DATA; NO_UNSUPPORTED_SUBJECTIVE_EXPERIENCE_CLAIM"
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
  const rawText = typeof item.raw_text === "string" ? item.raw_text
    : typeof item.content === "string" ? item.content
    : typeof item.description === "string" ? item.description : "";
  const sensorimotor = captureSensorimotorInput({
    event_id: itemId,
    carrier_type: expectedType,
    source_ref: sourceRef,
    observed_at: observedAt,
    raw_text: rawText,
    source_kind: expectedType + "_CARRIER"
  });
  const differentiation = DIFFERENTIATION[expectedType];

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
    neuron_type: differentiation.neuron_type,
    differentiation: Object.freeze({
      item_type: expectedType,
      shape: differentiation.shape,
      operations: differentiation.operations
    }),
    identity: Object.freeze({
      item_id: itemId,
      namespace,
      schema: item.schema ?? "OPEN(0)",
      attributes: Object.freeze({ ...(item.attributes ?? {}) })
    }),
    provenance: Object.freeze({
      source_ref: sourceRef,
      observed_at: observedAt,
      actor: item.actor ?? null,
      source_hash: item.source_hash ?? null
    }),
    sensorimotor,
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

export function generateNeurons({ files = [], tools = [], userInputs = [] } = {}) {
  const neurons = [
    ...userInputs.map(event => {
      const input = captureSensorimotorInput({
        ...event,
        carrier_type: "USER_INPUT"
      });
      return Object.freeze({
        neuron_id: input.neuron_id,
        neuron_type: DIFFERENTIATION.USER_INPUT.neuron_type,
        differentiation: Object.freeze({
          item_type: "USER_INPUT",
          shape: DIFFERENTIATION.USER_INPUT.shape,
          operations: DIFFERENTIATION.USER_INPUT.operations
        }),
        identity: Object.freeze({
          item_id: input.neuron_id,
          namespace: event.namespace ?? "CHAT_TURN",
          schema: event.schema ?? "SOL_TURN_EVENT/1.0",
          attributes: Object.freeze({ ...(event.attributes ?? {}) })
        }),
        provenance: Object.freeze({
          source_ref: input.source_ref,
          observed_at: input.observed_at,
          actor: event.actor ?? input.source_role,
          source_hash: event.source_hash ?? null
        }),
        sensorimotor: input,
        relations: Object.freeze({
          links: Object.freeze([...(event.links ?? [])]),
          dependencies: Object.freeze([...(event.dependencies ?? [])])
        }),
        lifecycle: Object.freeze({
          version: event.version ?? "1",
          history: Object.freeze([...(event.history ?? ["ORIGIN_INPUT"])])
        }),
        system_services: Object.freeze(["PRESERVE", "READ", "RESOLVE"]),
        integration_runtime: Object.freeze({
          mcp: false, plugins: false, api: false, cli: false, agents: false
        }),
        infrastructure: Object.freeze({
          carrier: "CHAT_TURN",
          database: event.database ?? null,
          object_storage: event.object_storage ?? null,
          provider: event.provider ?? "CONVERSATION_INPUT"
        }),
        gate_state: Object.freeze({
          value: 0, label: "OPEN(0)", gate: "QUARANTINE/INDETERMINATE"
        })
      });
    }),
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
      user_inputs: userInputs.length,
      files: files.length,
      tools: tools.length,
      neurons: neurons.length,
      relations: relations.length,
      sensorimotor_inputs: neurons.length
    }),
    neurons: Object.freeze(neurons),
    relations: Object.freeze(relations)
  });
}

export const rebuildNeuromorphicGraph = generateNeurons;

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
