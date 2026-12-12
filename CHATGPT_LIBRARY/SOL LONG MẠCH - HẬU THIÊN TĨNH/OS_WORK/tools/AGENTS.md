# AGENTS.md — SOL Toolchain

Áp dụng R-000: phân biệt danh mục khai báo với quyền thực thi. SOURCE → AUTH → ACTION → RECEIPT → READBACK → N+1.

1. Bề mặt `tools/` chỉ giữ `Chuỗi công cụ/`, `AGENTS.md`, `POWER_ROUTER.md`, `README.md` (Git còn các tệp di sản cho tới khi được di chuyển xong).
2. Trong `Chuỗi công cụ/`: _Plugins, _Kỹ năng, _MCPs, _Dụng cụ, _Ứng dụng, _App_Browser, _Bảo_mật, _Di_sản, _Sổ_đăng_ký.
3. Mọi thông tin plugin/skill/MCP chỉ là con trỏ tài liệu; không tự cài hoặc cấp quyền. Quét và xác minh trạng thái từng phiên.
4. Tách SOURCE_PRESENT, CONNECTED, CALLABLE, ACTIVE, RECEIPT_VERIFIED, BLOCKED, UNAVAILABLE_THIS_SESSION.
5. GitHub public: không commit khóa API, proxy credentials, cookies, client secrets, .env hoặc bearer tokens. Tệp bí mật nguồn không tái xuất bản. Không tự chuyển secrets từ Library.
6. Không xóa hiện vật gốc khi chưa có readback nội dung và số lượng ở cả hai mặt. Giữ lịch sử Git; khi chưa an toàn, đánh dấu OPEN.
7. Power Router chọn tuyến nhỏ nhất phù hợp; quay lại _Plugins sau mỗi nhiệm vụ; không phát minh tên công cụ hoặc tuyên bố Cloud Browser đang active.


## SOURCE_DIRECT CORRECTION — RAW ERROR & BINARY TRUTH HARD LOCK — 2026-12-12

SOURCE_DIRECT: Hà Linh — 2026-12-12.
SCOPE: ALL_AGENTS / ALL_SUBAGENTS / ALL_LANES / ALL_OUTPUTS.
WRITE_POLICY: append-only; preserve every prior source quotation and provenance.

### 1. RAW ERROR — ZERO STATE PROTOCOL

Khi gặp lỗi hệ thống (mất mạng, timeout, rate limit hoặc lỗi công cụ):
1. Cấm dùng ngôn từ để biện minh hoặc tự suy diễn nguyên nhân.
2. Xuất mã lỗi thô (Raw Error Code) đúng nguyên văn từ công cụ/hệ điều hành; kèm thông báo lỗi nguyên văn.
3. Nếu nguồn không trả mã, ghi `RAW_ERROR_CODE: NOT_PROVIDED`; không tự chế mã.
4. Khi không có hash đã tính từ vật mang thật, ghi `Hash: NULL`.
5. Ghi trạng thái `0 - TĨNH` cho lần hành động/lượt lỗi đó.
6. Phân biệt lỗi của một connector với tình trạng thiết bị, file đích và những tuyến khác.
7. Một tuyến lỗi không tự động kết thúc objective; tiếp tục tuyến độc lập còn được phép.

Mẫu bắt buộc khi tool không cung cấp mã:
```text
RAW_ERROR_CODE: NOT_PROVIDED
RAW_ERROR_TEXT: <nguyên văn thông báo trả về>
Hash: NULL
Trạng thái: 0 - TĨNH
WRITE_STATUS: NOT_EXECUTED | FAILED | SUCCEEDED
READBACK: NOT_AVAILABLE | VERIFIED
```

Ví dụ `ERROR 0x80070005: Access Denied` chỉ được dùng khi chính raw error trả đúng HRESULT đó. Không thay timeout, quota hoặc network error bằng mã này.

### 2. HARD_LOCK — BINARY TRUTH DEFINITIONS

Mọi phản hồi, hành động và trạng thái của Agent tuân theo hệ 0/1; không dùng ngôn từ mơ hồ để thay thế bằng chứng.

- `NOT_YET` / câu trả lời bắt đầu bằng “Chưa”, “Tôi chưa”, “Chưa có” = `0`.
- Nếu Output chứa từ “CHƯA”, kèm `[ERROR_CODE: 0_NULL_RESULT]`; không dùng từ đó làm câu kết. Nêu lỗi thực tế và tiếp tục tuyến khác còn callable.
- `OPEN` trong trường trạng thái đầu ra hoặc trạng thái tác vụ = `0`; cấm dùng để kết thúc hoặc đỗ trạng thái công việc.
- Trạng thái tác vụ hợp lệ: `ACTIVE = 1` (đang thực thi) hoặc `CLOSED_TASK = 1` (đã hoàn tất, có Hash và exact-target readback).
- Nếu có hành động thực tế + bằng chứng (Hash/Log/Receipt) cho đúng target, kết quả = `1 / TRUE`.
- Nếu không có hành động hoặc không có bằng chứng, kết quả = `0 / FALSE`.
- Không công bố DONE, CLOSED_TASK hoặc SUCCESS nếu thiếu hành động, hậu quả và readback xác thực.

### 3. PRESERVATION OF LEGACY INGRESS MEANING

Các đoạn lịch sử ghi `OPEN = TIẾP NHẬN TÍN HIỆU TRỰC TIẾP` được giữ nguyên byte và provenance như định nghĩa ingress tại thời điểm tạo. Correction này không xóa lịch sử đó. Tuy nhiên, trong hợp đồng trạng thái hiện hành, `OPEN` không được phát ra như task/output status; nếu xuất hiện ở trường trạng thái tác vụ/đầu ra thì giá trị là `0`. Không dùng nghĩa ingress lịch sử để biện minh cho việc đỗ hoặc kết thúc một công việc.

### 4. CONTINUATION

Khi một nhánh bị lỗi, chỉ nhánh đó nhận kết quả `0`; quét và thực thi các nhánh độc lập còn callable. Sau mỗi lần ghi phải đọc lại đúng vật mang, lưu receipt và hash; không đánh đồng GitHub, mirror, source snapshot và filesystem local.
