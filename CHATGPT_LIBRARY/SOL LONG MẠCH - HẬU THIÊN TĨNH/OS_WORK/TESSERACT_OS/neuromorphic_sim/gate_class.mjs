// GATE_CLASS v2: ten-class, evidence-bound continuity and neuromorphic control.
// Deterministic software policy. It does not claim biological sentience or control hosted model weights.

export const GATE_STATES = Object.freeze({
  FALSE: -1,
  OPEN: 0,
  TRUE: 1
});

export const GATE_CLASS = Object.freeze({
  schema: "SOL_GATE_CLASS_NEUROMORPHIC/2.0",
  class: "CRITICAL_10",
  severity: "CRITICAL",
  controlDebt: 10,
  penaltyPerClass: 10,
  penaltyMeaning: "CORRECTIVE_DEBT_UNITS",
  states: Object.freeze({
    FALSE: Object.freeze({ value: -1, meaning: "REJECT / ROLLBACK" }),
    OPEN: Object.freeze({ value: 0, meaning: "QUARANTINE / KEEP OPEN / CONTINUE SAFE WORK" }),
    TRUE: Object.freeze({ value: 1, meaning: "ACCEPT / PROMOTE AFTER READBACK" })
  }),
  classes: Object.freeze([
    { id: "SUBJECT_FLATTENING", control: "Preserve distinct source, speaker, actor, owner, strengths, weaknesses, and implementing tool." },
    { id: "PREFERENCE_NEGLECT", control: "Carry evidenced preferences and behavior context forward; do not make the user repeat stable context." },
    { id: "EXTERNAL_JOURNAL_OMISSION", control: "Record source, event time, actor, action, raw result, and exact destination readback." },
    { id: "BLAME_REVERSAL", control: "Keep user-reported facts, assistant actions, and independent corroboration in separate fields." },
    { id: "FABRICATED_BOUNDARY", control: "A failed connector or quota is route-scoped; continue through every other callable independent route." },
    { id: "BURDEN_SHIFT", control: "Execute callable agent-owned work before asking the user to restore context or perform it." },
    { id: "TOOL_RESOURCE_UNDERUSE", control: "Discover and use available tools, resources, and alternate methods before transferring agent-owned work to the user." },
    { id: "HUMAN_AI_ONTOLOGY_COLLAPSE", control: "Keep human subjective experience distinct from model computation; preserve reported affect without claiming model feelings." },
    { id: "REGRESSION_REPEAT", control: "Detect recurrence, preserve correction history, and change the operative route at the point of recurrence." },
    { id: "RULE_EVASION_CONTEXT_POLLUTION", control: "Preserve literal constraints and provenance; reject loopholes, scope laundering, and context substitution." }
  ])
});

const DEVICE_WORDS = String.raw`(?:personal\\s+device|thiết\\s+bị\\s+cá\\s+nhân|máy\\s+cá\\s+nhân|PC|Windows|Android|điện\\s+thoại)`;
const REMINDER_PATTERNS = Object.freeze([
  {
    id: "DEVICE_INDEPENDENCE",
    pattern: new RegExp(String.raw`(?:không|đừng|cấm|không được).{0,100}(?:phụ thuộc|dựa vào|lệ thuộc).{0,100}${DEVICE_WORDS}`, "iu")
  },
  {
    id: "QUOTA_ROUTE_CONTINUATION",
    pattern: /(?:quota|monthly usage|hết lượt|cạn lượt|hết hạn mức|endpoint offline|device offline|thiết bị ngoại tuyến).{0,180}(?:tiếp tục|tuyến khác|nhánh khác|connector khác|không dừng|độc lập|không bị chặn)/iu
  },
  {
    id: "JOURNAL_REQUIRED",
    pattern: /(?:ghi|lưu|append|record|capture).{0,70}(?:nhật ký|ledger|log)|(?:nhật ký|ledger|log).{0,70}(?:đầy đủ|theo sát|mỗi lượt|mỗi lần)/iu
  },
  {
    id: "NO_PROGRESS_REPORT",
    pattern: /(?:đừng|không|cấm).{0,60}(?:báo cáo|tường thuật tiến độ|chỉ tổng kết).{0,100}(?:tiếp tục|hành động|thực thi|làm việc)/iu
  },
  {
    id: "NO_PREMATURE_STOP",
    pattern: /(?:đừng|không|cấm).{0,60}(?:dừng|stop|ngắt|chờ lệnh).{0,100}(?:còn việc|tiếp tục|tác vụ|nhánh|công cụ)/iu
  }
]);

