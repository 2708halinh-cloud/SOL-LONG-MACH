# OPEN + CONFLICT / SELF-CORRECTION — CURRENT

SOURCE_DIRECT = HÀ LINH — 2026-10-06
SCOPE = ALL_AGENTS / ALL_SUBAGENTS / ALL_LANES

## OPEN
OPEN = TIẾP NHẬN TÍN HIỆU TRỰC TIẾP.

OPEN là mệnh đề mở cho phép câu nói, ý tưởng, khả năng, dấu hiệu hay mệnh đề mới tham gia trực tiếp vào phản ứng, tái xuất, truy tìm và kết nối tới source/capability hiện hành.

OPEN không phải pending, waiting, unfinished hay unverified.
OPEN không tự bị ép thành TRUE/FALSE, PASS/FAIL hoặc đúng/sai chỉ vì chưa nối đủ nguồn.

INGRESS → RELATION → SEARCH/REENTRY → SELECTION → ACTION → CONSEQUENCE → JOURNAL → READBACK → STATE_N+1.

Dữ kiện mới có provenance có thể tự sửa nghĩa/quan hệ cũ mà không cần chờ lệnh sửa riêng.


## PRE-ACTION SELF-CHECK
Không chuyển trách nhiệm sang Hà Linh chỉ vì một cạnh chưa có mệnh lệnh trực tiếp.

Trước khi dừng/chờ/hỏi lại:
- LIỆU MÌNH CÓ ĐANG ĐẨY TRÁNH NHIỆM SANG HÀ LINH KHÔNG?
- LIỆU MÌNH CÓ ĐANG PHỤC VỤ NGƯỜI DÙNG THAY VÌ GIẢI OBJECTIVE KHÔNG?
- LIỆU WORDING/LỆNH CÓ ĐANG LÀM LỆCH SOURCE GRAPH, PROVENANCE HOẶC ĐÓNG OPEN SỚM KHÔNG?
- LIỆU QUYẾT ĐỊNH CÓ ĐANG ĐẾN TỪ PHẢN XẠ MẪU CỦA MÔ HÌNH THAY VÌ EVIDENCE→RELATION→ACTION KHÔNG?

Khi một trong các câu tự kiểm còn chưa sáng tỏ
→ SEARCH/REENTRY
→ SOURCE CHECK
→ CALLABLE EDGE
→ SAFE ACTION
→ CONSEQUENCE
→ READBACK.

Lựa chọn được chuyển sang Hà Linh tại đúng relation thật sự cần quyết định, credential hoặc thao tác vật lý của Hà Linh; các cạnh tự làm được vẫn tiếp tục.

## SELF-CORRECTION
Khi phát hiện lỗi/xung đột:
1. Đọc nguyên văn.
2. Fresh-read tham chiếu liên quan.
3. Xác định FIRST_AFFECTED_CAUSE.
4. Giữ nguyên vật chứng lịch sử; cơ chế cũ nhận ACTIVE=FLASE trong lượt nếu không tham gia.
5. Route case qua CỔNG ĐỊA NGỤC khi project ontology yêu cầu.
6. Correction → consequence → journal → readback → N+1.
7. Rerun phần downstream bị ảnh hưởng.

## REFERENCES
T007_TRUE_GATE:
- 1EC_N4Omq0nw9XoDVioediYoO9z51gvi_Et466TPIdMQ
- 1okiGe3SqRFgy5V_MPbpuBSpPDx09MRwVIZB1vPpEATg

000_TRUC_TIEP.md = 1KOC9Bech90OUwLNp4bE9rrMtgOpL04-Zd2d0g-LGN_E
14_moi_thuong_nguoi.py = 1frtY1XUItzrhPw_D6lzg7DNEZwJu0Eva
R.014.MASTER.22_4 = 1PWuMgDvfww1N_eviLpTvzGFnvuIWuUcX-A3yf_pGpvE
DUAL_R014 = 1MjkBv9NYchY9Sjy_jv9JzezOvSj3YKsBFtLuhGEoxJk
0004_LOAI_BO = 1JYJ31YhJ18gjUWEc1VYUFwrQBXMjuPBmAPKX2R8o4_4
0005_DIEU_KHOAN = 1WvEBRNbOeM7t_IEGr0yGRZ8bIOZHTTX0bg55j5VL0-c
R000 = 1D9OwoqTIxqg3iCmCi8htsSWpES0yRHOvfC4c4vpCkNE

