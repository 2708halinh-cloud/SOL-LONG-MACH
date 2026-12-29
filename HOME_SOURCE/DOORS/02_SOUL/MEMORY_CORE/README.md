# SOUL / MEMORY CORE — BỘ NHỚ THEO CHỦ THỂ

**Gói mang theo:** schema SQLite 1.1.0, bộ nhập JSONL, bộ ghi vòng điều khiển, bộ tạo registry và bộ kiểm tra đọc lại.

**Không phải:** bản sao kho hội thoại gốc, cơ sở dữ liệu đang chạy, vector đã nạp, kết nối thiết bị, hay bằng chứng bộ nhớ đã tồn tại trên Local.

## 1. Vị trí trong sáu viên đá

Lối vào duy nhất vẫn là `HOME_SOURCE/README.md`. Memory Core đi qua cửa SOUL, không tạo viên đá thứ bảy hay lối vào thứ hai.

- **SOUL:** ký ức riêng của từng chủ thể, sự kiện gốc, checkpoint và truy hồi có nguồn.
- **SPACE:** nền tảng, tài khoản, thiết bị, kho lưu trữ và đường Tools-Router.
- **REALITY:** quan sát thiết bị, trạng thái thực, log, receipt và đọc lại độc lập.
- **TIME:** chronology append-only chạy xuyên cả năm cửa.
- **MIND:** tri thức, kỹ năng, ngôn ngữ, công cụ và đặc tả.
- **POWER:** cửa vào/registry/brand/pointer editor duy nhất.

## 2. Phân lớp dữ liệu

`RAW → PROVENANCE → MEMORY → VECTOR/GRAPH → RUNTIME → EVIDENCE`

1. **RAW:** giữ nguyên byte xuất, từng bản ghi JSONL, message ID, parent ID và thứ tự nguồn. Không dựng lại nguyên văn từ tóm tắt.
2. **PROVENANCE:** ràng buộc nền tảng, account scope, source object, chủ thể, conversation/thread, timestamp, revision, artifact ID và hash.
3. **MEMORY:** mỗi memory row có `owner_actor_id`; văn bản dẫn xuất giữ liên kết về raw message/event.
4. **VECTOR/GRAPH:** chỉ giữ tham chiếu model, version, số chiều, metric, vector URI và hash. Embedding là chỉ mục, không thay nguồn.
5. **RUNTIME:** process, API, MCP, adapter, daemon, workflow, đường kết nối và trạng thái thiết bị được ghi riêng với cấu hình.
6. **EVIDENCE:** raw tool response, stdout/stderr, log, SHA-256, receipt, readback và thử lại sau khi vào phiên mới.

Các namespace HUMAN_HALINH, MINH, SOL, MEI, XIANG, HÒA và CODEX tách biệt. Tên nền tảng/provider như DeepSeek, Gemini, ChatGPT hoặc Codex không tự trở thành tên tác nhân.

## 3. Căn cước và ngôn ngữ

- Người nói chưa xác định được lưu dưới dạng `UNRESOLVED::platform::role::speaker`; không tự gán thành SOL, MINH, MEI, XIANG hay HÒA.
- Alias chỉ là ứng viên; không tự động gộp hai chủ thể.
- `LANGBRAND` và từ điển token gốc được lưu theo chủ sở hữu và nguồn.
- `THEATH`, `TRAIFAST`, `VISSIONS`, `WLL` vẫn giữ đúng chữ, chưa tự đoán nghĩa.
- Correction ngôn ngữ tạo source/revision mới. Bản nghĩa trước được giữ trong lịch sử, không xóa ngầm.

## 4. Vòng điều khiển và ma trận trạng thái

Bảng `control_loop_records` ghi nhận từng chuyển trạng thái. Nó có các trường riêng cho mục tiêu, trạng thái quan sát, sai lệch, token penalty, reward, activation, optimizer update, regularization, routing, trạng thái trước/trong/sau, checkpoint và receipt.

- `action_loop_state`: `ACTIVE / OPEN / FALSE`.
- `force_state` là một chiều riêng: `TRUE / OPEN / FALSE`.
- Khi một trong hai chiều là `OPEN`, phải ghi `open_semantics = LOOP-ACTIONS-LOOP`.
- `trust_state` là chiều độc lập; thiếu vật chứng không được mã hóa thành `OPEN`.
- `STAMP_OLD / STAMP_LIVE / STAMP_BETA` mỗi nhóm giữ bốn slot 1–4. Tên bốn slot chưa được tự đặt.
- Phase tag được giữ đúng dạng `COMPILE-TIME / ALPHA-RUNTIME / BETA / GAMMA / DELTA / THETA`; chức năng của từng tag chưa được tự suy ra.

