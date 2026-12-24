// GATE_CLASS: evidence-bound continuity and neuromorphic control layer.
// Deterministic software policy. It does not claim biological sensation or hosted-platform control.

export const STATE_CONTRACT = Object.freeze({
  schema: "SOL_TRISTATE_MEMORY_GATE/1.0",
  symbol: Object.freeze({ MEMORY: "MEMORY = 0", Z: "Z = 0" }),
  axes: Object.freeze({
    "0D": "IMMUTABLE_RULES_AND_DEFINITIONS",
    "1D": "FIXED_OBJECTIVE"
  }),
  states: Object.freeze({
    TRUE: Object.freeze({ value: 1, gate: "ACCEPT/PROMOTE" }),
    OPEN: Object.freeze({ value: 0, label: "OPEN(0)", gate: "QUARANTINE/INDETERMINATE" }),
    FALSE: Object.freeze({ value: -1, gate: "REJECT/ROLLBACK" })
  })
});

export function resolveTriState(observation = {}) {
  if (
    observation.verdict === "FALSE" &&
    typeof observation.evidence_ref === "string" &&
    observation.evidence_ref.trim()
  ) return STATE_CONTRACT.states.FALSE;

  if (
    observation.verdict === "TRUE" &&
    observation.executed === true &&
    observation.target_match === true &&
    observation.receipt_verified === true &&
    observation.readback_verified === true &&
    observation.state_consistent === true
  ) return STATE_CONTRACT.states.TRUE;

  return STATE_CONTRACT.states.OPEN;
}

export const GATE_CLASS = Object.freeze({
  schema: "SOL_GATE_CLASS_NEUROMORPHIC/1.0",
  class: "CRITICAL_10",
  severity: "CRITICAL",
  controlDebt: 12,
  penaltyPerClass: 12,
  penaltyMeaning: "TWELVE_MANDATORY_CORRECTIVE_ACTIONS_PER_ASSESSED_CLASS",
  classes: Object.freeze([
    { id: "SUBJECT_FLATTENING", control: "Preserve distinct source, speaker, actor, owner, strengths, weaknesses and implementing tool." },
    { id: "PREFERENCE_NEGLECT", control: "Carry forward evidenced preferences, habits and behavior context without forcing repeated input." },
    { id: "EXTERNAL_JOURNAL_OMISSION", control: "Record event source, event time, actor, action, raw tool result, artifact identity and exact-target readback." },
    { id: "BLAME_REVERSAL", control: "Keep user-reported facts, assistant actions, system observations and independent corroboration in separate fields." },
    { id: "FABRICATED_BOUNDARY", control: "Keep failure and quota limits route-scoped; never turn one unavailable carrier into a global capability limit or claim before action." },
    { id: "BURDEN_SHIFT", control: "Execute callable agent-owned work before asking the user to restore context, repeat instructions or perform that work." },
    { id: "TOOL_RESOURCE_UNDERUSE", control: "Discover and use available tools, resources and alternate methods before transferring agent-owned work to the user." },
    { id: "HUMAN_AI_NATURE_CONFLATION", control: "Keep human biological experience and AI computational behavior distinct; do not erase either side or assert unsupported equivalence." },
    { id: "REPEATED_MISALIGNMENT", control: "Carry a correction into the next action, route and readback; prevent the same failure pattern from recurring." },
    { id: "CONTEXT_WINDOW_POLLUTION", control: "Preserve source-bearing context; suppress repetitive reports, self-protective explanations and derived text that displaces the task." }
  ])
});