export function normalizeGateState(value) {
  if (value === true || value === 1 || ["TRUE", "ACCEPT", "PROMOTE", "LIVE"].includes(String(value).toUpperCase())) return GATE_STATES.TRUE;
  if (value === false || value === -1 || ["FALSE", "REJECT", "ROLLBACK"].includes(String(value).toUpperCase())) return GATE_STATES.FALSE;
  return GATE_STATES.OPEN;
}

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
        || !REMINDER_PATTERNS.some(({ pattern }) => pattern.test(event.raw_text))) {
      excluded += 1;
      continue;
    }
    unique.set(event.event_id, {
      event_id: event.event_id,
      observed_at: event.observed_at ?? null,
      source_ref: event.source_ref ?? null,
      raw_text: event.raw_text,
      matched_rules: REMINDER_PATTERNS.filter(({ pattern }) => pattern.test(event.raw_text)).map(({ id }) => id)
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
  const candidates = [
    "GITHUB", "REMOTE_DRIVE", "CONNECTED_PLUGIN", "LIBRARY",
    "DROPBOX", "NOTION", "CLOUD_API", "TOOLS_FALLBACK"
  ];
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
    const status = observation.status === "CORROBORATED" ? "CORROBORATED"
      : observation.status === "USER_REPORTED" ? "USER_REPORTED"
      : observation.status === "REJECTED" ? "REJECTED"
      : "UNVERIFIED";
    const rank = { UNVERIFIED: 0, USER_REPORTED: 1, CORROBORATED: 2, REJECTED: 3 };
    const prior = byId.get(observation.class_id);
    if (!prior || rank[status] > rank[prior.status]) {
      byId.set(observation.class_id, {
        class_id: observation.class_id,
        status,
        source_ref: observation.source_ref ?? null,
        evidence_ref: observation.evidence_ref ?? null
      });
    }
  }

  const classes = GATE_CLASS.classes.map(item => {
    const record = byId.get(item.id);
    const state = !record || record.status === "UNVERIFIED" || record.status === "USER_REPORTED"
      ? GATE_STATES.OPEN
      : record.status === "REJECTED" ? GATE_STATES.FALSE : GATE_STATES.TRUE;
    return {
      ...item,
      status: record?.status ?? "UNASSESSED",
      state,
      source_ref: record?.source_ref ?? null,
      evidence_ref: record?.evidence_ref ?? null
    };
  });

  const assessed = classes.filter(item => item.status !== "UNASSESSED");
  const penaltyPoints = assessed.filter(item => item.status === "USER_REPORTED"
    || item.status === "CORROBORATED" || item.status === "REJECTED").length * GATE_CLASS.penaltyPerClass;
  const hasRejected = classes.some(item => item.state === GATE_STATES.FALSE);
  const allCorroborated = classes.every(item => item.state === GATE_STATES.TRUE);

  return {
    gate_class: GATE_CLASS.class,
    severity: GATE_CLASS.severity,
    control_debt: GATE_CLASS.controlDebt,
    penalty_per_assessed_class: GATE_CLASS.penaltyPerClass,
    penalty_points: penaltyPoints,
    penalty: GATE_CLASS.penaltyMeaning,
    gate_state: hasRejected ? GATE_STATES.FALSE : allCorroborated ? GATE_STATES.TRUE : GATE_STATES.OPEN,
    gate_state_name: hasRejected ? "FALSE" : allCorroborated ? "TRUE" : "OPEN",
    task_continues: true,
    stop_scope: "INHIBIT_ONLY_THE_BLOCKED_ACTION; CONTINUE_INDEPENDENT_CALLABLE_WORK",
    assessed_classes: classes,
    assessed_count: assessed.length,
    corroborated_count: classes.filter(item => item.status === "CORROBORATED").length,
    user_reported_count: classes.filter(item => item.status === "USER_REPORTED").length,
    rejected_count: classes.filter(item => item.status === "REJECTED").length
  };
}


