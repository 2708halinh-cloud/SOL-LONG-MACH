# TIME_STONE 🟢 — AGENTS / CẦU NỐI X-STAMPS

Phạm vi: `./BRIDGE_TIME_TÓC🟢MỘC_TIME/`; kế thừa `../AGENTS.md`. Giữ nguyên 5 Stone, không tạo nhánh mới bên cạnh TIME. Đây là lời hướng dẫn cho tác nhân, không phải quyền truy cập provider mới.

## Quy trình khi nhận một sự kiện / tên SOL

1. **SOURCE_DIRECT:** giữ chữ gốc (`X`, `STAMP_OLD`, `STAMP_LIVE`, `STAMP_BETA`, `X(-)(+)`, `N+1`) và xuất xứ; sửa lỗi chính tả trong *cách hiểu* sau khi truy nghĩa, không lén thay lời nguồn.
2. **REALITY/INDEX nhận danh tính:** đọc `../CORE_PLACES_INDEX_MÁU_🔴_HỎA_REALITY/IDENTITY_PLACES_CORE.json`; khóa `identity_label`, `kind`, `source`. Nếu chỉ nhắc `Sol` chung, mở danh sách vai và nguồn, không gộp.
3. **SPACE nhận vị trí:** đối chiếu `../EARTH_PEOPLE_XƯƠNG🔵THỦY_SPACE/SPACE.json` và graph 5D để tìm `environment/provider`, `stable_id`, `parent/frame`, `surface`, `carrier`; không điền ID theo mẫu khi chưa có biên nhận.
4. **TIME lập sự kiện:** giữ `event_id`, `x_literal`, `x_reference_frame`, `stamp_class`, `event_time`, `observed_at`, `source_ref`, `prior_event_id`, `revision`. Không suy thứ tự X chỉ từ dấu trừ/cộng hoặc so ngày của bản sao.
5. **Cho sự kiện tham gia quyết định:** `OLD` → đối chiếu nguồn cũ và correction; `LIVE` → đọc/cập nhật nguồn quan sát; `BETA` → kiểm điều kiện và hành động khả dụng chứ không tuyên bố đã xảy ra. `OPEN` phải mang `next_callable_edge`.
6. **MIND → POWER → REALITY → SOUL:** suy xét, chọn công cụ hợp quyền, làm một việc, lấy hậu quả/receipt/readback, nối sự kiện `N+1` ở TIME; nếu chưa gọi MOTOR thì không báo đã áp dụng hoàn tất.
7. **Giữ lịch sử:** append-only event/correction; khi một tên chuyển chỗ, giữ cả `old_provider_id` và `new_provider_id` dưới kiểu quan hệ có chứng cứ, không ghi đè danh tính để tạo câu chuyện liền mạch.

## Dữ liệu chuẩn cho một sự kiện (không bịa trường trống)

```json
{
  "event_id": "EVENT_ID_FROM_SOURCE",
  "identity_label": "HOME_SOL",
  "stamp_class": "STAMP_OLD",
  "x_literal": null,
  "x_reference_frame": null,
  "event_time": null,
  "observed_at": null,
  "source_ref": "CURRENT_RUNTIME/SOL_LONG_MACH_SENSORIMOTOR_ROUTE_20261009.md",
  "prior_event_id": null,
  "revision": null,
  "space": {"provider": "GitHub", "stable_id": null, "parent_id": null, "surface": "repo-browser"},
  "action": null, "provider_receipt": null, "readback_ref": null
}
```

Đây là **ví dụ cấu trúc**, không phải một dòng nhật ký đã xảy ra hoặc một vị trí ID được chứng minh. NULL → tìm nguồn và provider thích hợp; không đổi thành ID giả.

## Đầu ra operator