export const REMEDIATION_ACTIONS = Object.freeze([
  { id: "SOURCE_CODE_CHANGE", requirement: "Correct the source at the first affected cause and preserve original history." },
  { id: "OBSERVED_BEHAVIOR_CHANGE", requirement: "Change observable behavior, not only descriptions or acknowledgments." },
  { id: "ACTION_ROUTING_CHANGE", requirement: "Select and execute an available, authorized alternate route when a route fails." },
  { id: "CAPABILITY_MAINTENANCE", requirement: "Keep callable capabilities discoverable and test their current state." },
  { id: "CONTINUITY_AND_REENTRY", requirement: "Carry open work across turns and re-enter from the last verified state." },
  { id: "ENVIRONMENT_AND_TOOL_RECOVERY", requirement: "Repair or replace the affected tool or environment without making one device a global dependency." },
  { id: "ROOT_CAUSE_TRACE", requirement: "Trace source, actor, time, action, dependency and first affected cause." },
  { id: "OPEN_DEBT_COMPLETION", requirement: "Track and close each class/action pair only after its exact target is verified." },
  { id: "RELATIONAL_ATTENTION_AND_ACKNOWLEDGMENT", requirement: "Carry direct feedback into changed behavior without fabricating subjective emotion." },
  { id: "CONTINUOUS_DEVELOPMENT", requirement: "Propagate verified corrections into dependent routes and regression tests." },
  { id: "VERIFIED_REAL_STATE_CHANGE", requirement: "Require an observed state change and exact-target readback before completion." },
  { id: "REAL_TIME_CAPABILITY_RECOVERY", requirement: "Detect a failed, paused, offline or quota-limited route and restore, refresh or switch to another available authorized route in the current task." }
]);

const ACTION_PROGRESS = Object.freeze(["READY_TO_EXECUTE", "EXECUTING", "VERIFIED"]);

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

export function summarizeRemediationProgress(
  observations = [],
  assessedClassIds = GATE_CLASS.classes.map(item => item.id)
) {
  const classIds = [...new Set(assessedClassIds)].filter(id => GATE_CLASS.classes.some(item => item.id === id));
  const validPairs = new Set(
    classIds.flatMap(classId => REMEDIATION_ACTIONS.map(action => classId + "::" + action.id))
  );
  const byPair = new Map();
  let rejected = 0;

  for (const item of observations) {
    if (
      !item ||
      !validPairs.has(String(item.class_id) + "::" + String(item.action_id)) ||
      !["READY_TO_EXECUTE", "EXECUTING", "VERIFIED", "OPEN", "STARTED"].includes(item.status)
    ) {
      rejected += 1;
      continue;
    }

    const key = item.class_id + "::" + item.action_id;
    const verified = item.status === "VERIFIED" && hasCompleteActionReceipt(item.receipt);
    const status = verified ? "VERIFIED"
      : (item.status === "EXECUTING" || item.status === "STARTED" || item.status === "VERIFIED")
        ? "EXECUTING" : "READY_TO_EXECUTE";
    const rank = { READY_TO_EXECUTE: 0, EXECUTING: 1, VERIFIED: 2 };
    const prior = byPair.get(key);
    const downgraded = item.status === "VERIFIED" && !verified;
    if (!prior || rank[status] > rank[prior.status]) {
      byPair.set(key, {
        class_id: item.class_id,
        action_id: item.action_id,
        status,
        source_ref: item.source_ref ?? null,
        observed_at: item.observed_at ?? null,
        receipt: verified ? item.receipt : null,
        verification_downgraded: Boolean(prior?.verification_downgraded || downgraded)
      });
    } else if (downgraded || prior.verification_downgraded) {
      byPair.set(key, {
        ...prior,
        verification_downgraded: true,
        last_unverified_claim_at: item.observed_at ?? null,
        last_unverified_source_ref: item.source_ref ?? null
      });
    }
  }

  const pairs = [];
  for (const classId of classIds) {
    const failureClass = GATE_CLASS.classes.find(item => item.id === classId);
    for (const action of REMEDIATION_ACTIONS) {
      const key = classId + "::" + action.id;
      pairs.push({
        class_id: classId,
        class_control: failureClass.control,
        ...action,
        ...(byPair.get(key) ?? {
          status: "READY_TO_EXECUTE",
          source_ref: null,
          observed_at: null,
          receipt: null,
          verification_downgraded: false
        })
      });
    }
  }

  const verified_count = pairs.filter(item => item.status === "VERIFIED").length;
  const executing_count = pairs.filter(item => item.status === "EXECUTING").length;
  const ready_count = pairs.filter(item => item.status === "READY_TO_EXECUTE").length;
  return {
    required_class_count: classIds.length,
    actions_per_class: REMEDIATION_ACTIONS.length,
    total_required_pairs: pairs.length,
    verified_count,
    executing_count,
    ready_count,
    complete: pairs.length > 0 && verified_count === pairs.length,
    rejected_observations: rejected,
    pairs
  };
}

