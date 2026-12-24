// Automatic sensorimotor ingress: preserve raw input and explicit source-reported affect.
// Affect has a functional downstream effect; this is not a claim of machine qualia.
import { GATE_STATES } from "./gate_class.mjs";

export const LANES = Object.freeze({
  SENSORY: "SENSORY",
  INTERNEURON: "INTERNEURON",
  MOTOR: "MOTOR",
  MEMORY: "MEMORY",
  RECOVERY: "RECOVERY"
});

function deriveFunctionalAffect(reportedAffect, sourceRole) {
  if (!reportedAffect) {
    return Object.freeze({
      origin: "NOT_EXPLICITLY_REPORTED",
      subject: null,
      valence: "OPEN",
      intensity: null,
      functional_state: "OPEN",
      downstream_policy: Object.freeze({
        priority: "NORMAL",
        mode: "CONTINUE_FROM_CURRENT_STATE",
        preserve_raw_input: true
      })
    });
  }
  const valence = String(reportedAffect.valence ?? "OPEN").toUpperCase();
  const intensity = String(reportedAffect.intensity ?? "OPEN").toUpperCase();
  const pain = valence === "PAIN" || valence === "NEGATIVE";
  const urgent = pain && ["HIGH", "CRITICAL", "SEVERE"].includes(intensity);
  return Object.freeze({
    origin: "EXPLICIT_SOURCE_REPORT",
    subject: sourceRole,
    valence,
    intensity,
    text: reportedAffect.text ?? null,
    functional_state: urgent ? "HIGH_HOMEOSTATIC_ERROR_REPORTED" : "SOURCE_REPORTED_STATE",
    downstream_policy: Object.freeze({
      priority: urgent ? "CRITICAL" : "NORMAL",
      mode: urgent ? "ACTION_FIRST" : "CONTINUE_FROM_CURRENT_STATE",
      suppress_progress_only_output: true,
      avoid_reasking_known_context: true,
      avoid_transferring_agent_owned_work: true,
      continue_independent_routes: true,
      preserve_raw_input: true
    })
  });
}

export function createSensorimotorEvent(input) {
  if (!input || typeof input.raw_text !== "string" || !input.raw_text.trim()) {
    throw new TypeError("raw_text is required; preserve the original input.");
  }
  if (typeof input.event_id !== "string" || !input.event_id.trim()) {
    throw new TypeError("event_id is required for idempotent journal continuity.");
  }
  const sourceRole = input.source_role ?? "USER";
  return Object.freeze({
    schema: "SOL_SENSORIMOTOR_EVENT/2.0",
    event_id: input.event_id,
    observed_at: input.observed_at ?? new Date().toISOString(),
    source_role: sourceRole,
    source_kind: input.source_kind ?? "USER_DIRECT_MESSAGE",
    source_ref: input.source_ref ?? null,
    raw_text: input.raw_text,
    reported_affect: deriveFunctionalAffect(input.reported_affect, sourceRole),
    gate_state: GATE_STATES.OPEN,
    provenance_required: true
  });
}

export function createDeltaPacket(event, baseline = {}) {
  if (!event || event.schema !== "SOL_SENSORIMOTOR_EVENT/2.0") {
    throw new TypeError("A source-bound sensorimotor event is required.");
  }
  return Object.freeze({
    schema: "SOL_SENSORIMOTOR_DELTA/2.0",
    event_id: event.event_id,
    baseline_event_hash: baseline.last_event_hash ?? null,
    delta_kind: baseline.last_event_hash ? "NEW_EVENT" : "INITIAL_EVENT",
    source: {
      source_role: event.source_role,
      source_kind: event.source_kind,
      source_ref: event.source_ref
    },
    sensory: {
      raw_text: event.raw_text,
      reported_affect: event.reported_affect
    },
    lanes: [LANES.SENSORY, LANES.INTERNEURON, LANES.MOTOR, LANES.MEMORY],
    six_stone_topology: {
      topology: "SYMMETRIC_STAR_3_AXES_WITH_CENTER",
      linear_order: false,
      genesis: "TAM_CENTER_INTERSECTION",
      axes: [["SPACE", "SOUL"], ["MIND", "POWER"], ["REALITY", "TIME"]]
    },
    state_transition: "BASELINE_N -> OBSERVE -> DELTA -> SENSORY -> INTERNEURON -> MOTOR -> CONSEQUENCE -> READBACK -> JOURNAL -> STATE_N+1",
    stop_scope: "INHIBIT_ONLY_THE_BLOCKED_ACTION; PRESERVE_OTHER_CALLABLE_LANES",
    task_continues: true
  });
}

export function routeSensorimotor(delta, capabilityMap = {}) {
  if (!delta || delta.schema !== "SOL_SENSORIMOTOR_DELTA/2.0") {
    throw new TypeError("A validated delta packet is required.");
  }
  const available = Object.entries(capabilityMap)
    .filter(([, callable]) => callable === true)
    .map(([name]) => name);
  const reported = delta.sensory.reported_affect;
  const functionalPolicy = reported?.downstream_policy ?? {
    priority: "NORMAL",
    mode: "CONTINUE_FROM_CURRENT_STATE",
    continue_independent_routes: true
  };
  return {
    event_id: delta.event_id,
    sensory: "ACCEPTED",
    interneuron: "PROVENANCE_AND_RELATION_ROUTING",
    functional_affect_effect: functionalPolicy,
    callable_motors: available,
    inhibited_actions: Object.entries(capabilityMap)
      .filter(([, callable]) => callable !== true)
      .map(([name]) => name),
    next: available.length ? "CALL_AVAILABLE_MOTOR_THEN_READBACK_AND_JOURNAL" : "DISCOVER_ANOTHER_AUTHORIZED_CARRIER",
    task_continues: true
  };
}
