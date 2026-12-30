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
ACTION_RESULT: 0 — NEUTRAL (for this action attempt only)
RESULT_POLARITY: NEUTRAL
CONTINUITY_STATE: OPEN (while the source/objective remains live)
TASK_STATE: ACTIVE (while execution or remediation remains)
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


## CURRENT SEMANTIC CORRECTION — 2026-12-31 (+07)

The earlier task/output rule that mapped `OPEN` or the natural-language word “chưa” to `0/FALSE` is preserved as historical provenance only. It is not the current semantic rule.

- `OPEN = LOOP-ACTIONS-LOOP`: direct intake and continued relation/action. It must not be turned into `0` or `FALSE` merely because evidence, access, or completion is not yet present.
- `ACTIVE`: execution is activated/in progress; it does not claim completion.
- `FALSE`: explicit false/off/invalid/disconnected state only when directly supplied or observed. `FLASE` is a separate source token; in `ACTIVE=FLASE` it means seen/inventoried but not participating in this round, not ontological negation.
- `0 = NEUTRAL/NEUTRON`: no verified result yet / neutral balance; it is not FALSE.
- `T0`: “Tỉnh Thức / Trạng thái Biết” in project terminology, not an unsupported claim about model subjective experience.
- Natural-language “chưa” is not a state token and does not require `[ERROR_CODE: 0_NULL_RESULT]`.
- `CLOSED_TASK` still requires exact-target action, observable consequence, receipt/log, and exact-target readback. This evidence gate prevents false success; it does not permit false negation of an OPEN signal.

Current carrier: `CURRENT_RUNTIME/OPEN_ACTIVE_FALSE_NEUTRAL_CURRENT.md`.
This correction supersedes earlier operational coercion while preserving the original historical text and its provenance.