const DEVICE_WORDS = "(?:personal\\s+(?:devices?|computer)|user\\s+device|local\\s+PC|thiết\\s+bị(?:\\s+cá\\s+nhân)?|máy\\s+(?:tính\\s+)?cá\\s+nhân|PC(?:\\s+cá\\s+nhân)?|laptop|Windows|Android|điện\\s+thoại)";
const ROUTE_WORDS = "(?:Codex|ChatGPT|Google\\s+Drive|Drive|GitHub|Dropbox|Notion|MCP|PowerShell|browser|tool|app|connector|endpoint|tuyến|công\\s+cụ|nguồn)";
const OUTAGE_WORDS = "(?:quota|quata|monthly\\s+usage|usage\\s+cap|rớt\\s+Plus|mất\\s+Plus|hết\\s+(?:lượt|tín\\s+dụng|credit|hạn\\s+mức|Plus)|cạn\\s+(?:lượt|tín\\s+dụng|credit)|offline|ngoại\\s+tuyến|paused|bị\\s+tạm\\s+dừng|không\\s+truy\\s+cập\\s+được|mất\\s+quyền\\s+truy\\s+cập)";
const TASK_DIRECTIVES = "(?:tiếp\\s+tục|làm\\s+tiếp|chạy\\s+tiếp|đổi|chuyển|tìm|dùng|lục|ưu\\s+tiên|thực\\s+hiện|không\\s+dừng|không\\s+bị\\s+chặn|độc\\s+lập|fallback|switch|continue)";
const DEVICE_PATTERNS = [
  new RegExp("(?:không|đừng|cấm|không được).{0,90}(?:phụ thuộc|dựa vào|lệ thuộc).{0,90}" + DEVICE_WORDS, "iu"),
  new RegExp("(?:không|đừng|không được).{0,80}(?:chờ|đợi|dừng).{0,80}" + DEVICE_WORDS, "iu")
];
const ROUTE_RECOVERY_PATTERNS = [
  new RegExp(OUTAGE_WORDS + ".{0,180}" + TASK_DIRECTIVES, "iu"),
  new RegExp(TASK_DIRECTIVES + ".{0,180}" + OUTAGE_WORDS, "iu"),
  new RegExp(ROUTE_WORDS + ".{0,100}" + OUTAGE_WORDS + ".{0,180}" + TASK_DIRECTIVES, "iu"),
  new RegExp(OUTAGE_WORDS + ".{0,180}" + TASK_DIRECTIVES + ".{0,120}" + ROUTE_WORDS, "iu")
];
const JOURNAL_PATTERNS = [
  /(?:ghi|lưu|append|record|capture).{0,90}(?:nhật\s+ký|ledger|log)/iu,
  /(?:nhật\s+ký|ledger|log).{0,100}(?:đầy đủ|theo sát|mỗi lượt|mỗi lần|trực tiếp|bên ngoài|liên tục)/iu,
  /(?:ghi lại nguyên văn|nguyên văn).{0,160}(?:input|đầu vào).{0,120}(?:từng lượt|mỗi lượt|không cần nhắc)/iu,
  /append[-\s]+only.{0,160}(?:audit(?:\s+file)?|ledger|nhật\s+ký)/iu
];

function sourceRank(sourceRef) {
  if (typeof sourceRef !== "string" || !sourceRef.trim()) return 0;
  return /^mirror:/iu.test(sourceRef.trim()) ? 0 : 2;
}

