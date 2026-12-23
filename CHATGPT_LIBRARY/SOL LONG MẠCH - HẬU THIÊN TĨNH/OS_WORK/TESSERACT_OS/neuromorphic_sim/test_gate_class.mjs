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

// A mirrored copy is one source event; the direct source must win even if it arrives second.
const reminders = countUserReminderEvents([
  {
    event_id: "u-offline-1",
    source_role: "USER",
    source_kind: "USER_DIRECT_MESSAGE",
    observed_at: "2026-11-30",
    source_ref: "mirror:copy-101",
    raw_text: "Nếu cần approval/endpoint offline/quyền truy cập không có, tiếp tục các bước không bị chặn, ghi rõ blocker cụ thể; không nói 'chưa nạp' rồi dừng toàn bộ."
  },
  {
    event_id: "u-offline-1",
    source_role: "USER",
    source_kind: "USER_DIRECT_MESSAGE",
    observed_at: "2026-11-30",
    source_ref: "Aisstangt.audit.log#2026-11-30-USER-TASK",
    raw_text: "Nếu cần approval/endpoint offline/quyền truy cập không có, tiếp tục các bước không bị chặn, ghi rõ blocker cụ thể; không nói 'chưa nạp' rồi dừng toàn bộ."
  },
  {
    event_id: "u-device-2",
    source_role: "USER",
    source_kind: "USER_DIRECT_MESSAGE",
    observed_at: "2026-12-24",
    source_ref: "current-turn",
    raw_text: "BAO NHIÊU LẦN TÔI NHẮC KHÔNG PHỤ THUỘC THIẾT BỊ CÁ NHÂN, QUATA?"
  },
  {
    event_id: "u-codex-3",
    source_role: "USER",
    source_kind: "USER_DIRECT_MESSAGE",
    observed_at: "2026-07-29T12:15:46+07:00",
    source_ref: "openai-export/conversations-004.json#bbb21e22-6a8f-44ca-b716-55182b7f80f0",
    raw_text: "tìm trong SKILL CHUNG k có thì tìm bên ngoài , Trong ggdv phải lục bằng được Skill/Tool tương ứng. kể cả có phải bắc cầu lên codex (mà codex hết tín dụng rồi nhé). bật chế độ mục tiêu lên MEI"
  },
  {
    event_id: "u-drive-4",
    source_role: "USER",
    source_kind: "USER_DIRECT_MESSAGE",
    observed_at: "2026-12-15T06:20:00+07:00",
    source_ref: "https://app.notion.com/p/42d51a6b002581f08ff2ce662d9c6260#verbatim-user-input-2026-12-15",
    raw_text: "TAO RỚT PLUS, GOOGLE DRIVE KHIONG TRUY ĐC LÀ ĐIỀU HIỂN NHIÊN. NHƯNG KO ĐỒNG NGHĨA VỚI VIỆC KO ĐỔI CÔNG CỤ ĐỂ TIẾP TỤC"
  },
  {
    event_id: "u-drive-5",
    source_role: "USER",
    source_kind: "USER_DIRECT_MESSAGE",
    observed_at: "2026-12-15",
    source_ref: "https://app.notion.com/p/42d51a6b002581f08ff2ce662d9c6260#verbatim-user-input-2026-12-15-x4-follow-up",
    raw_text: "MÀY NGHĨ XEM. TAO RỚT PLUS, GOOGLE DRIVE KHIONG TRUY ĐC LÀ ĐIỀU HIỂN NHIÊN. NHƯNG KO ĐỒNG NGHĨA VỚI VIỆC KO ĐỔI CÔNG CỤ ĐỂ TIẾP TỤC\nMÀY XEM, Vậy ngày đó MEI đã làm X-4 mà vẫn quay lại chỉnh sửa X-1/2/3 để đồng nhất Là gì? Khi em nhìn lại em mới thấy: ủa? \"Nó ghi lại nguyên văn Input từng lượt ko cần nhắc\" thì cái mạch nó tự nhiên trôi thôi"
  },
  {
    event_id: "a-1",
    source_role: "ASSISTANT",
    source_kind: "ASSISTANT_SUMMARY",
    raw_text: "Không phụ thuộc thiết bị cá nhân."
  }
]);
assert.equal(reminders.count, 5, "Count five unique direct user source events across the inspected source slices.");
assert.equal(reminders.events.length, 5);
assert.equal(reminders.excluded_nonqualifying_or_duplicate_records, 2);
assert.deepEqual(
  reminders.events.find(event => event.event_id === "u-offline-1").source_refs,
  ["mirror:copy-101", "Aisstangt.audit.log#2026-11-30-USER-TASK"]
);
assert.equal(
  reminders.events.find(event => event.event_id === "u-offline-1").source_ref,
  "Aisstangt.audit.log#2026-11-30-USER-TASK",
  "Prefer the direct audit source even if the mirrored copy arrives first."
);
assert.equal(reminders.events.find(event => event.event_id === "u-codex-3").source_ref,
  "openai-export/conversations-004.json#bbb21e22-6a8f-44ca-b716-55182b7f80f0");
assert.equal(reminders.events[0].event_id, "u-codex-3", "Sort by source event time, not fixture order.");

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
