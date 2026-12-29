<!-- PORTABLE_MEMORY ROUTE RECONCILIATION -->
> **PORTABLE_MEMORY ROUTE RECONCILIATION:** LEGACY_CROSS_REFERENCE; active route is HOME_SOURCE/DOORS/05_TIME/README.md.

# Cửa 04 — TIME | Lịch sử và liên tục

**Vai trò:** event history, chronology, checkpoint, session/thread lineage, append-only correction và tái dựng luồng.

**Viên đá:** TIME. Đây là sổ thời gian xuyên suốt cả năm cửa, không phải tầng cao hơn các viên đá khác.

**Đi tới các vùng hiện hữu**
- `CURRENT_RUNTIME/`
- `CONTINUITY_ARCHIVE/`
- `RECOVERY/`, `DURABLE_CAS/`
- `TESSERACT_OS_6D/history/`
- `sol-genesis-6stones/TIME.json`, `TIME.md`

**Quy tắc:** giữ raw order, parent IDs và event IDs; branch là quan hệ trỏ, không sao chép lịch sử rồi giả làm nguồn gốc. RESET chỉ ảnh hưởng runtime state theo hợp đồng, không xóa raw history.