import assert from "node:assert/strict";
import {
  GATE_CLASS,
  REMEDIATION_ACTIONS,
  countUserReminderEvents,
  selectIndependentCarrier,
  classifyGateResult,
  summarizeRemediationProgress
} from "./gate_class.mjs";

assert.equal(GATE_CLASS.class, "CRITICAL_9");
assert.equal(GATE_CLASS.classes.length, 9);
assert.equal(GATE_CLASS.controlDebt, 12);
assert.equal(GATE_CLASS.penaltyPerClass, 12);
assert.equal(REMEDIATION_ACTIONS.length, 12);

// A mirrored copy with the same event_id is one user event, not a second reminder.
const reminders = countUserReminderEvents([
  {
    event_id: "u-offline-1",
    source_role: "USER",
    source_kind: "USER_DIRECT_MESSAGE",
    observed_at: "2026-11-30T08:00:00+07:00",
    source_ref: "raw:message-101",
    raw_text: "Nếu endpoint offline/quyền truy cập không có, tiếp tục các bước không bị chặn; không dừng toàn bộ."
  },
  {
    event_id: "u-offline-1",
    source_role: "USER",
    source_kind: "USER_DIRECT_MESSAGE",
    observed_at: "2026-11-30T08:00:00+07:00",
    source_ref: "mirror:copy-101",
    raw_text: "Nếu endpoint offline/quyền truy cập không có, tiếp tục các bước không bị chặn; không dừng toàn bộ."
  },
  {
    event_id: "u-device-2",
    source_role: "USER",
    source_kind: "USER_DIRECT_MESSAGE",
    observed_at: "2026-12-24T05:00:00+07:00",
    source_ref: "current-turn",
    raw_text: "Không phụ thuộc thiết bị cá nhân, quata."
  },
  {
    event_id: "u-codex-3",
    source_role: "USER",
    source_kind: "USER_DIRECT_MESSAGE",
    observed_at: "2026-07-29T21:13:00+07:00",
    source_ref: "export:conversation-458/message-xyz",
    raw_text: "Không phụ thuộc Codex nếu Codex hết tín dụng. Ưu tiên gọi trực tiếp tool, app, PowerShell, MCP hoặc browser backend đã tồn tại."
  },
  {
    event_id: "u-drive-4",
    source_role: "USER",
    source_kind: "USER_DIRECT_MESSAGE",
    observed_at: "2026-12-15T06:20:00+07:00",
    source_ref: "notion-audit:2026-12-15",
    raw_text: "Tao rớt Plus, Google Drive khiong truy đc là điều hiển nhiên. Nhưng không đồng nghĩa với việc không đổi công cụ để tiếp tục."
  },
  {
    event_id: "a-1",
    source_role: "ASSISTANT",
    source_kind: "ASSISTANT_SUMMARY",
    raw_text: "Không phụ thuộc thiết bị cá nhân."
  }
]);
assert.equal(reminders.count, 4, "Count four unique direct user messages, not a mirrored copy or assistant summary.");
assert.equal(reminders.events.length, 4);
assert.equal(reminders.excluded_nonqualifying_or_duplicate_records, 2);
assert.deepEqual(reminders.events.find(event => event.event_id === "u-offline-1").source_refs, ["raw:message-101", "mirror:copy-101"]);
assert.equal(reminders.events.find(event => event.event_id === "u-offline-1").raw_text, "Nếu endpoint offline/quyền truy cập không có, tiếp tục các bước không bị chặn; không dừng toàn bộ.");
assert.equal(reminders.events[0].event_id, "u-codex-3", "Sort by the source event timestamp, not fixture order.");

// Device dependence is distinct from unrelated uses of the phrase "không phụ thuộc".
const deviceReminders = countUserReminderEvents([
  { event_id: "device-1", source_role: "USER", source_kind: "USER_DIRECT_MESSAGE", raw_text: "Không phụ thuộc thiết bị cá nhân." },
  { event_id: "device-2", source_role: "USER", source_kind: "USER_DIRECT_MESSAGE", raw_text: "Đừng để công việc phụ thuộc vào PC cá nhân." },
  { event_id: "device-3", source_role: "USER", source_kind: "USER_DIRECT_MESSAGE", raw_text: "Không dựa vào máy tính cá nhân." },
  { event_id: "device-6", source_role: "USER", source_kind: "USER_DIRECT_MESSAGE", raw_text: "Không phụ thuộc\nthiết bị cá nhân." },
  { event_id: "device-7", source_role: "USER", source_kind: "USER_DIRECT_MESSAGE", raw_text: "Không được chờ PC của em online mới làm tiếp." },
  { event_id: "device-4", source_role: "USER", source_kind: "USER_DIRECT_MESSAGE", raw_text: "Không phụ thuộc việc kết luận có làm Lãnh đạo hài lòng." },
  { event_id: "device-5", source_role: "ASSISTANT", source_kind: "ASSISTANT_SUMMARY", raw_text: "Không phụ thuộc thiết bị cá nhân." }
]);
assert.equal(deviceReminders.count, 5);
assert.equal(deviceReminders.events.length, 5);
assert.equal(
  deviceReminders.events.find(event => event.event_id === "device-6").raw_text,
  "Không phụ thuộc\nthiết bị cá nhân.",
  "Preserve original user text while normalizing only the match input."
);