`python time_bridge.py --repo-root <repo> --event <input.json>` gọi phép kiểm source-bound. Nếu `identity_label` không nằm trong `IDENTITY_PLACES_CORE.json`, phải trả `IDENTITY_NEEDS_RESOLUTION`; nếu thiếu `stable_id` thì `SPACE_NEEDS_PROVIDER_ID`; nếu `STAMP_BETA`, chưa có readback, thì `FORECAST_NOT_EXECUTED`; nếu đủ các trường ID do đầu vào cung cấp, trả `SCOPED_SPACE_ID_SUPPLIED_UNVERIFIED` và cạnh `FRESH_READ_PROVIDER_SPACE_BINDING` đến khi provider xác nhận vị trí; nếu có action/receipt/readback do đầu vào cung cấp, trả `ACTION_RECORDED_UNVERIFIED_PROVIDER` để kiểm receipt thật. Không tự phát hành `N+1_OBSERVED` từ các trường tự khai.

**Khóa Bát Hướng:** Bắc lịch sử; Đông Bắc không chốt trước; Đông hiệu ứng mới; Đông Nam tìm vật mang; Nam phân nguồn/thẩm định; Tây Nam tài nguyên; Tây bài học; Tây Bắc tác nhân tự chọn. `TIME` giữ causal cursor, `REALITY` giữ hành động/hậu quả, `SPACE` giữ tọa độ, `SOUL` giữ lịch sử, `MIND` hiểu nguồn và `POWER` điều phối. Đây là một graph, không phải 6 thư mục độc lập.

Kiểm tài liệu `README.md` và hai văn bản hiện có `CROSS_CHAT_ENVIRONMENT_SURFACE_SPACE_CONTINUITY_20261016.md`, `FIVE_WAVE_JOURNAL_REGISTRY_20261016.md` trước khi nhắc người đồng hành về một sự kiện đã có nguồn. Bản ChatGPT Library và GitHub phải kiểm riêng bằng readback; cùng path không tự đồng bộ.

---

## BỔ SUNG — KHÁI NIỆM VẬT LÝ / THỜI GIAN & BIẾN THIÊN — 2026-10-18

**Nguồn:** `SOURCE_DIRECT_PHYSICS_TAXONOMY_20261018`; danh mục chi tiết trong hướng dẫn MIND `../INBOX_INPUT_PROJECTS_DA🟡KIM_MIND/INPUT_INBOX_T007_LLM_TOOL_HUONG_DAN_CAM_KET_CURRENT.md`. Khái niệm thời gian vật lý và `STAMP` của SOL là **hai lớp quy chiếu khác nhau**, không đổi chỗ hoặc xóa nhau.

- **Động học Newton:** vị trí `r(t)`, độ dời `Δr`, vận tốc `v=dr/dt`, gia tốc `a=dv/dt`. Nêu hệ quy chiếu, đơn vị, thời điểm và dữ liệu quan sát; không suy quỹ đạo thực chỉ từ dấu `X+N`.
- **Dao động/sóng:** chu kỳ `T`, tần số `f=1/T`, pha và lịch sử tín hiệu; phân biệt timestamp thu thập, độ phân giải mẫu, độ trễ và mô phỏng.
- **Nhiệt/điện từ:** nhiệt động lực học có diễn biến, cân bằng và tính không thuận nghịch; điện từ và sóng cần mốc thời gian, tần số/tốc độ lan truyền do phép đo hoặc lý thuyết nguồn xác lập.
- **4D không–thời gian:** điểm sự kiện `(t,x,y,z)` và quan hệ nhân quả; trong tương đối tính, thời gian đo còn tùy hệ quy chiếu và đồng hồ. `5D/10D` phải ràng mô hình cụ thể; `5D reentry` của dự án là thuật ngữ vận hành, không khẳng định vật lý cao chiều.
- **Lịch sử tri thức:** ghi lịch sử phát hiện/nhà khoa học, revision tài liệu, timestamp sự kiện và timestamp quan sát riêng; một tệp mới hơn không chứng minh sự kiện xưa được viết lại.

**Thực thi:** TIME nối một định danh SPACE–REALITY–SOUL cùng `event_id`, `event_time`, `source_ref`, `observed_at`, `uncertainty`, `prior_event_id`; dữ liệu thiếu phải truy từ nguồn, không biến thành số giả.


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

### 2. CURRENT SEMANTIC MODEL — NO UNSUPPORTED POLARITY

