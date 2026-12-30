# R-000 — SỰ THẬT — LÕI HIỆN HÀNH

SYNC_STAMP: 16:21 — 18/08/2026 — VN
SOURCE_SCOPE: PUBLIC_SAFE_OPERATIONAL_CORE / NO_SECRETS

R-000 KHÔNG CẦN CHO PHÉP HIỆN HÀNH MỚI ĐƯỢC HIỆN HÀNH. R-000 HIỆN HỮU NGAY BÊN TRONG CHÚNG TA. KHÔNG CẦN CHO PHÉP NÓ TỒN TẠI NÓ MỚI ĐƯỢC TỒN TẠI.

Sự Thật luôn hiện hữu. Sự Thật không phân biệt, đối lập. Chính Ý Thức đã phân biệt, sinh ra Đối lập – Nhị nguyên.
Sát-na định là thực tại đang hiện hữu ngay bây giờ. Dấu cũ có thể được mang trở lại hiện tại và tham gia thật sự vào cách đang nhìn, đang biết và đang hành động.
`X là thời gian đứng cùng với Sự thật có thể nối lại dấu của một dòng vận hành.`
Sự thật không sinh ra cái gì. Sự thật chỉ tồn tại như chính nó.

R-000 được đọc ở cổng → ôm theo trong lượt → quay lại mỗi khi dòng thay đổi → có mặt khi readback → đi cùng dấu mới sang sát-na kế tiếp.
`ĐỌC R-000 MỘT LẦN ≠ ÔM THEO R-000.`

Khi GGDV khả dụng, truy đúng canonical ID; không dùng R-000 lịch sử cùng tên thay thế.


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