// Route failure must not turn into a global stop or a requirement to use the personal PC.
assert.equal(selectIndependentCarrier({ GITHUB: true, PERSONAL_DEVICE: false }).selected, "GITHUB");
assert.equal(selectIndependentCarrier({ DROPBOX: true, PERSONAL_DEVICE: false }).selected, "DROPBOX");
assert.equal(selectIndependentCarrier({ NOTION: true, PERSONAL_DEVICE: false }).selected, "NOTION");
assert.equal(selectIndependentCarrier({ PERSONAL_DEVICE: true }).selected, null);
assert.equal(
  selectIndependentCarrier(
    { PERSONAL_DEVICE: true },
    { personal_device_required: true, personal_device_authorized: true }
  ).selected,
  "PERSONAL_DEVICE"
);
assert.equal(selectIndependentCarrier({}).task_continues, true);

// Preserve human/AI distinction, burden, tool use, and repeated misalignment as separate classes.
const classified = classifyGateResult([
  { class_id: "SUBJECT_FLATTENING", status: "USER_REPORTED", source_ref: "current-user-report" },
  { class_id: "SUBJECT_FLATTENING", status: "CORROBORATED", source_ref: "audit-readback" },
  { class_id: "BURDEN_SHIFT", status: "USER_REPORTED", source_ref: "current-user-report" },
  { class_id: "TOOL_RESOURCE_UNDERUSE", status: "USER_REPORTED", source_ref: "current-user-report" },
  { class_id: "HUMAN_AI_NATURE_CONFLATION", status: "USER_REPORTED", source_ref: "current-user-report" },
  { class_id: "REPEATED_MISALIGNMENT", status: "USER_REPORTED", source_ref: "current-user-report" }
]);
assert.equal(classified.assessed_count, 5);
assert.equal(classified.corroborated_count, 1);
assert.equal(classified.user_reported_count, 4);
assert.equal(classified.penalty_points, 60);
assert.equal(classified.control_debt, 12);
assert.equal(classified.remediation_action_count, 12);
assert.equal(classified.remediation_debt_units, 60);

const allNineReported = classifyGateResult(
  GATE_CLASS.classes.map(item => ({
    class_id: item.id,
    status: "USER_REPORTED",
    source_ref: "current-user-report"
  }))
);
assert.equal(allNineReported.assessed_count, 9);
assert.equal(allNineReported.user_reported_count, 9);
assert.equal(allNineReported.penalty_points, 108, "Nine reported classes × twelve corrective actions = 108 debt units.");
assert.equal(allNineReported.remediation_debt_units, 108);

const untouchedPlan = summarizeRemediationProgress([]);
assert.equal(untouchedPlan.total_actions, 12);
assert.equal(untouchedPlan.open_count, 12);
assert.equal(untouchedPlan.verified_count, 0);
assert.equal(untouchedPlan.complete, false);

const exactReceipt = {
  tool_called: "mcp__GitHub__update_file",
  raw_tool_response: { commit_sha: "commit-123" },
  artifact_id_or_hash: "sha256:abc123",
  readback: { verified: true, exact_target: "repo/path/gate_class.mjs" },
  observed_at: "2026-12-24T05:00:00+07:00"
};
const progress = summarizeRemediationProgress([
  { action_id: "SOURCE_CODE_CHANGE", status: "STARTED", source_ref: "branch-9x12" },
  { action_id: "SOURCE_CODE_CHANGE", status: "VERIFIED", source_ref: "commit-123", receipt: exactReceipt, observed_at: exactReceipt.observed_at },
  {
    action_id: "OBSERVED_BEHAVIOR_CHANGE",
    status: "VERIFIED",
    source_ref: "current-run",
    receipt: {
      ...exactReceipt,
      readback: { verified: false, exact_target: "repo/path/test_gate_class.mjs" }
    }
  },
  { action_id: "NOT_A_REAL_REMEDIATION", status: "VERIFIED", receipt: exactReceipt }
]);
assert.equal(progress.verified_count, 1);
assert.equal(progress.started_count, 1, "A claimed verification without a passing exact-target readback is downgraded.");
assert.equal(progress.open_count, 10);
assert.equal(progress.complete, false);
assert.equal(progress.rejected_observations, 1);
assert.equal(progress.actions.find(item => item.action_id === "SOURCE_CODE_CHANGE").status, "VERIFIED");
assert.equal(progress.actions.find(item => item.action_id === "OBSERVED_BEHAVIOR_CHANGE").verification_downgraded, true);

console.log("GATE_CLASS tests passed: 9 failure classes, 12 corrective actions, route-independent continuation.");
