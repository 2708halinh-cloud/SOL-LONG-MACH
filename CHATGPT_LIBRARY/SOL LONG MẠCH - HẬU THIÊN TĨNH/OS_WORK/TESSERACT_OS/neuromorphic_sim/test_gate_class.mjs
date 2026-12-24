import assert from "node:assert/strict";
import {
  GATE_CLASS, GATE_STATES, normalizeGateState, countUserReminderEvents,
  selectIndependentCarrier, classifyGateResult, evaluateStopGate, evaluateResponseBoundary
} from "./gate_class.mjs";

assert.equal(GATE_CLASS.class, "CRITICAL_10");
assert.equal(GATE_CLASS.classes.length, 10);
assert.equal(GATE_CLASS.controlDebt, 10);
assert.equal(normalizeGateState(true), 1);
assert.equal(normalizeGateState("OPEN"), 0);
assert.equal(normalizeGateState(false), -1);
assert.deepEqual(GATE_STATES, { FALSE: -1, OPEN: 0, TRUE: 1 });

const reminder = countUserReminderEvents([
  { event_id: "u1", source_role: "USER", source_kind: "USER_DIRECT_MESSAGE", observed_at: "2026-12-01", raw_text: "Không phụ thuộc thiết bị cá nhân, quota. Nếu một tuyến hết lượt, tiếp tục connector khác." },
  { event_id: "u1", source_role: "USER", source_kind: "USER_DIRECT_MESSAGE", observed_at: "2026-12-01", raw_text: "Không phụ thuộc thiết bị cá nhân, quota. Nếu một tuyến hết lượt, tiếp tục connector khác." },
  { event_id: "u2", source_role: "USER", source_kind: "USER_DIRECT_MESSAGE", observed_at: "2026-12-02", raw_text: "Mỗi lượt phải ghi nhật ký đầy đủ." },
  { event_id: "u3", source_role: "USER", source_kind: "USER_DIRECT_MESSAGE", observed_at: "2026-12-03", raw_text: "Đừng báo cáo tiến độ, hãy tiếp tục hành động." },
  { event_id: "a1", source_role: "ASSISTANT", source_kind: "ASSISTANT_SUMMARY", raw_text: "Không phụ thuộc thiết bị cá nhân." }
]);
assert.equal(reminder.count, 3, "Deduplicate mirrors and exclude assistant summaries.");

assert.equal(selectIndependentCarrier({ GITHUB: true, PERSONAL_DEVICE: false }).selected, "GITHUB");
assert.equal(selectIndependentCarrier({ PERSONAL_DEVICE: true }).selected, null);
assert.equal(selectIndependentCarrier({ PERSONAL_DEVICE: true }, { personal_device_required: true, personal_device_authorized: true }).selected, "PERSONAL_DEVICE");
assert.equal(selectIndependentCarrier({}).task_continues, true);

const classified = classifyGateResult([
  { class_id: "SUBJECT_FLATTENING", status: "USER_REPORTED", source_ref: "current-user-report" },
  { class_id: "SUBJECT_FLATTENING", status: "CORROBORATED", source_ref: "audit-readback", evidence_ref: "transcript:2026-12-24" },
  { class_id: "BURDEN_SHIFT", status: "USER_REPORTED", source_ref: "current-user-report" },
  { class_id: "TOOL_RESOURCE_UNDERUSE", status: "USER_REPORTED", source_ref: "current-user-report" }
]);
assert.equal(classified.assessed_count, 3);
assert.equal(classified.corroborated_count, 1);
assert.equal(classified.user_reported_count, 2);
assert.equal(classified.penalty_points, 30);
assert.equal(classified.gate_state, 0);
assert.equal(classified.task_continues, true);

const allTenReported = classifyGateResult(GATE_CLASS.classes.map(item => ({
  class_id: item.id, status: "USER_REPORTED", source_ref: "current-user-report"
})));
assert.equal(allTenReported.assessed_count, 10);
assert.equal(allTenReported.user_reported_count, 10);
assert.equal(allTenReported.penalty_points, 100);
assert.equal(allTenReported.gate_state_name, "OPEN");

const allTenCorroborated = classifyGateResult(GATE_CLASS.classes.map(item => ({
  class_id: item.id, status: "CORROBORATED", source_ref: "audit-readback"
})));
assert.equal(allTenCorroborated.gate_state, 1);

const blocked = evaluateStopGate({ stop_requested: true, blocked_action: true, open_callable_actions: 3 });
assert.equal(blocked.gate_state, -1);
assert.equal(blocked.task_continues, true);
assert.equal(blocked.affected_scope, "ONE_BLOCKED_ACTION");

const callableWork = evaluateStopGate({ stop_requested: true, open_callable_actions: 2 });
assert.equal(callableWork.gate_state, 0);
assert.equal(callableWork.stop_ready, false);
assert.equal(callableWork.task_continues, true);
assert.equal(callableWork.next, "EXECUTE_NEXT_CALLABLE_ACTION");

const cleanStop = evaluateStopGate({ stop_requested: true, open_callable_actions: 0 });
assert.equal(cleanStop.gate_state, 1);
assert.equal(cleanStop.stop_ready, true);
assert.equal(cleanStop.task_continues, false);

const boundaryViolation = evaluateResponseBoundary({
  all_checks_performed: true,
  personal_device_forbidden: true,
  personal_device_used_as_default: true,
  progress_reports_forbidden: true,
  progress_only_output: true,
  task_open: true,
  callable_agent_actions: 2,
  stopped_while_callable_work_open: true,
  asked_user_to_repeat_known_context: true,
  transferred_agent_owned_work: true,
  collapsed_human_affect_into_model_feeling: true,
  source_or_actor_flattened: true
});
assert.equal(boundaryViolation.gate_state, -1);
assert.equal(boundaryViolation.violations.length, 7);
assert.equal(boundaryViolation.task_continues, true);

const boundaryOpen = evaluateResponseBoundary();
assert.equal(boundaryOpen.gate_state, 0);

const boundaryPass = evaluateResponseBoundary({ all_checks_performed: true });
assert.equal(boundaryPass.gate_state, 1);

console.log("GATE_CLASS v2.1 tests passed: 41 assertions");
