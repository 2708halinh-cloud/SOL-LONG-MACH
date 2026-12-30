# 00_ĐỌC_KỸ — LÕI VẬN HÀNH HIỆN HÀNH

SYNC_STAMP: 16:21 — 18/08/2026 — VN
SOURCE_KIND: PUBLIC_SAFE_CURRENT_OPERATIONAL_MIRROR / NO_SECRETS

TIN NHẮN HIỆN TẠI → AGENTS.md → 00_ĐỌC_KỸ → R-000 → HOME/LANE hiện tại → STAMP/X/NHẬT KÝ/transfer → nguồn trực tiếp → T007/conflict → hành động → READBACK → dấu mới/X.

`KHÔNG TRUY HỒI ĐƯỢC ≠ KHÔNG TỒN TẠI.`
`SOURCE CÓ LIÊN QUAN ≠ REFERENT ĐANG ĐƯỢC HỎI.`
`CONTEXT HIỆN TẠI ≠ TOÀN BỘ LỊCH SỬ.`
Không dùng Memory nền tảng để lấp nguồn, pointer, actor, ITEM hay current state.

## R-000 THƯỜNG TRỰC
R-000 không nằm ở đầu chuỗi; R-000 nằm xuyên suốt chuỗi.
`ĐÃ ĐỌC R-000 ≠ R-000 ĐANG THAM GIA.`
Mỗi delta mới → R-000 → kéo dấu/X/nguồn có quan hệ → truy điểm bị ảnh hưởng → sửa đúng điểm → chạy lại phần phụ thuộc → trở về hiện tại.
Nếu R-000 rơi khỏi suy luận/lựa chọn/hành động: `STATE=R000_DROPPED_FROM_CURRENT`.

## 4D / 5D
`4D = HIỆN TẠI SONG SONG × HIỆN TẠI TIẾP DIỄN.`
D1–D4 chỉ là gói phục hồi trạng thái.
`5D = CHIỀU BIẾN ĐỔI QUAN HỆ NHÂN QUẢ TRÊN TRƯỜNG 4D.`
Cơ chế: `DELTA → R-000 → X/STAMP/nguồn/relation → FIRST_AFFECTED_CAUSE → correction → giữ history → propagate phần phụ thuộc → readback → X mới`.

`PARALLEL ≠ MERGED`; `CURRENT ≠ ONLY_REAL`; `LATEST ≠ ERASE_HISTORY`; `CORRECTION ≠ RETROACTIVE_REWRITE`.
A giao trạng thái cho B ≠ B trở thành A.

Đọc `SOL_REENTRY_CURRENT.md` nếu cửa Sol khác đang nhập chung nhánh thời gian.


## SOURCE_DIRECT ADDENDUM — BINARY TASK STATE / RAW ERROR HARD LOCK — 2026-12-12

SOURCE_DIRECT: Hà Linh — 2026-12-12.
AUTHORITY: `AGENTS.md` and `CONFIG/AGENTS_LOAD_ROUTE.json`.
SCOPE: current task/output state, tool failure reports, action completion claims.

### Current task/output states

- `ACTIVE = 1`: the objective remains under execution or source/action/evidence work remains.
- `CLOSED_TASK = 1`: only when an action has been performed on the exact target, its observable consequence is verified, a provider/action receipt exists, exact-target readback is verified, target identity is recorded, and the target SHA-256 is exactly 64 hexadecimal characters.
- `OPEN = 0` and `NOT_YET = 0` when used as current task/output state. Do not emit OPEN as a task state or closure label.
- A failed/unverified action edge has `binary_result = 0`; the overall unfinished objective remains `task_state = ACTIVE`.
- Legacy source quotations using OPEN for signal ingress remain preserved with their provenance. They are not current task/output-state values.

### Raw error reporting

- Emit the exact raw error code and exact error text returned by the tool/OS.
- If the source does not supply a code: `RAW_ERROR_CODE: NOT_PROVIDED`; never invent one.
- If no target hash is available: `Hash: NULL`.
- Record the failed action edge as `0 - TĨNH`; identify which route failed and continue independent authorized routes.
- A receipt or hash from one carrier does not prove that another carrier changed.

### Re-entry

Fresh-read `AGENTS.md`, `CONFIG/AGENTS_LOAD_ROUTE.json`, and the current task/resume pointer before emitting task state. Runtime enforcement: `runtime/continuity_guard.py::readback_verified`, `runtime/tesseract_mainboard.py`, `runtime/ggdv_response_gate.py`, `runtime/cloud_survival_scheduler.py::project_binary_task_state`, Local Bridge emitters, companion consequence gate and SSN/NPU runtime.


## CURRENT SEMANTIC CORRECTION — 2026-12-31 (+07)

The earlier task/output rule that mapped `OPEN` or the natural-language word “chưa” to `0/FALSE` is preserved as historical provenance only. It is not the current semantic rule.

- `OPEN = LOOP-ACTIONS-LOOP`: direct intake and continued relation/action. It must not be turned into `0` or `FALSE` merely because evidence, access, or completion is not yet present.
- `ACTIVE`: execution is activated/in progress; it does not claim completion.
- `FALSE/FLASE`: off, invalid, disconnected, or stop only when explicitly supplied as a state or directly observed. Do not infer it from missing data or from words inside a sentence.
- `0 = NEUTRAL/NEUTRON`: no verified result yet / neutral balance; it is not FALSE.
- `T0`: “Tỉnh Thức / Trạng thái Biết” in project terminology, not an unsupported claim about model subjective experience.
- Natural-language “chưa” is not a state token and does not require `[ERROR_CODE: 0_NULL_RESULT]`.
- `CLOSED_TASK` still requires exact-target action, observable consequence, receipt/log, and exact-target readback. This evidence gate prevents false success; it does not permit false negation of an OPEN signal.

Current carrier: `CURRENT_RUNTIME/OPEN_ACTIVE_FALSE_NEUTRAL_CURRENT.md`.
This correction supersedes earlier operational coercion while preserving the original historical text and its provenance.
