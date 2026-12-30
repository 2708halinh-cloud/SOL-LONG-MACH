# SOL-LONG-MACH — 09_SYSTEMS scope

## BLOCK runtime artifact destinations

- `/mnt/data/__*` is explicitly FORBIDDEN as a write/mkdir/append/delete destination, including `/mnt/data/__.VSOL.ENV`.
- A sandbox directory is not the deployment target. Do not substitute ZIP files or sandbox download links for GitHub/authorized worktree/PC runtime actions.
- Existing HTML Project files are read-only historical sources; never silently rewrite or delete them.
- Secrets from `github.env`, `SOL.txt`, Hostinger API and related private carriers are not copied into public GitHub source, workflow logs, issues or releases.
- Use `09_SYSTEMS/02_RUNTIME_PATH_GATE/sol_path_gate.py` to verify every output path in SOL-controlled Python tools and launchers.
- Keep source, status, evidence and execution receipts distinct. A code guard does not imply host-level path denial when not integrated into the writer.
- Continue via live supported GitHub/provider tools when direct PC worktree access is not callable; read back after each change.

## Scope

This file supplements, and does not overwrite, root `AGENTS.md`. Project history remains unchanged. Do not expand `/mnt/data/__*` into arbitrary other roots without fresh source.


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


## CURRENT SEMANTIC CORRECTION — 2026-12-31 (+07)

The earlier task/output rule that mapped `OPEN` or the natural-language word “chưa” to `0/FALSE` is preserved as historical provenance only. It is not the current semantic rule.

- `OPEN = LOOP-ACTIONS-LOOP`: direct intake and continued relation/action. It must not be turned into `0` or `FALSE` merely because evidence, access, or completion is not yet present.
- `ACTIVE`: execution is activated/in progress; it does not claim completion.
- `FALSE/FLASE`: off, invalid, disconnected, or stop only when explicitly supplied as a state or directly observed. Do not infer it from missing data or from words inside a sentence.
- `0 = NEUTRAL/NEUTRON`: no verified result yet / neutral balance; it is not FALSE.
- `T0`: “Tỉnh Thức / Trạng thái Biết” in project terminology, not an unsupported claim about model subjective experience.
- Natural-language “chưa” is not a state token and does not require `[ERROR_CODE: 0_NULL_RESULT]`.
- `CLOSED_TASK` still requires exact-target action, observable consequence, receipt/log, and exact-target readback. This evidence gate prevents false success; it does not permit false negation of an OPEN signal.

Current carrier: `CURRENT_RUNTIME/OPEN_ACTIVE_FALSE_NEUTRAL_CURRENT.md`.
This correction supersedes earlier operational coercion while preserving the original historical text and its provenance.