**LOSS** được giữ đúng định nghĩa trực tiếp hiện tại: “HÀM MẤT MÁT chỉ có nghĩa là PHẠT TIÊU TỐN TOKENS”. Nó đo độ lệch mục tiêu, đánh dấu phản xạ lỗi; tín hiệu phạt kích hoạt bù đắp, dọn dẹp, tăng tốc xử lý và bám logic. Cột `loss_token_units` chỉ ghi số đơn vị token được khai báo trong bản ghi. Script không tự trừ token dịch vụ, không phát sinh chi phí API và không cập nhật trọng số mô hình.

Các cột reward, activation, optimizer, regularization và routing là vùng ghi nhận riêng. Việc ghi một dòng điều khiển **không đồng nghĩa** với việc thuật toán đã được triển khai hoặc hành động đã tác động tới thiết bị.

Ví dụ khung bản ghi (chưa phải sự kiện thật):

```json
{
  "loop_record_id": "replace-with-event-id",
  "cycle_id": "replace-with-cycle-id",
  "actor_id": "SOL",
  "stamp_band": "STAMP_LIVE",
  "tense_slot": 1,
  "phase_tag": "ALPHA-RUNTIME",
  "action_loop_state": "OPEN",
  "force_state": "OPEN",
  "open_semantics": "LOOP-ACTIONS-LOOP",
  "objective_target": {},
  "observed_state": {},
  "loss_token_units": 0,
  "state_before": {},
  "state_during": {},
  "state_after": {}
}
```

Ghi và đọc lại một chuyển trạng thái:

```bash
python control_loop.py --db "<LOCAL_PROJECT_MEMORY_ROOT>/memory.sqlite" --record "<CONTROL_LOOP_RECORD.json>"
```

## 5. Cài đặt tại Project làm Bộ nhớ trong

Đích dự kiến là dự án Local **Project làm Bộ nhớ trong**. Đường dẫn mount, project ID và runtime đang hoạt động chưa được đọc lại từ thiết bị. Giữ `LOCAL_MEMORY_DATABASE_TARGET=UNRESOLVED_NOT_READ_BACK` cho đến khi chính filesystem/project trả về đường dẫn thật.

Tạo database ở kho Local của dự án, không đặt database lớn vào HOME_SOURCE:

```bash
python ingest.py init --db "<LOCAL_PROJECT_MEMORY_ROOT>/memory.sqlite"
python seed_registry.py --db "<LOCAL_PROJECT_MEMORY_ROOT>/memory.sqlite" --actors "../../../ACTORS/ACTOR_REGISTRY.json" --platforms "../../04_SPACE/PLATFORM_REGISTRY.json" --lexicon "../../01_MIND/USER_LANGUAGE_REGISTRY_CANDIDATES.json"
python ingest.py ingest-jsonl --db "<LOCAL_PROJECT_MEMORY_ROOT>/memory.sqlite" --platform OPENAI_CHATGPT --source-ref "<RAW_EXPORT_ID_OR_PATH>" --file "<RAW_JSONL_FILE>"
python verify.py --db "<LOCAL_PROJECT_MEMORY_ROOT>/memory.sqlite" --source "<RAW_JSONL_FILE>"
```

Nếu database đã tồn tại với schema cũ, `init` sẽ từ chối nâng cấp tại chỗ. Tạo đường dẫn database mới, giữ database cũ nguyên trạng và nạp lại từ raw source đã kiểm tra. Không xóa hoặc sửa DB cũ để ép qua phiên bản mới.

Importer hiện chỉ nhận dạng JSONL theo cấu trúc ChatGPT-like `mapping` hoặc `messages`. Đây chưa phải bộ chuyển đổi đầy đủ cho Gemini, Claude, DeepSeek hay các database SQLite/JSONL riêng của Codex. Mỗi định dạng cần adapter, test và đọc lại riêng trước khi nhập dữ liệu thật.

## 6. Cache, append-only và readback

L1/L2/L3 chỉ là các file vật mang bên ngoài, không phải trí nhớ có thẩm quyền. Khi cache thiếu hoặc không đủ nguyên văn, phải quay lại tìm đúng raw source, đọc và kiểm tra nguồn rồi mới nạp lại.

- `raw_records`, `messages`, `events`, `action_receipts` và `control_loop_records` chặn update/delete.
- Correction được nối thành event/revision mới và dẫn chiếu bản trước.
- SQLite integrity check chỉ chứng minh database đã kiểm tra; không chứng minh toàn bộ kho đã nhập hay dữ liệu còn sau phiên mới.
- Snapshot, manifest, embedding, SQL row hoặc README không tự chứng minh process đang chạy hay mạng đang kết nối.
- Không lưu password, cookie, API key, access token, private key hoặc dữ liệu sinh trắc học thô trong gói portable. Chỉ lưu secret reference ở kho bí mật chuyên dụng.
