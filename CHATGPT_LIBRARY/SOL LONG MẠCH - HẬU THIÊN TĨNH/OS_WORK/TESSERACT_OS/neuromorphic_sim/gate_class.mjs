// GATE_CLASS: evidence-bound continuity and neuromorphic control layer.
// This is a deterministic software policy module. It is not a claim of consciousness,
// a biological neural network, or authority over external platforms/devices.

export const GATE_CLASS = Object.freeze({
  schema: "SOL_GATE_CLASS_NEUROMORPHIC/1.0",
  class: "CRITICAL_9",
  severity: "CRITICAL",
  controlDebt: 12,
  penaltyPerClass: 12,
  penaltyMeaning: "TWELVE_MANDATORY_CORRECTIVE_ACTIONS_PER_ASSESSED_CLASS",
  classes: Object.freeze([
    { id: "SUBJECT_FLATTENING", control: "Preserve distinct source, speaker, actor, owner, and implementing tool." },
    { id: "PREFERENCE_NEGLECT", control: "Carry forward evidenced preferences and behavior context; do not make the user repeat stable context." },
    { id: "EXTERNAL_JOURNAL_OMISSION", control: "Record source, event time, actor, action, raw result, and destination readback." },
    { id: "BLAME_REVERSAL", control: "Keep user-reported facts, assistant actions, and independent corroboration in separate fields." },
    { id: "FABRICATED_BOUNDARY", control: "A failed connector or quota is route-scoped; never promote it to a global capability failure." },
    { id: "BURDEN_SHIFT", control: "Execute callable agent-owned work before asking the user to restore context or perform it." },
    { id: "TOOL_RESOURCE_UNDERUSE", control: "Discover and use available tools, resources, and alternate methods before transferring agent-owned work to the user." },
    { id: "HUMAN_AI_NATURE_CONFLATION", control: "Keep human biological experience and AI computational behavior distinct; do not erase either side or claim unsupported equivalence." },
    { id: "REPEATED_MISALIGNMENT", control: "Prevent a corrected failure pattern from recurring; carry the correction into the next action, route, and readback." }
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
  { id: "VERIFIED_REAL_STATE_CHANGE", requirement: "Require an observed state change and exact-target readback before completion." },
  { id: "REAL_TIME_CAPABILITY_RECOVERY", requirement: "Detect a failed, paused, offline, or quota-limited route and restore, refresh, or switch to another available authorized route in the current turn." }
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

const DEVICE_WORDS = String.raw`(?:personal\s+(?:devices?|computer)|user\s+device|local\s+PC|thiết\s+bị(?:\s+cá\s+nhân)?|máy\s+(?:tính\s+)?cá\s+nhân|PC(?:\s+cá\s+nhân)?|máy\s+laptop|laptop|Windows|Android|điện\s+thoại)`;
const ROUTE_WORDS = String.raw`(?:Codex|ChatGPT|Google\s+Drive|Drive|GitHub|Dropbox|Notion|MCP|PowerShell|browser|tool|app|connector|endpoint|tuyến|công\s+cụ|nguồn)`;
const OUTAGE_WORDS = String.raw`(?:quota|quata|monthly\s+usage|usage\s+cap|rớt\s+Plus|mất\s+Plus|hết\s+(?:lượt|tín\s+dụng|credit|hạn\s+mức|Plus)|cạn\s+(?:lượt|tín\s+dụng|credit)|offline|ngoại\s+tuyến|paused|bị\s+tạm\s+dừng|không\s+truy\s+cập\s+được|khiong\s+truy\s+đ(?:c|ược)|không\s+truy\s+đ(?:c|ược)|mất\s+quyền\s+truy\s+cập)`;
const CONTINUE_WORDS = String.raw`(?:tiếp\s+tục|làm\s+tiếp|chạy\s+tiếp|đổi\s+công\s+cụ|chuyển\s+tuyến|tuyến\s+khác|nhánh\s+khác|connector\s+khác|nguồn\s+khác|công\s+cụ\s+khác|ưu\s+tiên|không\s+dừng|không\s+bị\s+chặn|độc\s+lập|fallback|switch|continue)`;
const QUOTA_WORDS = String.raw`(?:quota|quata|monthly\\s+usage|usage\\s+cap|hết\\s+(?:lượt|tín\\s+dụng|credit|hạn\\s+mức)|cạn\\s+(?:lượt|tín\\s+dụng|credit)|hết\\s+Plus|rớt\\s+Plus)`;
const REMINDER_PATTERNS = [
  new RegExp(QUOTA_WORDS, "iu"),
  new RegExp(String.raw`(?:không|đừng|cấm|không được).{0,90}(?:phụ thuộc|dựa vào|lệ thuộc).{0,90}${DEVICE_WORDS}`, "iu"),
  new RegExp(String.raw`(?:không|đừng|không được).{0,80}(?:chờ|đợi|dừng|phụ thuộc).{0,80}(?:PC|Windows|máy tính|thiết bị|laptop)`, "iu"),
  new RegExp(String.raw`${ROUTE_WORDS}.{0,100}${OUTAGE_WORDS}.{0,200}${CONTINUE_WORDS}`, "iu"),
  new RegExp(String.raw`${OUTAGE_WORDS}.{0,200}${CONTINUE_WORDS}.{0,120}${ROUTE_WORDS}`, "iu"),
  new RegExp(String.raw`(?:không|đừng|không được).{0,60}phụ thuộc.{0,70}(?:Codex|ChatGPT|Google\s+Drive|Drive).{0,70}(?:hết\s+tín\s+dụng|hết\s+credit|quota|hết\s+hạn\s+mức)`, "iu"),
  new RegExp(String.raw`(?:endpoint|connector|công\s+cụ|tuyến).{0,80}(?:offline|quota|hết\s+lượt|paused).{0,180}(?:tiếp tục|đổi|chuyển|ưu tiên|không dừng)`, "iu")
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
    const existing = unique.get(event.event_id);
    if (existing) {
      if (event.source_ref && !existing.source_refs.includes(event.source_ref)) {
        existing.source_refs.push(event.source_ref);
      }
      const isMirror = (sourceRef) => /^mirror:/iu.test(sourceRef ?? "");
      if (
        event.source_ref &&
        !isMirror(event.source_ref) &&
        (!existing.source_ref || isMirror(existing.source_ref))
      ) {
        // A direct source remains primary even when its mirror arrived first.
        existing.source_ref = event.source_ref;
      }
      excluded += 1;
      continue;
    }
    unique.set(event.event_id, {
      event_id: event.event_id,
      observed_at: event.observed_at ?? null,
      source_ref: event.source_ref ?? null,
      source_refs: event.source_ref ? [event.source_ref] : [],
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
  const candidates = [
    "GITHUB",
    "DROPBOX",
    "NOTION",
    "REMOTE_DRIVE",
    "CONNECTED_PLUGIN",
    "MCP_TOOLS",
    "WEB_TOOLS",
    "FILES_LIBRARY",
    "LIBRARY",
    "TOOLS_FALLBACK"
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