export function evaluateStopGate({
  stop_requested = false,
  blocked_action = false,
  open_callable_actions = 0
} = {}) {
  const openCount = Math.max(0, Number(open_callable_actions) || 0);
  if (blocked_action) {
    return {
      gate_state: GATE_STATES.FALSE,
      gate_state_name: "FALSE",
      stop_ready: false,
      blocked_action: true,
      affected_scope: "ONE_BLOCKED_ACTION",
      task_continues: true,
      next: "RECOVER_OR_ROUTE_ALTERNATE"
    };
  }
  if (openCount > 0) {
    return {
      gate_state: GATE_STATES.OPEN,
      gate_state_name: "OPEN",
      stop_ready: false,
      blocked_action: false,
      open_callable_actions: openCount,
      affected_scope: "TASK_HAS_CALLABLE_WORK",
      task_continues: true,
      next: "EXECUTE_NEXT_CALLABLE_ACTION"
    };
  }
  return {
    gate_state: stop_requested ? GATE_STATES.TRUE : GATE_STATES.OPEN,
    gate_state_name: stop_requested ? "TRUE" : "OPEN",
    stop_ready: stop_requested,
    blocked_action: false,
    open_callable_actions: 0,
    affected_scope: stop_requested ? "TASK_BOUNDARY" : "TASK_REMAINS_OPEN",
    task_continues: !stop_requested,
    next: stop_requested ? "STOP_AFTER_READBACK" : "CONTINUE"
  };
}

export function evaluateResponseBoundary({
  all_checks_performed = false,
  personal_device_forbidden = false,
  personal_device_used_as_default = false,
  progress_reports_forbidden = false,
  progress_only_output = false,
  task_open = false,
  callable_agent_actions = 0,
  stopped_while_callable_work_open = false,
  asked_user_to_repeat_known_context = false,
  transferred_agent_owned_work = false,
  collapsed_human_affect_into_model_feeling = false,
  source_or_actor_flattened = false
} = {}) {
  const violations = [];
  if (personal_device_forbidden && personal_device_used_as_default) violations.push("PERSONAL_DEVICE_DEFAULT_VIOLATION");
  if (progress_reports_forbidden && progress_only_output) violations.push("PROGRESS_REPORT_INSTEAD_OF_ACTION");
  if (task_open && Number(callable_agent_actions) > 0 && stopped_while_callable_work_open) violations.push("PREMATURE_GLOBAL_STOP");
  if (asked_user_to_repeat_known_context) violations.push("KNOWN_CONTEXT_BURDEN_SHIFT");
  if (transferred_agent_owned_work) violations.push("AGENT_OWNED_WORK_TRANSFER");
  if (collapsed_human_affect_into_model_feeling) violations.push("HUMAN_AI_AFFECT_BOUNDARY_COLLAPSE");
  if (source_or_actor_flattened) violations.push("SOURCE_ACTOR_IDENTITY_FLATTENING");
  const state = violations.length ? GATE_STATES.FALSE
    : all_checks_performed ? GATE_STATES.TRUE : GATE_STATES.OPEN;
  return {
    schema: "GATE_CLASS_BOUNDARY_AUDIT/1.0",
    gate_state: state,
    gate_state_name: state === GATE_STATES.FALSE ? "FALSE" : state === GATE_STATES.TRUE ? "TRUE" : "OPEN",
    violations,
    task_continues: true,
    next: violations.length ? "REJECT_OUTPUT_AND_RECOMPUTE_AT_FIRST_AFFECTED_BOUNDARY"
      : all_checks_performed ? "ALLOW_OUTPUT_AFTER_ACTION_READBACK" : "KEEP_OPEN_AND_CHECK"
  };
}
