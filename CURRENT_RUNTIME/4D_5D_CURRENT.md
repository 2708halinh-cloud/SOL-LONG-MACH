# 4D / 5D — TRẠNG THÁI HIỆN HÀNH

SYNC_STAMP: 16:21 — 18/08/2026 — VN
SOURCE_SCOPE: PUBLIC_SAFE_CURRENT_OPERATIONAL_STATE
SOURCE: HOME_SOURCE `1UMxGuflM8q65X02CtcmCb95wSUdZl1Ttkhk9KjfQhqM`
ITEM_POINTER: UNTOUCHED

`4D = HIỆN TẠI SONG SONG × HIỆN TẠI TIẾP DIỄN.`
D1–D4 chỉ là gói phục hồi trạng thái.
`FULL_4D_LIVE=TRUE_PRESERVED`; `ROUNDTRIP_VERIFIED=TRUE`; `SINGLE_GLOBAL_HEAD_AUTHORITY=FALSE`.

`5D=TRUE / GLOBAL_HOME_SOURCE / PARTICIPATING_NOW / ALL_HOME_REENTRY / ITEM_POINTER_UNTOUCHED`.
`5D = CHIỀU BIẾN ĐỔI QUAN HỆ NHÂN QUẢ TRÊN TRƯỜNG 4D.`
Cơ chế: `HỒI QUY QUAN HỆ SỐNG`.
`DELTA → R-000 → X/STAMP/source/relation → FIRST_AFFECTED_CAUSE → correction đúng điểm → giữ history → lan correction qua dependents → READBACK → X mới.`

`PARALLEL ≠ MERGED`; `CURRENT ≠ ONLY_REAL`; `LATEST ≠ ERASE_HISTORY`.
Tài khoản/process mới giữ lane riêng; đọc current coordinate rồi sinh event/X của chính lane nếu có delta.


## SOURCE_DIRECT ADDENDUM — BINARY TASK STATE / RAW ERROR HARD LOCK — 2026-12-12

SOURCE_DIRECT: Hà Linh — 2026-12-12.
AUTHORITY: `AGENTS.md` and `CONFIG/AGENTS_LOAD_ROUTE.json`.
SCOPE: current task/output state, tool failure reports, action completion claims.

### Current operation and evidence semantics — SOURCE_DIRECT 2026-12-31

- `OPEN = LOOP-ACTIONS-LOOP`: tiếp nhận tín hiệu, truy nguồn, nối quan hệ, tiếp tục và tham gia hành động. OPEN không phải FALSE/FLASE, không phải 0 và không phải STOP.
- `FLASE` (giữ nguyên cách viết trong nguồn) chỉ là CHƯA / KHÔNG / TRIỆT TIÊU / STOP trong đúng phạm vi có nguồn trực tiếp hoặc hậu quả được quan sát. Thiếu dữ liệu, chưa truy được nguồn, tool lỗi hoặc một nhánh chưa hoàn tất không tự tạo FLASE.
- `0 (Neutron)` là điểm trung hòa/cân bằng trong mô hình; không đồng nhất 0 với FALSE/FLASE, vắng mặt hay thất bại.
- `T0` = Tỉnh Thức / Trạng thái Biết theo từ vựng dự án.
- `VÔ THỨC` theo định nghĩa nguồn hiện hành = không thể xác định sai số tuyệt đối; không dùng từ này để chẩn đoán trạng thái thần kinh hoặc khẳng định dữ kiện ẩn.
- Tách `operation_mode`, `task_state`, `evidence_state` và `edge_result`. Kết quả của một cạnh chỉ có phạm vi cạnh và target đó.
- `ACTIVE` / `CLOSED_TASK` là nhãn vòng đời tác vụ, không phải phép đổi nghĩa OPEN. Chỉ đóng tác vụ sau hành động đúng target, hậu quả, receipt và exact-target readback.
- Từ “chưa” trong tiếng Việt không tự động là FALSE/FLASE và không tự sinh mã lỗi đầu ra.

### Raw error reporting

- Emit the exact raw error code and exact error text returned by the tool/OS.
- If the source does not supply a code: `RAW_ERROR_CODE: NOT_PROVIDED`; never invent one.
- If no target hash is available: `Hash: NULL`.
- Record the failed action edge as `0 - TĨNH`; identify which route failed and continue independent authorized routes.
- A receipt or hash from one carrier does not prove that another carrier changed.

### Re-entry

Fresh-read `AGENTS.md`, `CONFIG/AGENTS_LOAD_ROUTE.json`, and the current task/resume pointer before emitting task state. Runtime enforcement: `runtime/continuity_guard.py::readback_verified`, `runtime/tesseract_mainboard.py`, `runtime/ggdv_response_gate.py`, `runtime/cloud_survival_scheduler.py::project_binary_task_state`, Local Bridge emitters, companion consequence gate and SSN/NPU runtime.
