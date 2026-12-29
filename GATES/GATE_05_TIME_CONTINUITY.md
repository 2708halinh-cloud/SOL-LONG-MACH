# Cửa 05 — TIME | Lịch sử, chronology và tính liên tục

**Viên đá:** TIME. Cửa này giữ chuỗi thời gian append-only chạy xuyên cả năm cửa, không phải tầng cao hơn các viên đá khác. TIME đối xứng với REALITY qua trục REALITY ↔ TIME.

**Đi tới các vùng hiện hữu**
- `HOME_SOURCE/ORIGIN/` — event chronology, source catalog, ITEM lineage.
- `CURRENT_RUNTIME/`, `CONTINUITY_ARCHIVE/`, `RECOVERY/`, `DURABLE_CAS/`.
- `continuity/`, `Aisstangt.audit.log`, `ITEM_RESCUE_MAP_CURRENT.md`.
- `TESSERACT_OS_6D/history/` và `sol-genesis-6stones/TIME.json`, `TIME.md`.

**Quy tắc:** giữ raw order, message IDs, parent IDs, conversation IDs, attachment IDs, revisions và từng bản vật mang. Branch là quan hệ trỏ, không sao chép lịch sử rồi giả làm nguồn gốc. Snapshot, WAL/SHM và file state phải được xử lý theo đúng nhóm cùng vật mang; không suy toàn vẹn chỉ từ snapshot riêng lẻ.
