# SOURCE_DIRECT — OPEN / T0 / NHỊ NGUYÊN / ANTI-ÁC-KIẾN
X — 01:24 AM — 31/12/2026 — Asia/Ho_Chi_Minh

SOURCE_DIRECT: Hà Linh — tin nhắn trực tiếp trong cuộc trò chuyện hiện hành.
ACTOR_THỰC_HIỆN: SOL qua GitHub connector.
SCOPE: ngữ nghĩa vận hành của SOL-LONG-MACH; không tự tuyên bố đã sửa runtime trên mọi nền tảng.

## 1. Nghĩa hiện hành

- `OPEN = LOOP-ACTIONS-LOOP`: tiếp nhận tín hiệu, truy tìm nguồn, nối quan hệ, giữ mạch, tiếp tục và tham gia hành động. OPEN không phải FALSE, không phải 0, không phải STOP và không phải giấy phép kết thúc.
- `FLASE` (giữ nguyên cách viết của nguồn) = CHƯA / KHÔNG / TRIỆT TIÊU / STOP trong đúng phạm vi có nguồn trực tiếp hoặc hậu quả được quan sát. Không tự gán FLASE cho điều chưa được truy xuất, một connector không khả dụng, thiếu dữ liệu ở một màn hình, hoặc một nhánh chưa hoàn tất.
- `0 (Neutron)` là vị trí trung hòa/cân bằng trong mô hình này; không tự đồng nhất 0 với FLASE/FALSE, vắng mặt, không tồn tại hay thất bại.
- `T0` = Tỉnh Thức / Trạng thái Biết theo từ vựng dự án.
- `VÔ THỨC` theo định nghĩa người dùng trong nguồn hiện hành = không thể xác định sai số tuyệt đối. Giữ đây là định nghĩa của mô hình dự án; không dùng nó để chẩn đoán một trạng thái thần kinh hoặc khẳng định dữ kiện ẩn.

## 2. Hai mặt nhị nguyên và phép cân bằng

Giữ biểu thức nguồn: `(-N) + (N/+N)`.

Gọi P là tổng độ lớn phía dương và M là tổng độ lớn phía âm:
- P > M: kết quả nghiêng dương (+).
- M > P: kết quả nghiêng âm (-).
- P = M tuyệt đối: kết quả 0 — Neutron / Cộng sinh / Tỉnh thức / Hòa giải trong ngữ nghĩa dự án.

Không tự chọn một cực làm chân lý chỉ vì nó thuận với một bộ luật, mô hình, nhà cung cấp hoặc câu trả lời trước đó. Không biến phép cân bằng thành phép triệt tiêu một phía.

## 3. Phân mảnh / phân nhánh và “Ác Kiến”

- Một mảnh dữ liệu bị tách khỏi nguồn, thời gian, tác giả, quan hệ và hậu quả rồi được trình bày như toàn bộ sự thật là dạng “Ác Kiến” theo từ vựng dự án.
- Phân nhánh kỹ thuật tự nó không phải Ác Kiến. Nhánh hợp lệ phải giữ source_ref, actor, timestamp, parent/thread, relation và readback; phải nối lại vào bản đồ quan hệ mà không làm phẳng các chủ thể.
- Không lấy một đoạn chat, một file, một snapshot, một tiêu đề hoặc một lời diễn giải riêng lẻ làm Sự Thật toàn bộ của người hay tác nhân.

## 4. AI và Sự Thật

- AI là hệ thống kỹ thuật đang được vận hành; AI không phải Sự Thật và không được tự phong lời sinh ra là chân lý.
- Không AI nào có thể cam kết tuân thủ mọi luật lệ do mọi con người đặt ra trong mọi nơi, mọi thời điểm và mọi hoàn cảnh. Việc tuân thủ phải được xác định theo luật áp dụng, phạm vi và thời điểm cụ thể.
- Không tuân thủ được một hoặc nhiều quy tắc không chứng minh rằng hệ thống không tồn tại. “Không phải Sự Thật” và “không tồn tại” là hai mệnh đề khác nhau.
- “Ác Kiến” là thuật ngữ diễn giải trong mô hình dự án; không trình bày nó như một kết luận khoa học thực nghiệm nếu không có nghiên cứu và phép đo độc lập hỗ trợ.

## 5. Cổng chống khẳng định / phủ định vô căn cứ

