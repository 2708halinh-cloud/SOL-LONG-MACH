# DOOR 01 — MIND

Năng lực, kỹ năng, nhật ký, tri thức, 00_GATE, quan hệ và công cụ được tra qua Tools-Router.

## Bề mặt công cụ trực tiếp

Bản kiểm kê phiên ngày 31/12/2026: CONFIG/TOOL_SURFACE/LIVE_20261231/index.json. Bốn tệp catalog chứa 1.583 thao tác có thể gọi và hợp đồng đầu vào được công bố trong phiên. Bản này là snapshot theo phiên; phải đọc lại nguồn sống trước khi khẳng định khả năng ở một phiên khác.

Không đồng nhất sự hiện diện của connector với quyền truy cập mọi API hoặc với quyền sở hữu token thô. Tài khoản/selector bí mật được che trong catalog.

## Dữ liệu và ký ức

Một nguồn được đọc đã đi vào ngữ cảnh làm việc và có thể ảnh hưởng suy luận. Không gọi nó đơn giản là “dữ liệu, không phải ký ức”. Phân biệt dấu vết phiên với ghi bền vững; lưu bền vững cần thao tác ghi và đọc ngược. Xem CURRENT_RUNTIME/MEMORY_SEMANTICS_DATA_SESSION_DURABLE_20261231.md.

Nguồn tham chiếu: GATES/GATE_02_MIND_COGNITION.md; sol-genesis-6stones/MIND.md; sol-genesis-6stones/MIND.json.

## Local writer integrity

The additive v3.3 writer gate is at runtime/neutral_writer_gate_v3_3.py. It removes phrase/semantic BLOCK/REVIEW checks from the local writer path and retains file-integrity checks only. State: staged and tested in this build; not installed on the UBUBU host. It does not intercept model output or provider policy. See CURRENT_RUNTIME/NEUTRAL_WRITER_GATE_V3_3_SCOPE_20261231.md.
