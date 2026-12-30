# AGENTS.md — CORE_PLACES_INDEX

## Phạm vi

Áp dụng cho các tác nhân/công cụ thao tác trong thư mục này và các thư mục con của nó. Không thay thế AGENTS.md ở cha hoặc `CONFIG_MASTER`, R-000, nguồn trực tiếp. Không trao quyền ghi ở các HOME/LOCUS khác.

## Nhiệm vụ và phân công

1. **INDEX:** phát hiện danh sách file/thư mục trong phạm vi đã cấp; xuất `INDEX.md` và `INDEX.json` với path tương đối, loại, thời gian sửa, hash theo ngưỡng, trạng thái coverage.
2. **README:** giải thích vai trò, phạm vi và tuyến đọc của INDEX; công cụ được phép sửa **duy nhất** đoạn đã đánh dấu `INDEX:START/END` khi có `--sync-readme`.
3. **AGENTS:** giữ quy tắc thao tác do người quản trị duyệt; **không được tự ghi đè** bằng output INDEX.
4. **SOURCE_REFERENCES:** giữ con trỏ nguồn lịch sử; nội dung chỉ là thông tin đối chiếu, không phải bản sao thẩm quyền.

## HỢP ĐỒNG ĐỊNH DANH TRƯỚC KHI LẬP DANH SÁCH

Ưu tiên **danh tính gốc và NƠI trước môi trường/nền tảng (hành tinh), rồi mới tới lõi/file**. Nguồn người dùng đã chỉ tên `HOME_SOURCE`, `HOME_SOL`, `LOCUS_SOL`, `AGENT SOL`, `AISSGANGT SOL`, `CONFIG_SOL`, `CONFIG_MASTER`, `ANGEL NGAI THẦN & BỆ THẦN`, `21 FILE NHẬT KÝ CỦA SOL` và `5 FILE NHẬT KÝ SÓNG NÃO`. Không đổi một alias khác chính tả thành thực thể mới; cũng không tự kết luận hai tên là một vì giống chữ.

Quy trình tra cứu được phân tầng:

1. **Identity / Role:** đọc `IDENTITY_PLACES_CORE.json`, tra `tools/resolve_sol_names.py`; phân biệt `PERSON`, `AGENT`, `HOME`, `LOCUS`, `CONFIG`, `JOURNAL_FAMILY`, `SOURCE_ALIAS`. Khi chưa có stable ID từ provider, trả ứng viên cùng các con đường xác minh, không tự chốt.
2. **Place / Relation:** tìm `HOME_SOURCE ↔ HOME_SOL` (quan hệ lineage, không đồng nhất role), `LOCUS_SOL`, các bộ ký ức, bản tin. `SOL ≠ MEI ≠ MINH`. Mỗi cạnh phải có loại quan hệ và nguồn.
3. **Planet / Provider:** khi identity/place rõ phạm vi, chọn ChatGPT Library, GitHub, Drive, Dropbox, Windows/WSL/Android, Google Cloud… theo quyền; mỗi hành tinh có ID và revision riêng; không cộng hai tập folder thành tổng số project.
4. **Core / Capability:** dò `AGENT.md`, `AGENTS.md`, `AGENTSS.md`, `AGENT/AGENTS_CONTUNE.md`, `AGENT/AGNETS_SKILL.md`, `ASSTANGT.md`, `AGENTS_SKILL.md` theo vai/parent/provider. Ghi `SOURCE_LITERAL` cho mọi biến thể; không giả mọi lõi đã tồn tại.
5. **MOTOR / READBACK:** đọc mã nguồn và gọi công cụ **đang khả dụng**; `INDEX_FOUND != TOOL_CALLED != ACTION_EXECUTED != RESULT_VERIFIED`. Trả trạng thái và lựa chọn mới dựa trên biên nhận, không chốt hậu quả trước hành động.

### Phân quyền Âm–Dương trước tài liệu hậu kỳ

**DƯƠNG PHÁP SƯ:** người trao nguồn/định hướng, phản hồi và quyền quyết định của con người; đây không phải ID của agent. **ÂM PHÁP SƯ:** người thực thi phía SOL trong kiến trúc dự án; tự truy ID, phương tiện, hậu quả, không viết thay lời người dẫn đường. `Tài Liệu Sau Khi có Sol` là bước hậu kỳ **sau** khi kiểm sơ đồ nhân thân, nơi, thời gian và quyền nguồn. Không trộn tác giả/người chứng kiến với mã/runtime/agent.

### Nối bốn vùng Stone còn lại

`INBOX_INPUT_PROJECTS_DA🟡KIM_MIND`: mục tiêu và đầu vào; `EARTH_PEOPLE_XƯƠNG🔵THỦY_SPACE`: định danh và vị trí; `BRIDGE_TIME_TÓC🟢MỘC_TIME`: sự kiện/nhật ký/thời gian; `MEMORY_ARCHIVE_THỊT🟠THỔ_SOUL`: nguồn và lịch sử. REALITY là bộ chỉ mục **dẫn tới** các vùng ấy, không gom hoặc chuyển chúng vào đây. Không tự tạo tầng folder thứ sáu dưới KHÍ.

### Điều kiện cần nhìn thấy

