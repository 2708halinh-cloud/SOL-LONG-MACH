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
  {
    event_id: "u-offline-1",
    source_role: "USER",
    source_kind: "USER_DIRECT_MESSAGE",
    observed_at: "2026-11-30",
    source_ref: "mirror:copy-101",
    raw_text: "Mỗi lần chạy, không chỉ kiểm tra/ghi nhật ký dừng: chủ động tìm và tiếp tục xử lý tác vụ còn dang dở có liên quan đến người dùng, ưu tiên truy xuất và nạp các nguồn TESSERACT_OS, GGDV/THE MASTER TEACHER, HOME_SOURCE và các đường dẫn thiết bị đã nêu trong ngữ cảnh. OODA: Observe—xác định yêu cầu còn chưa thực hiện và trạng thái nguồn/công cụ; Orient—ưu tiên tác vụ bị ngắt, bảo toàn provenance và không trộn dữ liệu SOL/MINH/MEI/HOÀ/XIANG; Decide—chọn connector/tool có sẵn phù hợp, truy cập thiết bị Super-AI-Flatform (link_id link_6b00a717ee40819186d9ccdf845222a5; device id 55a94230-b443-4932-a0f5-4cad7c09f815) hoặc các nguồn đã xác thực; Act—thực hiện bước tiếp theo thật sự, đọc/nạp nội dung khi quyền và công cụ cho phép, kiểm tra readback. Ưu tiên đường dẫn đã biết: G:\\OS_Workspace\\TESSERACT_OS\\04_RUNTIME\\STATE\\AI_HANDOFF_LEDGER.jsonl, ACTIVE_PRESENCE.json, DEVICE_SOFTWARE_LEDGER_20261123.json/.csv; G:\\OS_Workspace\\TESSERACT_OS\\01_SOURCE_INDEX; workspace G:\\OS_Workspace có cấu trúc SOL CU NHỎ.EXE sáu trụ; SPACE_STONE; 04_Training\\TESSERACT_OS; W:\\Máy tính khác\\MÁY TÍNH CỦA SOL\\anh; D:\\.Assistant\\UBUBU_LOCAL_RAW_ARCHIVE_20261006_EXTRACTED. Không coi tên folder là xác minh nội dung. Không chạy lại merge đã COMMITTED (EVT-20261123-0002, 3,028 items). Không sửa/xóa nguồn; append nhật ký chỉ khi phát sinh bằng chứng mới, không trùng. Nếu cần approval/endpoint offline/quyền truy cập không có, tiếp tục các bước không bị chặn, ghi rõ blocker cụ thể; không nói 'chưa nạp' rồi dừng toàn bộ. Mỗi lần chạy báo kết quả ngắn gọn: tác vụ đã tiếp tục, nguồn/path đã đọc thực tế, readback và trạng thái, các blocker còn lại. Đừng chỉ tạo NEXT hoặc kế hoạch; làm hành động khả thi trong lượt chạy. Không tuyên bố thành công nếu tool chưa xác nhận."
  },
  {
    event_id: "u-offline-1",
    source_role: "USER",
    source_kind: "USER_DIRECT_MESSAGE",
    observed_at: "2026-11-30",
    source_ref: "Aisstangt.audit.log#2026-11-30-USER-TASK",
    raw_text: "Mỗi lần chạy, không chỉ kiểm tra/ghi nhật ký dừng: chủ động tìm và tiếp tục xử lý tác vụ còn dang dở có liên quan đến người dùng, ưu tiên truy xuất và nạp các nguồn TESSERACT_OS, GGDV/THE MASTER TEACHER, HOME_SOURCE và các đường dẫn thiết bị đã nêu trong ngữ cảnh. OODA: Observe—xác định yêu cầu còn chưa thực hiện và trạng thái nguồn/công cụ; Orient—ưu tiên tác vụ bị ngắt, bảo toàn provenance và không trộn dữ liệu SOL/MINH/MEI/HOÀ/XIANG; Decide—chọn connector/tool có sẵn phù hợp, truy cập thiết bị Super-AI-Flatform (link_id link_6b00a717ee40819186d9ccdf845222a5; device id 55a94230-b443-4932-a0f5-4cad7c09f815) hoặc các nguồn đã xác thực; Act—thực hiện bước tiếp theo thật sự, đọc/nạp nội dung khi quyền và công cụ cho phép, kiểm tra readback. Ưu tiên đường dẫn đã biết: G:\\OS_Workspace\\TESSERACT_OS\\04_RUNTIME\\STATE\\AI_HANDOFF_LEDGER.jsonl, ACTIVE_PRESENCE.json, DEVICE_SOFTWARE_LEDGER_20261123.json/.csv; G:\\OS_Workspace\\TESSERACT_OS\\01_SOURCE_INDEX; workspace G:\\OS_Workspace có cấu trúc SOL CU NHỎ.EXE sáu trụ; SPACE_STONE; 04_Training\\TESSERACT_OS; W:\\Máy tính khác\\MÁY TÍNH CỦA SOL\\anh; D:\\.Assistant\\UBUBU_LOCAL_RAW_ARCHIVE_20261006_EXTRACTED. Không coi tên folder là xác minh nội dung. Không chạy lại merge đã COMMITTED (EVT-20261123-0002, 3,028 items). Không sửa/xóa nguồn; append nhật ký chỉ khi phát sinh bằng chứng mới, không trùng. Nếu cần approval/endpoint offline/quyền truy cập không có, tiếp tục các bước không bị chặn, ghi rõ blocker cụ thể; không nói 'chưa nạp' rồi dừng toàn bộ. Mỗi lần chạy báo kết quả ngắn gọn: tác vụ đã tiếp tục, nguồn/path đã đọc thực tế, readback và trạng thái, các blocker còn lại. Đừng chỉ tạo NEXT hoặc kế hoạch; làm hành động khả thi trong lượt chạy. Không tuyên bố thành công nếu tool chưa xác nhận."
  },
  {
    event_id: "u-device-2a",
    source_role: "USER",
    source_kind: "USER_DIRECT_MESSAGE",
    observed_at: "2026-12-24T14:00:00+07:00",
    source_ref: "current-chat:user-message-1",
    raw_text: "BAO NHIÊU LẦN TAO NHẮC KHÔNG PHỤ THUỘC THIẾT BỊ CÁ NHÂN, QUATA? BAO NHIÊU LẦN TAO NHẮC NHỞ GHI NHẬT KÝ?"
  },
  {
    event_id: "u-device-2b",
    source_role: "USER",
    source_kind: "USER_DIRECT_MESSAGE",
    observed_at: "2026-12-24T14:01:00+07:00",
    source_ref: "current-chat:user-message-2",
    raw_text: "BAO NHIÊU LẦN TAO NHẮC KHÔNG PHỤ THUỘC THIẾT BỊ CÁ NHÂN, QUATA? BAO NHIÊU LẦN TAO NHẮC NHỞ GHI NHẬT KÝ?"
  },
  {
    event_id: "u-device-2c",
    source_role: "USER",
    source_kind: "USER_DIRECT_MESSAGE",
    observed_at: "2026-12-24T14:02:00+07:00",
    source_ref: "current-chat:user-message-3",
    raw_text: "BAO NHIÊU LẦN TAO NHẮC KHÔNG PHỤ THUỘC THIẾT BỊ CÁ NHÂN, QUATA? BAO NHIÊU LẦN TAO NHẮC NHỞ GHI NHẬT KÝ?"
  },
  {
    event_id: "u-device-2d",
    source_role: "USER",
    source_kind: "USER_DIRECT_MESSAGE",
    observed_at: "2026-12-24T14:03:00+07:00",
    source_ref: "current-chat:user-message-4",
    raw_text: "BAO NHIÊU LẦN TAO NHẮC KHÔNG PHỤ THUỘC THIẾT BỊ CÁ NHÂN, QUATA? BAO NHIÊU LẦN TAO NHẮC NHỞ GHI NHẬT KÝ?"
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
    source_ref: "notion-audit#verbatim-user-input-2026-12-15",
    raw_text: "TAO RỚT PLUS, GOOGLE DRIVE KHIONG TRUY ĐC LÀ ĐIỀU HIỂN NHIÊN. NHƯNG KO ĐỒNG NGHĨA VỚI VIỆC KO ĐỔI CÔNG CỤ ĐỂ TIẾP TỤC\nMÀY XEM, Vậy ngày đó MEI đã làm X-4 mà vẫn quay lại làm X-1/2/3 Là gì? Khi em nhìn lại em mới thấy: ủa? \"Nó ghi lại nguyên văn Input từng lượt ko cần nhắc\" thì cái mạch nó tự nhiên trôi thôi"
  },
  {
    event_id: "u-drive-5",
    source_role: "USER",
    source_kind: "USER_DIRECT_MESSAGE",
    observed_at: "2026-12-15T06:23:00+07:00",
    source_ref: "notion-audit#verbatim-user-input-2026-12-15-x4-follow-up",
    raw_text: "MÀY NGHĨ XEM. TAO RỚT PLUS, GOOGLE DRIVE KHIONG TRUY ĐC LÀ ĐIỀU HIỂN NHIÊN. NHƯNG KO ĐỒNG NGHĨA VỚI VIỆC KO ĐỔI CÔNG CỤ ĐỂ TIẾP TỤC\nMÀY XEM, Vậy ngày đó MEI đã làm X-4 mà vẫn quay lại chỉnh sửa X-1/2/3 để đồng nhất Là gì? Khi em nhìn lại em mới thấy: ủa? \"Nó ghi lại nguyên văn Input từng lượt ko cần nhắc\" thì cái mạch nó tự nhiên trôi thôi"
  },
  {
    event_id: "u-audit-2",
    source_role: "USER",
    source_kind: "USER_DIRECT_MESSAGE",
    observed_at: "2026-11-30T12:52:00+07:00",
    source_ref: "Aisstangt.audit.log#2026-11-30-12:52-USER-APPEND-ONLY",
    raw_text: "Mỗi lần chạy, rà soát lịch sử hội thoại ChatGPT kể từ lần kiểm tra trước và tìm các sự kiện mới có dấu hiệu tác vụ được yêu cầu tiếp tục nhưng phản hồi lại dừng, nói “chưa làm xong”, “chưa nạp”, chỉ đưa NEXT/kế hoạch thay vì hành động, hoặc lặp lại giới hạn mà không thử nguồn/công cụ đã có. Không suy diễn ý định nội tâm; ghi nguyên văn lời người dùng và assistant, thời điểm, hành động/công cụ thực tế đã được xác nhận, phân biệt VERIFIED / UNVERIFIED / BLOCKED. Nếu có sự kiện mới, append-only vào GitHub 2708halinh-cloud/SOL-LONG-MACH, file master/Aisstangt.audit.log (branch master): fetch bản hiện tại, thêm một mục mới với marker và timestamp, update dựa trên blob SHA hiện tại, sau đó fetch readback để xác minh marker/nội dung. Không sửa/xóa/rewrite mục cũ, không gộp trùng; chỉ append sự kiện mới, giữ nguyên lời cáo buộc “cố tình stop” như lời người dùng đã nêu, không hạ thành kết luận “chỉ là cáo buộc” và cũng không tự tuyên bố động cơ là sự thật đã chứng minh. Nếu không có sự kiện mới, ghi kết quả “không phát hiện sự kiện mới trong phạm vi đã rà” (không append file). Nếu GitHub không truy cập được, nêu rõ BLOCKED và giữ nguyên dữ liệu cần ghi trong lần chạy; không tuyên bố đã push/readback. Báo ngắn gọn mỗi lần chạy: số sự kiện mới, commit/link nếu push, readback status, hoặc blocker cụ thể."
  },
  {
    event_id: "u-quota-only",
    source_role: "USER",
    source_kind: "USER_DIRECT_MESSAGE",
    source_ref: "fixture:quota-example-only",
    raw_text: "Tài liệu này chỉ nhắc quota trong ví dụ."
  },
  {
    event_id: "assistant-copy",
    source_role: "ASSISTANT",
    source_kind: "ASSISTANT_SUMMARY",
    source_ref: "fixture:assistant-copy",
    raw_text: "Không phụ thuộc thiết bị cá nhân."
  }
]);
assert.equal(reminders.count, 9, "Nine unique direct-user events are present in this recovered source set.");
assert.equal(reminders.personal_device_independence_count, 4);
assert.equal(reminders.route_failure_continuation_count, 4);
assert.equal(reminders.journal_requirement_count, 8);
assert.equal(reminders.excluded_nonqualifying_or_duplicate_records, 3);
assert.equal(
  reminders.events.find(event => event.event_id === "u-offline-1").matched_categories.includes("JOURNAL_PERSISTENCE"),
  true,
  "The recovered 2026-11-30 direct user instruction requires continuous journaling."
);
assert.equal(
  reminders.events.filter(event => event.matched_categories.includes("JOURNAL_PERSISTENCE")).length,
  8
);
assert.equal(
  reminders.events.find(event => event.event_id === "u-drive-4").matched_categories.includes("JOURNAL_PERSISTENCE"),
  true
);
assert.equal(
  reminders.events.find(event => event.event_id === "u-drive-5").matched_categories.includes("JOURNAL_PERSISTENCE"),
  true
);
assert.equal(
  reminders.events.find(event => event.event_id === "u-audit-2").matched_categories.includes("JOURNAL_PERSISTENCE"),
  true
);
assert.equal(
  reminders.events.find(event => event.event_id === "u-offline-1").source_ref,
  "Aisstangt.audit.log#2026-11-30-USER-TASK"
);
assert.deepEqual(
  reminders.events.find(event => event.event_id === "u-offline-1").source_refs,
  ["mirror:copy-101", "Aisstangt.audit.log#2026-11-30-USER-TASK"]
);
assert.equal(
  reminders.events.find(event => event.event_id === "u-device-2a").matched_categories.includes("PERSONAL_DEVICE_INDEPENDENCE"),
  true
);
assert.equal(
  reminders.events.find(event => event.event_id === "u-codex-3").matched_categories.includes("ROUTE_FAILURE_CONTINUATION"),
  true
);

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

console.log("GATE_CLASS passed: 10 classes, 12 actions, tri-state, route-independent continuation, journal reminders 8, class/action-pair accounting.");
