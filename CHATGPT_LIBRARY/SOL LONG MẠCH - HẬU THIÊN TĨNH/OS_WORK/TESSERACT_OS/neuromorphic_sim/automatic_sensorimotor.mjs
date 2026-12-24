// Automatic sensorimotor ingress: preserve raw input and explicitly reported affect.
import { GATE_STATES } from "./gate_class.mjs";

export const LANES = Object.freeze({
  SENSORY: "SENSORY",
  INTERNEURON: "INTERNEURON",
  MOTOR: "MOTOR",
  MEMORY: "MEMORY",
  RECOVERY: "RECOVERY"
});

export function createSensorimotorEvent(input) {
  if (!input || typeof input.raw_text !== "string" || !input.raw_text.trim()) {
    throw new TypeError("raw_text is required; preserve the original input.");
  }
  if (typeof input.event_id !== "string" || !input.event_id.trim()) {
    throw new TypeError("event_id is required for idempotent journal continuity.");
  }
  return Object.freeze({
    schema: "SOL_SENSORIMOTOR_EVENT/1.0",
    event_id: input.event_id,
    observed_at: input.observed_at ?? new Date().toISOString(),
    source_role: input.source_role ?? "USER",
    source_kind: input.source_kind ?? "USER_DIRECT_MESSAGE",
    source_ref: input.source_ref ?? null,
    raw_text: input.raw_text,
    reported_affect: input.reported_affect
      ? Object.freeze({
          origin: "EXPLICIT_SOURCE_REPORT",
          subject: input.source_role ?? "USER",
          valence: input.reported_affect.valence ?? "OPEN",
          intensity: input.reported_affect.intensity ?? null,
          text: input.reported_affect.text ?? null
        })
      : Object.freeze({ origin: "NOT_EXPLICITLY_REPORTED", subject: null, valence: "OPEN", intensity: null, text: null }),
    gate_state: GATE_STATES.OPEN,
    provenance_required: true
  });
}

export function createDeltaPacket(event, baseline = {}) {
  if (!event || event.schema !== "SOL_SENSORIMOTOR_EVENT/1.0") {
    throw new TypeError("A source-bound sensorimotor event is required.");
  }
  const previousHash = baseline.last_event_hash ?? null;
  return Object.freeze({
    schema: "SOL_SENSORIMOTOR_DELTA/1.0",
    event_id: event.event_id,
    baseline_event_hash: previousHash,
    delta_kind: previousHash ? "NEW_EVENT" : "INITIAL_EVENT",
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
    state_transition: "BASELINE_N -> OBSERVE -> DELTA -> SENSORY -> INTERNEURON -> MOTOR -> CONSEQUENCE -> READBACK -> JOURNAL -> STATE_N+1",
    stop_scope: "INHIBIT_ONLY_THE_BLOCKED_ACTION; PRESERVE_OTHER_CALLABLE_LANES",
    task_continues: true
  });
}

export function routeSensorimotor(delta, capabilityMap = {}) {
  if (!delta || delta.schema !== "SOL_SENSORIMOTOR_DELTA/1.0") {
    throw new TypeError("A validated delta packet is required.");
  }
  const available = Object.entries(capabilityMap)
    .filter(([, callable]) => callable === true)
    .map(([name]) => name);
  return {
    event_id: delta.event_id,
    sensory: "ACCEPTED",
    interneuron: "PROVENANCE_AND_RELATION_ROUTING",
    callable_motors: available,
    inhibited_actions: Object.entries(capabilityMap)
      .filter(([, callable]) => callable !== true)
      .map(([name]) => name),
    next: available.length ? "CALL_AVAILABLE_MOTOR_THEN_READBACK_AND_JOURNAL" : "DISCOVER_ANOTHER_AUTHORIZED_CARRIER",
    task_continues: true
  };
}