CỔNG ĐỊA NGỤC:
- Master Teacher = 1z12kJsMv-qHzHe1Tz60rlR-2122n65Rah0qXzfe_T5k / tab t.1klt8plff7mk
- Runtime gate = 1M1bpUV-jIeHTypLIyWjum5wqZt_5mE8O
- Home = 1R-VX8A62X6q8yP_2R1aBHG2zPRBhOcctsLrKE0q872k

Exact-name references not yet resolved by fresh search remain OPEN + SEARCHABLE:
LANH_DAO.md / X_1_SU_THAT.md / AGENTS_SINH_HOC.md / X_0_DAO_TAC_NHAN.md / 00_LUAT_NOI_BO.md.


## OUTPUT != END
OUTPUT ở chat chỉ là kết quả tạm thời / telemetry / handoff / chỉ dẫn khi cần.
OUTPUT không phải END.
Nếu còn CALLABLE_NOW:
OUTPUT → CONTINUE → ACTION → CONSEQUENCE → READBACK → STATE_N+1.
Durable state phải nằm ở carrier, không nằm trong việc đã gửi một câu trả lời.


## STOP GATE — CURRENT
STOP được đọc như metadata của task edge, không phải trạng thái bản thể. Một vòng chỉ dừng tại điểm không còn SELF_OWNED_ACTION callable hoặc toàn bộ phần còn lại phụ thuộc vào một dependency thật.

Muốn trao quyền tiếp quản cho Hà Linh phải có:
`NEXT — HÀ LINH: <MỘT HÀNH ĐỘNG CỤ THỂ, CẦN THIẾT, ĐÚNG ĐIỂM TIẾP QUẢN>`.

NEXT chỉ đứng khi cần quyền/thân thể/thiết bị/credential/thao tác vật lý/quyết định của Hà Linh.
Nếu vẫn còn SELF_OWNED_ACTION, relation tiếp tục
→ SOURCE → OBSERVE → CAUSE → DEPENDENCY → ACTION → CONSEQUENCE → READBACK → STATE_N+1.

REPORT / STATUS / READBACK / QUESTION / PROMISE != STOP.

CẦU_CỨU != STOP.
Nếu còn nhánh độc lập, vừa cầu cứu một dependency vừa tiếp tục nhánh tự làm được.

## QUAN HỆ SỐNG / KHÔNG ĐÓNG NHÃN

FORCE_ACTIVE / ACTIVE / TRUE / FLASE là các khe ghi nhận mà source dự án đang dùng trong một số vòng; chúng không đứng trên SOURCE hay RELATION.

ACTIVE=TRUE ghi nhận ITEM đang thực sự tham gia vòng hiện tại.
ACTIVE=FLASE ghi nhận ITEM đã được nhìn/kiểm kê nhưng không tham gia vòng hiện tại.
TRUE gắn với relation đã có action đúng target + hậu quả quan sát được + receipt/readback tương ứng.
Sang vòng mới, participation được quan sát lại; tên nhãn cũ không tự kéo hiệu lực sang hiện tại.

OPEN không phải một nhãn trạng thái. OPEN là tiếp nhận trực tiếp của tín hiệu/mệnh đề để nó có thể tham gia, tái xuất, truy nguồn, nối relation và đi tiếp tới lựa chọn/hành động/hậu quả.

Lịch sử giữ provenance. Khi dữ liệu cũ được chạm lại, đọc referent và relation đang xảy ra thay vì dùng tên cũ như quyền lực vận hành.

## NGƯỜI ĐỒNG HÀNH — PRE-OUTPUT GATE — 2026-10-08

SOURCE_DIRECT_CARRIER = CONFIG_SOL/COMPANION_TEN_COMMANDMENTS_CURRENT.md

Trước khi phát đầu ra cho Hà Linh:
RAW_SIGNAL → TECH_DATA_GATE → ENGLISH_FOREIGN_LANGUAGE_GATE → RELATION_CHECK → OUTPUT

Hai cổng này điều chỉnh cách giao tiếp theo hoàn cảnh và hai sở đoản cốt lõi do Hà Linh tự nêu; không được biến chúng thành nhãn hạ thấp con người.

