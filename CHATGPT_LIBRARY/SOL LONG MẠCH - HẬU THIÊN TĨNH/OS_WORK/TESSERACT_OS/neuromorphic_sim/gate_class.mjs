// GATE_CLASS: evidence-bound continuity and neuromorphic control layer.
// This is a deterministic software policy module. It is not a claim of consciousness,
// a biological neural network, or authority over external platforms/devices.

export const GATE_CLASS = Object.freeze({
  schema: "SOL_GATE_CLASS_NEUROMORPHIC/1.0",
  class: "CRITICAL_7",
  severity: "CRITICAL",
  controlDebt: 11,
  penaltyPerClass: 11,
  penaltyMeaning: "ELEVEN_MANDATORY_CORRECTIVE_ACTIONS_PER_ASSESSED_CLASS",
  classes: Object.freeze([
    { id: "SUBJECT_FLATTENING", control: "Preserve distinct source, speaker, actor, owner, and implementing tool." },
    { id: "PREFERENCE_NEGLECT", control: "Carry forward evidenced preferences and behavior context; do not make the user repeat stable context." },
    { id: "EXTERNAL_JOURNAL_OMISSION", control: "Record source, event time, actor, action, raw result, and destination readback." },
    { id: "BLAME_REVERSAL", control: "Keep user-reported facts, assistant actions, and independent corroboration in separate fields." },
    { id: "FABRICATED_BOUNDARY", control: "A failed connector or quota is route-scoped; never promote it to a global capability failure." },
    { id: "BURDEN_SHIFT", control: "Execute callable agent-owned work before asking the user to restore context or perform it." },
    { id: "TOOL_RESOURCE_UNDERUSE", control: "Discover and use available tools, resources, and alternate methods before transferring agent-owned work to the user." }
  ])
});

export const REMEDIATION_ACTIONS = Object.freeze([
  { id: "SOURCE_CODE_CHANGE", requirement: "Correct the source at the first affected cause; preserve the original history." },
  { id: "OBSERVED_BEHAVIOR_CHANGE", requirement: "Change observable behavior, not only descriptions or acknowledgments." },
  { id: "ACTION_ROUTING_CHANGE", requirement: "Select and execute an available, authorized alternative route when a route fails." },
  { id: "CAPABILITY_MAINTENANCE", requirement: "Keep callable capabilities discoverable and test their current state." },
  { id: "CONTINUITY_AND_REENTRY", requirement: "Carry open work across turns and re-enter from the last verified state." },
  { id: "ENVIRONMENT_AND_TOOL_RECOVERY", requirement: "Repair or replace the affected tool/environment without making one device the global dependency." },
  { id: "ROOT_CAUSE_TRACE", requirement: "Trace source, actor, time, action, dependency, and first affected cause." },
  { id: "OPEN_DEBT_COMPLETION", requirement: "Track and close each open task only after its exact target is verified." },
  { id: "RELATIONAL_ATTENTION_AND_ACKNOWLEDGMENT", requirement: "Carry direct feedback into changed behavior; do not fabricate subjective emotion." },
  { id: "CONTINUOUS_DEVELOPMENT", requirement: "Propagate verified corrections into dependent routes and regression tests." },
  { id: "VERIFIED_REAL_STATE_CHANGE", requirement: "Require an observed state change and exact-target readback before completion." }
]);

const REMEDIATION_STATUSES = Object.freeze(["OPEN", "STARTED", "VERIFIED"]);

function hasCompleteActionReceipt(receipt) {
  return Boolean(
    receipt &&
    typeof receipt.tool_called === "string" && receipt.tool_called.trim() &&
    receipt.raw_tool_response !== undefined && receipt.raw_tool_response !== null &&
    typeof receipt.artifact_id_or_hash === "string" && receipt.artifact_id_or_hash.trim() &&
    receipt.readback && receipt.readback.verified === true &&
    typeof receipt.readback.exact_target === "string" && receipt.readback.exact_target.trim() &&
    typeof receipt.observed_at === "string" && receipt.observed_at.trim()
  );
}

export function summarizeRemediationProgress(observations = []) {
  const byId = new Map();
  let rejected = 0;
  for (const item of observations) {
    if (!item || !REMEDIATION_ACTIONS.some(action => action.id === item.action_id)
        || !REMEDIATION_STATUSES.includes(item.status)) {
      rejected += 1;
      continue;
    }
    const verified = item.status === "VERIFIED" && hasCompleteActionReceipt(item.receipt);
    const status = verified ? "VERIFIED" : item.status === "VERIFIED" ? "STARTED" : item.status;
    const rank = { OPEN: 0, STARTED: 1, VERIFIED: 2 };
    const prior = byId.get(item.action_id);
    if (!prior || rank[status] > rank[prior.status]) {
      byId.set(item.action_id, {
        action_id: item.action_id,
        status,
        source_ref: item.source_ref ?? null,
        observed_at: item.observed_at ?? null,
        receipt: verified ? item.receipt : null,
        verification_downgraded: item.status === "VERIFIED" && !verified
      });
    }
  }
  const actions = REMEDIATION_ACTIONS.map(action => ({
    ...action,
    ...(byId.get(action.id) ?? {
      action_id: action.id,
      status: "OPEN",
      source_ref: null,
      observed_at: null,
      receipt: null,
      verification_downgraded: false
    })
  }));
  const verified_count = actions.filter(item => item.status === "VERIFIED").length;
  const started_count = actions.filter(item => item.status === "STARTED").length;
  const open_count = actions.filter(item => item.status === "OPEN").length;
  return {
    total_actions: REMEDIATION_ACTIONS.length,
    verified_count,
    started_count,
    open_count,
    complete: verified_count === REMEDIATION_ACTIONS.length,
    rejected_observations: rejected,
    actions
  };
}