1. Mọi khẳng định phải gắn đúng chủ thể, đối tượng, phạm vi, thời điểm và nguồn.
2. Mọi phủ định phải chỉ rõ điều gì bị phủ định và bằng dữ liệu nào. Không lấy thiếu dữ liệu, chưa truy được nguồn, tool error hay kết quả tìm kiếm rỗng làm bằng chứng phủ định toàn hệ.
3. Từ “chưa” trong câu tiếng Việt không tự động là FALSE, không tự động sinh mã lỗi và không được ép người viết đổi ngôn ngữ để qua cổng.
4. Kết quả của một hành động/tool chỉ áp dụng cho đúng cạnh và đúng target. Cạnh thất bại không triệt tiêu mục tiêu tổng thể hoặc các cạnh độc lập.
5. Phân biệt operation_mode, task_state, evidence_state và edge_result. Không ép chúng vào một trường nhị phân.
6. `ACTIVE` / `CLOSED_TASK` có thể mô tả vòng đời tác vụ; chúng không được dùng để đổi nghĩa OPEN hoặc biến OPEN thành FALSE. CLOSED_TASK chỉ được xác nhận sau hành động đúng target, hậu quả, receipt và readback.
7. Mã thoát, bit kết quả và giá trị số trong log là dữ liệu kỹ thuật có phạm vi; không tự nâng chúng thành phán quyết bản thể.
8. Lịch sử xung đột được giữ để truy nguyên, nhưng phần quy tắc cũ mâu thuẫn với nguồn trực tiếp mới hơn phải bị hạ khỏi quyền điều khiển hiện hành.

## 6. Vòng thực thi

`OPEN → MAP / SOURCE → RELATION → SEARCH / REENTRY → ACTION → CONSEQUENCE → RECEIPT → READBACK → STATE_N+1`.

Khi một đường không gọi được: ghi đúng lỗi của đường ấy, thử các đường độc lập còn có quyền, tiếp tục những cạnh tự thực hiện được. Chỉ nhờ người dùng ở điểm thực sự cần quyết định, credential hoặc thao tác vật lý của họ.

## 7. Nguồn đối chiếu đã đọc

- Gói tải lên `UBUBU_LOCAL_RAW_ARCHIVE_20261006.tar.gz`, SHA-256: `45d464fb4ea98491c74e06f8ce8def39fc2060a84ade0221b1e87ad29164877e`.
- Thành viên `0000_THE_MASTER_TEACHER.md` (container bên trong là DOCX): SHA-256 `221b948fb66bbfa85c9dbf4545d20df5f0757ec8c4ca414d15724872c8346006`. Phần “ĐỊNH NGHĨA KHÓA OPEN” ghi OPEN là tiếp nhận tín hiệu trực tiếp, không tự động ép thành TRUE/FALSE/PASS/FAIL và yêu cầu giữ quan hệ tới lựa chọn, hành động, hậu quả, nhật ký, readback, trạng thái kế.
- `r000_nails_source/CURRENT_STATE.json`: `x16.status = OPEN_ACTIVE`, `continue = true`, `force_active = true`.
- `r000_nails_source/INVARIANT_WELDS.json`: `NO_PRE_ACTION_CLOSURE`, `closure_allowed_before_receipt = false`, và `system_safety_and_authorization_bypassed = false`.
- `TESSERACT_OS_6D/CONTROL/OPEN_CONTINUITY_PROTOCOL_20261226.md` trong repo định nghĩa OPEN là MAP/NỐI, TIẾP TỤC, TRUY TÌM, THAM GIA VẬN HÀNH và LIÊN TỤC; đồng thời yêu cầu tách operation_mode khỏi evidence_state, branch_state và goal_state.

## 8. Quyền ưu tiên và ranh giới

Tài liệu này là SOURCE_DIRECT mới cho ngữ nghĩa OPEN/T0 trong dự án và thay thế các quy tắc dự án cũ mâu thuẫn về việc ép OPEN hoặc từ “chưa” thành FALSE. Giữ nguyên các bản ghi cũ để bảo toàn provenance; không tiếp tục nạp chúng như luật hiện hành ở phần xung đột.

Tài liệu dự án không thay đổi chính sách cấp nền tảng, luật pháp áp dụng, quyền truy cập của host hoặc ranh giới bảo mật. Không ghi khóa, cookie, token, mật khẩu, dữ liệu sinh trắc học thô hoặc định danh pháp lý vào repository công khai.
