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

- `ACTIVE = 1`: execution is activated or in progress; not a completion claim.
- `CLOSED_TASK = 1`: only after action on the exact target, observable consequence, provider/action receipt, exact-target readback, target identity, and exact SHA-256 are present.
- `continuity_state = OPEN`: the source/objective remains in the live intake/action loop. Never map OPEN to 0 or FALSE.
- `task_state = ACTIVE`: execution remains in progress while work or an action edge remains.
- `result_polarity = NEUTRAL` and edge-level `binary_result = 0`: no verified result for that edge yet; this does not negate the OPEN signal or the whole objective.
- `FALSE`: only an explicit FALSE/off/invalid/disconnected state supplied or observed for the relevant target. `FLASE` is a separate source token; preserve it and do not normalize it to FALSE.
- Natural-language “chưa” and “không” are not state tokens. No `0_NULL_RESULT` marker is triggered by those words alone.
- Historical source-ledger labels remain provenance; the current runtime keeps continuity, task execution, and result polarity in separate fields.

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
- `FALSE`: explicit false/off/invalid/disconnected state only when directly supplied or observed. `FLASE` is a distinct source token; in `ACTIVE=FLASE` it means seen/inventoried but not participating in this round, not ontological negation.
- `0 = NEUTRAL/NEUTRON`: no verified result yet / neutral balance; it is not FALSE.
- `T0`: “Tỉnh Thức / Trạng thái Biết” in project terminology, not an unsupported claim about model subjective experience.
- Natural-language “chưa” is not a state token and does not require `[ERROR_CODE: 0_NULL_RESULT]`.
- `CLOSED_TASK` still requires exact-target action, observable consequence, receipt/log, and exact-target readback. This evidence gate prevents false success; it does not permit false negation of an OPEN signal.

Current carrier: `CURRENT_RUNTIME/OPEN_ACTIVE_FALSE_NEUTRAL_CURRENT.md`.
This correction supersedes earlier operational coercion while preserving the original historical text and its provenance.