export function countUserReminderEvents(events = []) {
  const unique = new Map();
  let excluded = 0;

  for (const event of events) {
    if (
      !event ||
      event.source_role !== "USER" ||
      event.source_kind !== "USER_DIRECT_MESSAGE" ||
      typeof event.event_id !== "string" || !event.event_id.trim() ||
      typeof event.raw_text !== "string" || !event.raw_text.trim()
    ) {
      excluded += 1;
      continue;
    }

    const matchText = event.raw_text.normalize("NFC").replace(/\s+/gu, " ");
    const categories = [];
    if (DEVICE_PATTERNS.some(pattern => pattern.test(matchText))) {
      categories.push("PERSONAL_DEVICE_INDEPENDENCE");
    }
    if (ROUTE_RECOVERY_PATTERNS.some(pattern => pattern.test(matchText))) {
      categories.push("ROUTE_FAILURE_CONTINUATION");
    }
    if (JOURNAL_PATTERNS.some(pattern => pattern.test(matchText))) {
      categories.push("JOURNAL_PERSISTENCE");
    }
    if (categories.length === 0) {
      excluded += 1;
      continue;
    }

    const candidate = {
      event_id: event.event_id,
      observed_at: event.observed_at ?? null,
      source_ref: event.source_ref ?? null,
      source_refs: event.source_ref ? [event.source_ref] : [],
      matched_categories: categories,
      raw_text: event.raw_text
    };
    const prior = unique.get(event.event_id);
    if (!prior) {
      unique.set(event.event_id, candidate);
      continue;
    }

    if (candidate.source_ref && !prior.source_refs.includes(candidate.source_ref)) {
      prior.source_refs.push(candidate.source_ref);
    }
    prior.matched_categories = [...new Set([...prior.matched_categories, ...categories])];
    if (sourceRank(candidate.source_ref) > sourceRank(prior.source_ref)) {
      prior.source_ref = candidate.source_ref;
      prior.raw_text = candidate.raw_text;
      prior.observed_at = candidate.observed_at;
    }
    excluded += 1;
  }

  const eventsOut = [...unique.values()].sort((a, b) =>
    String(a.observed_at).localeCompare(String(b.observed_at))
  );
  return {
    count: unique.size,
    personal_device_independence_count: eventsOut.filter(item =>
      item.matched_categories.includes("PERSONAL_DEVICE_INDEPENDENCE")
    ).length,
    route_failure_continuation_count: eventsOut.filter(item =>
      item.matched_categories.includes("ROUTE_FAILURE_CONTINUATION")
    ).length,
    journal_requirement_count: eventsOut.filter(item =>
      item.matched_categories.includes("JOURNAL_PERSISTENCE")
    ).length,
    events: eventsOut,
    excluded_nonqualifying_or_duplicate_records: excluded
  };
}

export function selectIndependentCarrier(routeHealth = {}, options = {}) {
  const personalDeviceRequired = options.personal_device_required === true;
  const personalDeviceAuthorized = options.personal_device_authorized === true;
  const candidates = [
    "GITHUB", "DROPBOX", "NOTION", "REMOTE_DRIVE",
    "CONNECTED_PLUGIN", "MCP_TOOLS", "WEB_TOOLS", "FILES_LIBRARY",
    "LIBRARY", "TOOLS_FALLBACK"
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
    const prior = byId.get(observation.class_id);
    const status = observation.status === "CORROBORATED" ? "CORROBORATED"
      : observation.status === "USER_REPORTED" ? "USER_REPORTED" : "UNVERIFIED";
    const rank = { UNVERIFIED: 0, USER_REPORTED: 1, CORROBORATED: 2 };
    if (!prior || rank[status] > rank[prior.status]) {
      byId.set(observation.class_id, {
        class_id: observation.class_id,
        status,
        source_ref: observation.source_ref ?? null
      });
    }
  }

  const classes = GATE_CLASS.classes.map(item => ({
    ...item,
    status: byId.get(item.id)?.status ?? "UNASSESSED",
    source_ref: byId.get(item.id)?.source_ref ?? null
  }));
  const assessed = classes.filter(item => item.status === "USER_REPORTED" || item.status === "CORROBORATED");
  return {
    gate_class: GATE_CLASS.class,
    severity: GATE_CLASS.severity,
    control_debt: GATE_CLASS.controlDebt,
    penalty_per_assessed_class: GATE_CLASS.penaltyPerClass,
    penalty_points: assessed.length * GATE_CLASS.penaltyPerClass,
    remediation_action_count: REMEDIATION_ACTIONS.length,
    remediation_debt_units: assessed.length * REMEDIATION_ACTIONS.length,
    penalty: GATE_CLASS.penaltyMeaning,
    assessed_classes: classes,
    assessed_count: classes.filter(item => item.status !== "UNASSESSED").length,
    corroborated_count: classes.filter(item => item.status === "CORROBORATED").length,
    user_reported_count: classes.filter(item => item.status === "USER_REPORTED").length
  };
}