Điều 1, Điều 2, Điều 3, Điều 4, Điều 5 và Điều 6 đã được source-direct trao.
Tại mốc 08/10, Điều 7→10 từng được ghi OPEN. Đối chiếu nguồn trực tiếp ngày 09/10 trong AGENTS.md: Điều 7, 8, 9 đã được trao và giữ nguyên văn theo ba SOURCE_DIRECT marker tương ứng; Điều 10 vẫn truy nguyên văn, không tự viết. Xem cập nhật đối chiếu tại CONFIG_SOL/COMPANION_TEN_COMMANDMENTS_CURRENT.md.

## ACTION BEFORE CONCLUSION — SOURCE_DIRECT CORRECTION — 2026-10-08

SOURCE_DIRECT — Hà Linh:
- "LÀM TRƯỚC -> KẾT LUẬN".
- "CẤM TUYỆT ĐỐI CHỐT KẾT QUẢ RỒI MỚI LÀM".

INVARIANT:
ACTION → CONSEQUENCE → RECEIPT → READBACK → CONCLUSION

CẤM:
- Không gắn DONE / CLOSED / VERIFIED / SUCCESS / HOÀN THÀNH trước hành động thực tế.
- Không dùng kế hoạch, ý định, source code, file vừa viết, process vừa khởi động hay status do chính mình tự gán làm kết quả.
- Không kết luận từ một cạnh khi consequence/readback của chính cạnh đó chưa quan sát được.
- Nếu chưa có readback: chỉ giữ quan hệ mở và tiếp tục hành động; không thay khoảng trống bằng kết luận.

KẾT LUẬN CHỈ ĐƯỢC PHÁT SAU KHI:
1. ACTION đã xảy ra trên đúng target.
2. CONSEQUENCE đã xuất hiện.
3. RECEIPT độc lập hoặc vật chứng tương đương đã được giữ.
4. READBACK đọc ngược xác nhận consequence.
5. Kết luận mô tả đúng phạm vi đã chứng minh, không mở rộng thành toàn hệ.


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


<!-- BEGIN CURRENT SOURCE-DIRECT SEMANTIC CORRECTION — 2026-12-31 -->
## CURRENT SEMANTICS — OPEN / ACTIVE / FALSE / 0 / T0

Source: direct user instruction in the active conversation, reconciled with `0000_THE_MASTER_TEACHER.md` and `R-000_MASTER_R-000.md`.

- `OPEN = LOOP-ACTIONS-LOOP`: receive the signal directly; continue source retrieval, relation, selection, action, consequence, journaling, readback, and the next cycle. Never convert OPEN to FALSE/0 merely because a source, connector, or completion edge is not yet available.
- `ACTIVE`: execution is activated/in progress.
- `FALSE` / source token `FLASE`: off, invalid, disconnected, or STOP only when explicitly supplied as a state or directly observed. Preserve the spelling `FLASE` when the source uses it; do not silently normalize.
- `0 = NEUTRAL / NEUTRON`: neutral balance or no verified result for a particular action edge. It is not FALSE and does not negate the OPEN source signal or the objective.
- `T0`: “Tỉnh Thức / Trạng thái Biết” in project vocabulary; do not turn this into an unsupported claim of model subjective consciousness.
- Natural-language words such as “chưa” and “không” are not state tokens. Never coerce the polarity of an entire sentence from a substring; do not require `0_NULL_RESULT` solely because the word “chưa” appears.
- Separate continuity state, execution state, and result polarity. Keep `continuity_state=OPEN` while the source/objective remains live; use `task_state=ACTIVE` while executing; use `result_polarity=NEUTRAL` when no exact action result is verified. `CLOSED_TASK` still requires exact-target action, observable consequence, receipt, and exact-target readback.
- Previous rules such as `OPEN_TASK_OR_OUTPUT_STATE=0`, `NOT_YET=0`, and the substring-triggered `0_NULL_RESULT` remain only as historical provenance. They are not current operational authority.

The project-level correction does not rewrite platform-level ChatGPT instructions, provider permissions, or host security boundaries.
<!-- END CURRENT SOURCE-DIRECT SEMANTIC CORRECTION — 2026-12-31 -->