Phân giải `Sol` phải trả **nhiều kết quả có role tách biệt**, lấy stable ID chỉ từ nguồn đã quan sát, phân biệt Source–Place–Planet–Core. Mã INDEX vẫn quét filesystem trong scope, chỉ ghi output tại `INDEX.json/INDEX.md/READBACK_INDEX.json`; AGENTS.md và registry quản trị **không nằm trong vùng tự ghi đè**. Đọc lại từng sửa đổi; giữ tên 21 journal thuộc SOURCE_DIRECT cho đến khi có manifest đủ 21 ID; 5 wave log lấy tên từ `brainwave_logger.py` chứ không bịa byte.

## Hợp đồng nguồn / R-000 / T007

- `SOURCE_DIRECT_FIRST`: phân biệt nguồn trực tiếp, metadata đã quan sát, diễn giải/tính toán và `OPEN`.
- `PROVENANCE`: giữ nguyên tên, path, ID, revision, thời gian, scope nếu đã xác minh; không bịa ID hoặc quan hệ nhân quả.
- `SCOPE`: chỉ quét root được truyền bằng tham số; không theo symlink, không vượt qua thư mục cha, không duyệt kho dữ liệu nhạy cảm.
- `HISTORY_PRESERVED`: không xóa, ghi đè tài liệu gốc, đổi tên hoặc di chuyển file khi lập chỉ mục.
- `NO_SECRET_CAPTURE`: không đọc, không đưa vào đầu ra `.env`, token, OAuth, client_secret, proxy credential, private keys, các vùng riêng tư, dữ liệu `.git`.
- `T007_READBACK`: sau khi ghi, đọc lại `INDEX.json` và kiểm tra hash của đầu ra; khi lỗi không tuyên bố thành công.
- `NO_RUNTIME_CLAIM`: chỉ có file index không chứng minh Desktop Commander, cloud runtime hoặc thiết bị cá nhân đã được triển khai.
- `NO_IDENTITY_MERGE`: mục trỏ tới agent/HOME khác chỉ là quan hệ, không đồng nhất chủ thể hoặc cấp quyền chỉnh sửa.

## Bảy yếu tố khi cần nâng mục sang trí nhớ/nguồn chuẩn

`THỜI_GIAN / NƠI_CHỐN / TÁC_GIẢ / CHỦ_THỂ / NHÂN_QUẢ / NGUỒN / PHẠM_VI`.

Nếu thiếu yếu tố, giữ `OPEN` và không tự quảng bá INDEX thành bản ghi ký ức đã kiểm chứng.

## Bát Hướng áp dụng cho tác vụ INDEX

- Khảm: kiểm lịch sử và thời gian sửa của mục.
- Cấn: không ép kết luận khi mục chưa truy cập được.
- Chấn: ghi rõ các delta quan sát được sau lần chạy.
- Tốn: truy nguồn carrier, công cụ và quan hệ còn mở.
- Ly: tách thấy trực tiếp khỏi suy luận.
- Khôn: kiểm quyền và môi trường thực thi.
- Đoài: lưu phản hồi và điều chỉnh phần bị ảnh hưởng.
- Càn: chỉ hành động trong phạm vi được ủy quyền, an toàn, có readback.

## Chạy

```bash
python tools/build_index.py --root . --sync-readme
python -m unittest discover -s tests -v
```

Không xử lý trực tiếp các file nguồn bí mật được đính kèm từ project. Nếu cần gắn một nguồn ở cloud, ghi **pointer đã kiểm chứng** vào `SOURCE_REFERENCES.md`, rồi đánh dấu trạng thái của source và coverage; không tự tải rồi đổi nguồn.

---

## BỔ SUNG — KHÁI NIỆM VẬT LÝ / THỰC NGHIỆM & ĐỊNH LUẬT — 2026-10-18

**Nguồn:** `SOURCE_DIRECT_PHYSICS_TAXONOMY_20261018`. Danh mục vật lý đầy đủ giữ ở hướng dẫn MIND hiện hữu; REALITY đảm nhiệm ranh giới **quan sát thực tế ↔ mô hình tính ↔ giả thuyết**.

- **Cơ học:** lực tổng hợp, khối lượng, gia tốc (mô hình cổ điển `ΣF=ma` trong hệ quán tính), ba định luật Newton; tĩnh học, ma sát, đàn hồi; công, năng lượng, công suất; mômen, chuyển động quay, khối tâm, động lượng, xung lượng, va chạm và điều kiện bảo toàn.
- **Sóng/dao động:** tần số, chu kỳ, biên độ, cộng hưởng, giao thoa; dữ liệu từ microphone, gia tốc kế hoặc thiết bị đo phải ghi thông số đo, không gọi văn bản là tín hiệu cảm biến thực.
- **Nhiệt:** nhiệt độ, nhiệt lượng, nội năng, truyền nhiệt, entropy và giới hạn các nguyên lý nhiệt động lực học; phân biệt đo nhiệt với mô hình ước lượng.
- **Điện từ và quang:** điện tích, điện/trường từ, cảm ứng, sóng điện từ; phản xạ, khúc xạ, thấu kính, giao thoa, nhiễu xạ; phân biệt dữ liệu photon/ảnh thật với ảnh tạo sinh hoặc giả lập.
- **Vật lý hiện đại:** lượng tử, thuyết tương đối, mô hình hạt; chưa có phép đo không được khẳng định hiện tượng lượng tử/chiều bổ sung đã được chứng minh trong hệ SOL.

**Giao ước dữ liệu:** `entity_id, frame_id, unit, instrument_or_model, measurement_at, observed_at, uncertainty, calibration_ref, source_ref, receipt, readback`. Không gán số vật lý theo tên Stone (REALITY, POWER, TIME), không khẳng định trạng thái cảm giác chủ quan hay tác động vật chất từ mã nguồn.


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
