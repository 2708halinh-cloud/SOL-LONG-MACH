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
