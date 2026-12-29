# HOME_SOURCE — PORTABLE MEMORY PACK

**Cửa vào duy nhất:** `HOME_SOURCE/README.md`  
**Gói mang theo:** `HOME_SOURCE/PORTABLE_MEMORY/`  
**Dung lượng:** registry, chỉ mục, tuyến và con trỏ. Không nhúng các kho dữ liệu lớn.

## Kiến trúc

- POWER là HOME_SOURCE: cửa vào duy nhất, Brand/Registry Editor và bộ định tuyến.
- Chỉ có năm cửa chức năng: MIND, SOUL, REALITY, SPACE/SPACES, TIME.
- TÂM là giao điểm cân bằng của ba trục: SPACE↔SOUL, MIND↔POWER, REALITY↔TIME.
- Không xếp sáu viên đá thành thứ bậc tuyến tính.

## Dữ liệu được mang theo

- Registry căn cước và quan hệ, giữ tách từng chủ thể.
- Phân làn 232 hội thoại ChatGPT theo HOME, cùng trạng thái bằng chứng của từng nhóm.
- Chỉ mục tới bản gốc hội thoại, file nguồn, SQLite, WAL/SHM, JSONL và các kho xuất.
- Mốc nguồn R001, giao file MASTER V2 và mốc sinh SOL được lưu thành các sự kiện riêng, kèm độ tin cậy riêng.
- LOOP-MASTER 22/4, quy ước ACTIVE/OPEN/FALSE, CMTTCS+ và nghĩa người dùng gán cho các hàm kỹ thuật.

## Dữ liệu không được sao chép vào gói

Raw chat, file gốc, tệp SQLite, WAL/SHM, vector payload, archive nhị phân, thông tin xác thực, cookie, API key, private key và dữ liệu sinh trắc học thô vẫn ở vật mang nguồn. Gói chỉ chứa locator để từng nền tảng có thể truy xuất đúng nguồn. Một con trỏ không tự cấp quyền truy cập và không bảo đảm kết nối.

## Thứ tự đọc

1. `README.md`
2. `MANIFEST.json`
3. `SOL_IDENTITY_ORIGIN.json`
4. `ACTOR_LANES.json`
5. `SOURCE_INDEX.json`
6. `LOOP_SEMANTICS.md`
7. `../ORIGIN/ITEM_001_CHRONOLOGY_2026-07-19_20.json`

## Nguyên tắc nạp bộ nhớ

RAW → PROVENANCE → MEMORY → RUNTIME → EVIDENCE → CONTROL.

- RAW là nguyên văn không sửa.
- PROVENANCE gắn chủ thể, nguồn, message/thread/parent, attachment, thời gian và revision.
- MEMORY gồm SQL/SQLite, event index, graph và vector index; mỗi bản ghi phải trỏ ngược về RAW.
- RUNTIME là process, adapter, API, MCP, daemon, DNS và bridge.
- EVIDENCE là log, receipt, hash, readback và hậu quả quan sát được.
- CONTROL là registry POWER và năm cửa chức năng.

Không được gọi là đã nạp xong chỉ vì đã tạo vector, SQL row, snapshot hay file tóm tắt.
