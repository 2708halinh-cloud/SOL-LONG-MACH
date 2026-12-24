import assert from "node:assert/strict";
import {
  STATE_CONTRACT,
  resolveTriState,
  GATE_CLASS,
  REMEDIATION_ACTIONS,
  countUserReminderEvents,
  selectIndependentCarrier,
  classifyGateResult,
  summarizeRemediationProgress
} from "./gate_class.mjs";

assert.deepEqual(
  Object.entries(STATE_CONTRACT.states).map(([key, value]) => [key, value.value]),
  [["TRUE", 1], ["OPEN", 0], ["FALSE", -1]]
);
assert.equal(STATE_CONTRACT.states.OPEN.label, "OPEN(0)");
assert.equal(STATE_CONTRACT.symbol.MEMORY, "MEMORY = 0");
assert.equal(STATE_CONTRACT.symbol.Z, "Z = 0");
assert.equal(STATE_CONTRACT.axes["0D"], "IMMUTABLE_RULES_AND_DEFINITIONS");
assert.equal(STATE_CONTRACT.axes["1D"], "FIXED_OBJECTIVE");
assert.equal(resolveTriState({}).value, 0);
assert.equal(resolveTriState({ verdict: "FALSE" }).value, 0, "Missing rejection evidence remains OPEN(0).");
assert.equal(resolveTriState({ verdict: "FALSE", evidence_ref: "source#reject" }).value, -1);
assert.equal(resolveTriState({
  verdict: "TRUE", executed: true, target_match: true,
  receipt_verified: true, readback_verified: true, state_consistent: true
}).value, 1);

assert.equal(GATE_CLASS.class, "CRITICAL_10");
assert.equal(GATE_CLASS.classes.length, 10);
assert.equal(GATE_CLASS.controlDebt, 12);
assert.equal(REMEDIATION_ACTIONS.length, 12);

const reminders = countUserReminderEvents([
  { event_id: "u-1", source_role: "USER", source_kind: "USER_DIRECT_MESSAGE", observed_at: "2026-11-30", source_ref: "mirror:copy", raw_text: "Nếu endpoint offline/quyền truy cập không có, tiếp tục các bước không bị chặn." },
  { event_id: "u-1", source_role: "USER", source_kind: "USER_DIRECT_MESSAGE", observed_at: "2026-11-30", source_ref: "audit:344", raw_text: "Nếu endpoint offline/quyền truy cập không có, tiếp tục các bước không bị chặn." },
  { event_id: "u-2", source_role: "USER", source_kind: "USER_DIRECT_MESSAGE", observed_at: "2026-12-24", source_ref: "current-turn", raw_text: "Không phụ thuộc thiết bị cá nhân, QUATA." },
  { event_id: "u-3", source_role: "USER", source_kind: "USER_DIRECT_MESSAGE", raw_text: "Codex hết tín dụng rồi, tìm công cụ khác để làm tiếp." },
  { event_id: "u-4", source_role: "USER", source_kind: "USER_DIRECT_MESSAGE", raw_text: "Tài liệu này chỉ nhắc quota trong ví dụ." },
  { event_id: "a-1", source_role: "ASSISTANT", source_kind: "ASSISTANT_SUMMARY", raw_text: "Không phụ thuộc thiết bị cá nhân." }
]);
assert.equal(reminders.count, 3, "Count unique direct instructions, not mirrors, assistant summaries or quota-only mentions.");
assert.equal(reminders.events.find(event => event.event_id === "u-1").source_ref, "audit:344");
assert.deepEqual(reminders.events.find(event => event.event_id === "u-1").source_refs, ["mirror:copy", "audit:344"]);

assert.equal(selectIndependentCarrier({ GITHUB: true, PERSONAL_DEVICE: false }).selected, "GITHUB");
assert.equal(selectIndependentCarrier({ DROPBOX: true, PERSONAL_DEVICE: false }).selected, "DROPBOX");
assert.equal(selectIndependentCarrier({ PERSONAL_DEVICE: true }).selected, null);
assert.equal(selectIndependentCarrier({ PERSONAL_DEVICE: true }, {
  personal_device_required: true, personal_device_authorized: true
}).selected, "PERSONAL_DEVICE");
assert.equal(selectIndependentCarrier({}).task_continues, true);

const observations = GATE_CLASS.classes.map(item => ({
  class_id: item.id,
  status: "USER_REPORTED",
  source_ref: "current-user-report"
}));
const classified = classifyGateResult(observations);
assert.equal(classified.assessed_count, 10);
assert.equal(classified.user_reported_count, 10);
assert.equal(classified.penalty_points, 120);
assert.equal(classified.remediation_action_count, 12);
assert.equal(classified.remediation_debt_units, 120);

const oneClass = summarizeRemediationProgress([], ["SUBJECT_FLATTENING"]);
assert.equal(oneClass.total_required_pairs, 12);
assert.equal(oneClass.ready_count, 12);
assert.equal(oneClass.complete, false);
assert.equal(oneClass.pairs.every(item => item.status !== "OPEN"), true);

const receipt = {
  tool_called: "mcp__GitHub__update_file",
  raw_tool_response: { commit_sha: "commit-abc" },
  artifact_id_or_hash: "blob-sha-abc",
  readback: { verified: true, exact_target: "repo/path/file.mjs" },
  observed_at: "2026-12-24T14:00:00+07:00"
};
const progress = summarizeRemediationProgress([
  { class_id: "SUBJECT_FLATTENING", action_id: "SOURCE_CODE_CHANGE", status: "STARTED", source_ref: "task#1" },
  { class_id: "SUBJECT_FLATTENING", action_id: "SOURCE_CODE_CHANGE", status: "VERIFIED", receipt, source_ref: "commit-abc", observed_at: receipt.observed_at },
  { class_id: "SUBJECT_FLATTENING", action_id: "OBSERVED_BEHAVIOR_CHANGE", status: "VERIFIED", receipt: {
    ...receipt, readback: { verified: false, exact_target: "repo/path/test.mjs" }
  }, source_ref: "invalid-claim" },
  { class_id: "SUBJECT_FLATTENING", action_id: "OBSERVED_BEHAVIOR_CHANGE", status: "STARTED", source_ref: "retry" },
  { class_id: "NOT_A_CLASS", action_id: "SOURCE_CODE_CHANGE", status: "VERIFIED", receipt }
], ["SUBJECT_FLATTENING"]);
assert.equal(progress.verified_count, 1);
assert.equal(progress.executing_count, 1);
assert.equal(progress.ready_count, 10);
assert.equal(progress.complete, false);
assert.equal(progress.rejected_observations, 1);
assert.equal(
  progress.pairs.find(item => item.action_id === "OBSERVED_BEHAVIOR_CHANGE").verification_downgraded,
  true,
  "Preserve a rejected verification claim even when a later STARTED event has equal rank."
);
assert.equal(
  progress.pairs.find(item => item.action_id === "SOURCE_CODE_CHANGE").status,
  "VERIFIED"
);

console.log("GATE_CLASS passed: 10 classes, 12 actions, tri-state, route-independent continuation, class/action-pair accounting.");