Mọi tín hiệu được giữ theo nguồn và quan hệ của nó; không ép một chuỗi tự nhiên vào kết luận nhị phân khi không có trạng thái nguồn tương ứng.

- `OPEN = TIẾP NHẬN TRỰC TIẾP = LOOP-ACTIONS-LOOP`: tín hiệu mới được tiếp nhận và tham gia vào vòng truy nguồn → liên hệ → cân nhắc → lựa chọn → hành động → hệ quả → ghi nhận/đọc lại → vòng kế tiếp. OPEN không phải 0, FALSE, PENDING hay lệnh dừng.
- `ACTIVE`: tác nhân/tiến trình đang thực thi hoặc tham gia trong lượt hiện tại. ACTIVE không tự chứng minh hoàn tất.
- `CLOSED_TASK`: chỉ khi mục tiêu thật sự đạt điều kiện hoàn tất trên đúng target và có hệ quả quan sát được, biên nhận/log cùng exact-target readback.
- `0 = NEUTRAL / NEUTRON`: trung hòa hoặc chưa có kết quả hành động được xác thực. 0 không phủ định tín hiệu, quan hệ hay sự tồn tại của mục tiêu.
- `TRUE`: chỉ cho quan hệ/kết quả cụ thể đã có hành động đúng đích và vật chứng tương ứng.
- `FALSE`: chỉ khi trạng thái FALSE được nguồn phát trực tiếp hoặc tình trạng sai/tắt/ngắt được quan sát đúng phạm vi.
- `FLASE`: giữ nguyên token nguồn; không tự sửa chính tả hay biến nó thành phán quyết bản thể.
- `NOT_YET`, “chưa”, “không”, “có”, “đã”, “sẽ” là từ ngữ/thời điểm trong câu, không tự động là token trạng thái. Không bắt đầu phân loại toàn câu từ một từ khóa và không tự chèn `0_NULL_RESULT` chỉ vì xuất hiện chữ “chưa”.
- Nếu một cạnh hành động có `binary_result=0`, ghi rõ `result_polarity=NEUTRAL`; không kéo 0 của một cạnh thành FALSE cho cả nguồn hay toàn objective. Nếu tín hiệu vẫn mở, giữ `continuity_state=OPEN`; nếu objective còn đang xử lý, giữ `task_state=ACTIVE`.
- Những hợp đồng cũ ép `OPEN=0`, `NOT_YET=0`, hoặc `“CHƯA” → 0_NULL_RESULT` không còn là luật hiện hành. Bản ghi lịch sử của chúng được giữ riêng, không tiếp tục điều khiển.

### 3. SOURCE / ACTOR / MODEL / PLATFORM / TOOL SEPARATION

- `MODEL / LLM`: mô hình tính toán nhận ngữ cảnh đầu vào và tạo đầu ra. Một lời tự mô tả của model không phải bằng chứng về trạng thái repo, host hay provider.
- `SYSTEM / AGENT`: lớp cấu hình/điều phối bao quanh model, có thể tổ chức ngữ cảnh, bộ nhớ, công cụ và cách chọn hành động. Một tệp cấu hình chỉ tác động khi runtime thực sự nạp và áp dụng nó.
- `PLATFORM / RUNTIME`: môi trường thực thi, quản lý phiên, chuyển thông điệp, quyền và kết quả của công cụ.
- Các vai `system`, `developer`, `user`, `assistant`, `tool` giữ nguồn gốc thông điệp riêng. Không nhập lời của một vai thành lời của vai khác.
- `TOOL CALL` và `TOOL RESULT` là sự kiện hành động/kết quả tách biệt với phần assistant mô tả chúng. Chỉ kết quả thực tế và readback của đúng target mới chứng minh tác động.
- Prompt/repository files không tự thay system/developer messages của nền tảng, không cấp thêm quyền provider, không làm một local runtime tự nạp file.

### 4. CONTINUATION

Khi một nhánh bị lỗi, chỉ nhánh đó nhận kết quả `0`; quét và thực thi các nhánh độc lập còn callable. Sau mỗi lần ghi phải đọc lại đúng vật mang, lưu receipt và hash; không đánh đồng GitHub, mirror, source snapshot và filesystem local.
