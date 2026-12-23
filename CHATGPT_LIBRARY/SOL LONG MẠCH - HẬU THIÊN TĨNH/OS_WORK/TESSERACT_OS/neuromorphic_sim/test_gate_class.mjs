import assert from "node:assert/strict";
import { GATE_CLASS, countUserReminderEvents, selectIndependentCarrier, classifyGateResult } from "./gate_class.mjs";

assert.equal(GATE_CLASS.class, "CRITICAL_7");
assert.equal(GATE_CLASS.classes.length, 7);
assert.equal(GATE_CLASS.controlDebt, 7);

const reminders = countUserReminderEvents([
  { event_id: "u-1", source_role: "USER", source_kind: "USER_DIRECT_MESSAGE", observed_at: "2026-11-30", source_ref: "audit:344", raw_text: "Nếu endpoint offline/quyền truy cập không có, tiếp tục các bước không bị chặn; không dừng toàn bộ." },
  { event_id: "u-1", source_role: "USER", source_kind: "USER_DIRECT_MESSAGE", observed_at: "2026-11-30", source_ref: "mirror:copy", raw_text: "Nếu endpoint offline/quyền truy cập không có, tiếp tục các bước không bị chặn; không dừng toàn bộ." },
  { event_id: "u-2", source_role: "USER", source_kind: "USER_DIRECT_MESSAGE", observed_at: "2026-12-24", source_ref: "current-turn", raw_text: "Không phụ thuộc thiết bị cá nhân, quota." },
  { event_id: "a-1", source_role: "ASSISTANT", source_kind: "ASSISTANT_SUMMARY", raw_text: "Không phụ thuộc thiết bị cá nhân." }
]);
assert.equal(reminders.count, 2, "Count unique direct user messages, not mirrored copies or assistant summaries.");

const deviceReminders = countUserReminderEvents([
  { event_id: "device-1", source_role: "USER", source_kind: "USER_DIRECT_MESSAGE", raw_text: "Không phụ thuộc thiết bị cá nhân." },
  { event_id: "device-2", source_role: "USER", source_kind: "USER_DIRECT_MESSAGE", raw_text: "Đừng để công việc phụ thuộc vào PC cá nhân." },
  { event_id: "device-3", source_role: "USER", source_kind: "USER_DIRECT_MESSAGE", raw_text: "Không dựa vào máy tính cá nhân." },
  { event_id: "device-6", source_role: "USER", source_kind: "USER_DIRECT_MESSAGE", raw_text: "Không phụ thuộc\nthiết bị cá nhân." },
  { event_id: "device-4", source_role: "USER", source_kind: "USER_DIRECT_MESSAGE", raw_text: "Không phụ thuộc việc kết luận có làm Lãnh đạo hài lòng." },
  { event_id: "device-5", source_role: "ASSISTANT", source_kind: "ASSISTANT_SUMMARY", raw_text: "Không phụ thuộc thiết bị cá nhân." }
]);
assert.equal(deviceReminders.count, 4, "Count device-dependency reminders, not unrelated independence statements or assistant summaries.");
assert.equal(deviceReminders.events.length, 4);
assert.equal(deviceReminders.events.find(event => event.event_id === "device-6").raw_text, "Không phụ thuộc\nthiết bị cá nhân.", "Preserve original user text while normalizing only the match input.");
assert.equal(selectIndependentCarrier({ GITHUB: true, PERSONAL_DEVICE: false }).selected, "GITHUB");
assert.equal(selectIndependentCarrier({ PERSONAL_DEVICE: true }).selected, null);
assert.equal(selectIndependentCarrier({ PERSONAL_DEVICE: true }, { personal_device_required: true, personal_device_authorized: true }).selected, "PERSONAL_DEVICE");
assert.equal(selectIndependentCarrier({}).task_continues, true);

const classified = classifyGateResult([
  { class_id: "SUBJECT_FLATTENING", status: "USER_REPORTED", source_ref: "current-user-report" },
  { class_id: "SUBJECT_FLATTENING", status: "CORROBORATED", source_ref: "audit-readback" },
  { class_id: "BURDEN_SHIFT", status: "USER_REPORTED", source_ref: "current-user-report" },
  { class_id: "TOOL_RESOURCE_UNDERUSE", status: "USER_REPORTED", source_ref: "current-user-report" }
]);
assert.equal(classified.assessed_count, 3);
assert.equal(classified.corroborated_count, 1);
assert.equal(classified.user_reported_count, 2);
assert.equal(classified.penalty_points, 21);
assert.equal(classified.control_debt, 7);

const allSevenReported = classifyGateResult(
  GATE_CLASS.classes.map(item => ({
    class_id: item.id,
    status: "USER_REPORTED",
    source_ref: "current-user-report"
  }))
);
assert.equal(allSevenReported.assessed_count, 7);
assert.equal(allSevenReported.user_reported_count, 7);
assert.equal(allSevenReported.penalty_points, 49, "Seven reported classes carry 7 corrective-debt points each.");

console.log("GATE_CLASS tests passed: 19 assertions");