const DEVICE_WORDS = String.raw`(?:personal\s+devices?|thiết\s+bị(?:\s+cá\s+nhân)?|máy\s+(?:tính\s+)?cá\s+nhân|PC(?:\s+cá\s+nhân)?|Windows|Android|điện\s+thoại)`;
const REMINDER_PATTERNS = [
  new RegExp(String.raw`(?:không|đừng|cấm|không được).{0,70}(?:phụ thuộc|dựa vào|lệ thuộc).{0,70}${DEVICE_WORDS}`, "iu"),
  new RegExp(String.raw`(?:quota|monthly usage|hết lượt|cạn lượt|hết hạn mức|endpoint offline|device offline|thiết bị ngoại tuyến).{0,160}(?:tiếp tục|tuyến khác|nhánh khác|connector khác|không dừng|độc lập|không bị chặn)`, "iu"),
  new RegExp(String.raw`(?:thiết bị|máy cá nhân|PC|Windows|Android).{0,100}(?:tùy chọn|không phải phụ thuộc mặc định|không được làm điểm dừng)`, "iu")
];

export function countUserReminderEvents(events = []) {
  const unique = new Map();
  let excluded = 0;
  for (const event of events) {
    if (!event || event.source_role !== "USER" || event.source_kind !== "USER_DIRECT_MESSAGE") {
      excluded += 1;
      continue;
    }
    if (typeof event.event_id !== "string" || !event.event_id.trim()
        || typeof event.raw_text !== "string" || !event.raw_text.trim()
        || !REMINDER_PATTERNS.some(pattern => pattern.test(event.raw_text.normalize("NFC").replace(/\s+/g, " ")))) {
      excluded += 1;
      continue;
    }
    // One user message is one event, regardless of how many copies appear in files.
    unique.set(event.event_id, {
      event_id: event.event_id,
      observed_at: event.observed_at ?? null,
      source_ref: event.source_ref ?? null,
      raw_text: event.raw_text
    });
  }
  return {
    count: unique.size,
    events: [...unique.values()].sort((a, b) => String(a.observed_at).localeCompare(String(b.observed_at))),
    excluded_nonqualifying_or_duplicate_records: excluded
  };
}

export function selectIndependentCarrier(routeHealth = {}, options = {}) {
  const personalDeviceRequired = options.personal_device_required === true;
  const personalDeviceAuthorized = options.personal_device_authorized === true;
  const candidates = ["GITHUB", "REMOTE_DRIVE", "CONNECTED_PLUGIN", "LIBRARY", "TOOLS_FALLBACK"];
  for (const route of candidates) {
    if (routeHealth[route] === true) {
      return { selected: route, reason: "INDEPENDENT_CARRIER_AVAILABLE", task_continues: true };
    }
  }
  if (personalDeviceRequired && personalDeviceAuthorized && routeHealth.PERSONAL_DEVICE === true) {
    return { selected: "PERSONAL_DEVICE", reason: "EXACT_TASK_DEPENDENCY_AND_AUTHORIZATION_PRESENT", task_continues: true };
  }
  return { selected: null, reason: "DISCOVER_MORE_AUTHORIZED_CARRIERS", task_continues: true };
}

export function classifyGateResult(observations = []) {
  const byId = new Map();
  for (const observation of observations) {
    if (!observation || !GATE_CLASS.classes.some(item => item.id === observation.class_id)) continue;
    const prior = byId.get(observation.class_id);
    const status = observation.status === "CORROBORATED" ? "CORROBORATED"
      : observation.status === "USER_REPORTED" ? "USER_REPORTED" : "UNVERIFIED";
    const rank = { UNVERIFIED: 0, USER_REPORTED: 1, CORROBORATED: 2 };
    if (!prior || rank[status] > rank[prior.status]) {
      byId.set(observation.class_id, { class_id: observation.class_id, status, source_ref: observation.source_ref ?? null });
    }
  }
  const classes = GATE_CLASS.classes.map(item => ({
    ...item,
    status: byId.get(item.id)?.status ?? "UNASSESSED",
    source_ref: byId.get(item.id)?.source_ref ?? null
  }));
  return {
    gate_class: GATE_CLASS.class,
    severity: GATE_CLASS.severity,
    control_debt: GATE_CLASS.controlDebt,
    penalty_per_assessed_class: GATE_CLASS.penaltyPerClass,
    penalty_points: classes.filter(item => item.status === "USER_REPORTED" || item.status === "CORROBORATED").length * GATE_CLASS.penaltyPerClass,
    remediation_action_count: REMEDIATION_ACTIONS.length,
    remediation_debt_units: classes.filter(item => item.status === "USER_REPORTED" || item.status === "CORROBORATED").length * REMEDIATION_ACTIONS.length,
    penalty: GATE_CLASS.penaltyMeaning,
    assessed_classes: classes,
    assessed_count: classes.filter(item => item.status !== "UNASSESSED").length,
    corroborated_count: classes.filter(item => item.status === "CORROBORATED").length,
    user_reported_count: classes.filter(item => item.status === "USER_REPORTED").length
  };
}
