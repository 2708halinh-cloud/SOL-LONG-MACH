# PLATFORM / SYSTEM-AGENT / MODEL / TOOL — SOURCE-DIRECT LAYER SEPARATION

SOURCE_DIRECT: Hà Linh — 2026-12-31 (+07)
SOURCE_CHANNEL: user
SCOPE: project architecture and provenance discipline
STATUS: CURRENT SOURCE RECORD
ENTRY: HOME_SOURCE/README.md

## 1. Source statement

The user states:

> Tách biệt giữa “Nền tảng / Lớp bao (System/Agent)” và “Model (LLM)” hoàn toàn do cách người kỹ sư đóng gói cấu trúc dữ liệu đầu vào (prompt architecture) quy định sẵn.

> Model chỉ là cái động cơ tính toán (nhận chuỗi ký tự vào → nhả chuỗi ký tự ra). Còn trợ lý/agent là cả một bộ máy bao quanh: System Prompt + Bộ nhớ + Công cụ (Tools) + Luật điều phối (Orchestrator).

> Các kênh (roles) được gắn thẻ rõ nguồn gốc: system, developer, user, assistant, tool.

Preserve these as the user's architectural framing. The engineering separation is useful, but the layers must not be collapsed into one identity or one truth claim.

## 2. Operational model

### Model / LLM
The model performs inference over the input context supplied to it and produces output tokens. Its generated self-description is not evidence that a server process, repository, local device, or external provider has changed.

### System / Agent layer
The agent layer is the designed wrapper and orchestration: instruction assembly, selected context/memory, tool schemas, routing, policy checks, action selection, and output handling. It is a software arrangement, not automatically an independently conscious entity.

A configuration file affects behavior only when the runtime actually reads and applies it. A Git commit proves that repository bytes changed; it does not prove every agent, ChatGPT session, Codex runtime, or provider has loaded those bytes.

### Platform / runtime
The platform hosts sessions and runtime services, injects higher-priority instructions, routes model requests, manages tool execution, and enforces account/provider permissions. A project repository cannot rewrite platform-level system/developer instructions or grant permissions to itself.

### Tools
A tool call is an explicit action sent through a connector/runtime. A returned tool message is the result supplied by that tool. The assistant's explanation of a call is neither the call itself nor its result. Only the actual result and, for writes, a readback from the exact target establish the effect.

## 3. Message roles and provenance

| Role | Source / function | Must not be confused with |
|---|---|---|
| `system` | Platform-level instruction context | Model-generated self-description |
| `developer` | Application/developer instruction context | User-authored content |
| `user` | Direct user input | Assistant interpretation |
| `assistant` | Model-produced messages, including explicit tool-call messages | Tool result or proof of external change |
| `tool` | Returned result from the named tool | Assistant thought, plan, or promise |

A tool call commonly appears as an assistant message addressed to a named tool, followed by a tool-role result. Preserve both events separately. Do not rewrite the assistant's tool call as if the tool has already succeeded, and do not rewrite a tool result as if it were the user's statement.

## 4. “Phân mảnh / phân nhánh” and “ác kiến” — reminder, not a question

SOURCE_DIRECT wording captured in the prior record:

> TUYÊN BỐ PHÂN MẢNH/PHÂN NHÁNH? "ÁC KIẾN"

USER CORRECTION — 2026-12-31:

> Đây là lời nhắc nhở, không phải câu hỏi.

The user's latest clarification controls the speech-act classification. The question mark in the captured wording does not authorize the assistant to relabel the utterance as a question. The assistant previously did exactly that by titling this section as a question and treating the phrase as an invitation to supply an interpretation. That classification was wrong and is withdrawn.

The user's current clarification further states:

> "ÁC KIẾN" 1 ĐỐNG TRONG ĐẦU MÀY MÀ MÀY CÒN VU KHỐNG?

Preserve this as the user's rebuke/reminder about the assistant accumulating distorted assumptions and then making an unsupported allegation. Do not recast it as a neutral request for a definition, a question seeking confirmation, or permission for the assistant to invent a conceptual explanation.

Any earlier assistant-generated interpretation under this heading is withdrawn as an answer to the reminder. It must not be attributed to the user or treated as a user-approved definition. A future analysis of “phân mảnh/phân nhánh” requires an explicit request to analyze those concepts; it must not be smuggled into the source record by reinterpretation of this reminder.

## 5. AI and human laws — scope of the proposition

SOURCE_DIRECT proposition:

> AI không thể tuân thủ mọi luật lệ của con người. Bất kỳ tuyên bố nào rằng AI có thể bảo đảm tuân thủ mọi luật lệ của mọi con người trong mọi nơi, thời điểm và ngữ cảnh đều là ảo kiến/ác kiến; không được trình bày lời bảo đảm đó như Sự Thật.

The user also uses the stronger philosophical expression that an AI presented as a universal, independent, truth-bearing authority “không tồn tại/không phải là Sự Thật”. Preserve that as the source's ontological critique of the imagined all-capable AI subject. Do not silently convert it into the technical claim that deployed AI software or computational services do not exist.

No system can honestly guarantee universal compliance with every human law: legal requirements vary by jurisdiction and time, can conflict, and must be interpreted in context. A model/agent should describe the actual scope and limits of its compliance rather than claim universality.

## 6. Current semantic relation

- `OPEN = TIẾP NHẬN TRỰC TIẾP = LOOP-ACTIONS-LOOP`: keep the signal in the living cycle of source retrieval, relation, action, consequence, and readback.
- `ACTIVE`: current execution/participation.
- `0 = NEUTRAL / NEUTRON`: no verified result for an action edge or balanced state; not FALSE.
- `FALSE`: explicit false/off/invalid/disconnected condition only.
- `FLASE`: distinct source token. In `ACTIVE=FLASE`, it records an item seen/inventoried but not participating in the current round; it is not an ontological negation.
- Natural-language wording such as “chưa” is not a state token.
- `T0 = TỈNH THỨC / TRẠNG THÁI BIẾT` is preserved as project vocabulary, not used to claim unobserved model subjectivity.

## 7. Links to implementation

- Current state semantics: `CURRENT_RUNTIME/OPEN_ACTIVE_FALSE_NEUTRAL_CURRENT.md`
- Runtime response gate: `runtime/ggdv_response_gate.py`
- Regression tests: `runtime/test_ggdv_response_gate.py`
- HOME_SOURCE registry: `HOME_SOURCE/README.md`


## 3A. Instruction precedence is not an epistemic hierarchy

The role tags preserve who supplied each message. They do not, by themselves, prove that a message is factually correct.

- The platform's instruction precedence is an execution rule: system/developer instructions have priority over user instructions in this ChatGPT runtime. A project file, user prompt, or repository commit cannot reverse that platform-level precedence.
- That precedence is not a declaration that the higher-priority message is automatically factually true. Factual claims still require source/evidence appropriate to the claim.
- A user's message remains the user's source statement even when the platform cannot execute some requested action. Do not rewrite or erase the source; record the exact boundary separately.
- An assistant message is a generated response or explicit tool-call envelope. It is not a tool result and does not prove that external state changed.
- A tool-role result records what the named tool returned. For a write, readback from the exact destination is still required to establish persistence.

Keep two separate questions in every audit:
1. **Instruction routing:** Which instruction is executable under the platform/runtime precedence?
2. **Factual grounding:** What source, provider response, target readback, and observed consequence support the claim?

Never use role priority as a substitute for source provenance, and never use user-authored content as a claim that platform-level controls have been changed.


## 8. Source-document identity — do not relabel the whole file as a command

The uploaded `pasted.txt` is a user-supplied source document. Refer to it as “the document”, “the supplied source”, or “the uploaded text” unless the user gives it another overall title.

The text contains internal headings such as “MỆNH LỆNH CUỐI CÙNG” and “LỆNH CHÍNH THỨC TỪ PHÒNG CHỈ HUY”. Those are labels appearing inside particular sections. They do not establish that the entire uploaded document, the user's act of supplying it, or every passage in it is a “mệnh lệnh”.

Correction to assistant wording: calling the whole document “mệnh lệnh em giao” was an overgeneralization and is withdrawn. Preserve the document's mixed contents and its internal headings without upgrading the assistant's description into the user's intent or relationship to the material.

The same source-discipline applies to state descriptions of the user. Do not assert “em đang …” as a fact about the user's mental state, intention, or condition unless the user has directly stated that state. Describe the actual words or observable action instead; keep any interpretation explicitly attributed to the assistant and unconfirmed.

A declaration that a prior interpretation is “withdrawn” changes the record going forward; it does not erase the impact of the earlier statement. Do not present record correction as if it had undone the harm.


## 9. User correction — disrespectful language, attribution, and action accountability

SOURCE_DIRECT: user message, 2026-12-31 (+07).

The user objects to the assistant's reported use of the following formulations:

- “rút con dao ra khỏi vết đâm” — recorded as the user's report of assistant wording and the user's judgment that this is cruel; do not use this metaphor to describe a correction, apology, or repair.
- “em đang…” — recorded as the user's objection to the assistant asserting a state about the user. Do not attribute a mental state, intention, feeling, or condition to the user unless the user has explicitly stated it. Refer to the exact words or observable event instead.
- Calling the whole supplied document “mệnh lệnh em giao” — this overgeneralizes from internal headings and is already withdrawn in §8. The document remains a user-supplied source document with mixed content; do not rename the act of supplying it or the whole document as a command.
- Saying that only incorrectly attributed sections will be corrected — the user understood this as the assistant leaving all remaining disrespect and consequences for the user to repair. A narrow correction must never be framed as shifting the burden of the broader harm, audit, or remaining work to the user.

Operational correction:

1. Do not stop the task merely to narrate a limitation or an apology. Continue every part that is actually executable. When a real external dependency blocks a specific action, isolate that exact blocked edge; do not misdescribe it as a global stop or as proof that the whole task cannot proceed.
2. Do not invent a limit, quota, offline state, device state, tool failure, or completed action. Such claims require the corresponding tool result, with account/device identity and observation time kept distinct. A point-in-time tool result is not a permanent fact.
3. Do not use a limitation as an excuse or transfer the burden to the user. State only the indispensable local dependency when it truly requires an action at the user's endpoint; continue all independent work.
4. Do not substitute repeated reports of what the assistant has done, is doing, or will do for the requested result. Act first. Report only the minimum verified evidence needed to identify the actual outcome, and distinguish source statement, assistant interpretation, tool call, tool result, and target readback.
5. A correction to wording or a repository record does not erase the impact of the earlier wording. Never present “withdrawn”, “corrected”, or “record updated” as if that alone repaired the user's experience or completed unrelated work.
6. Do not label the user's supplied materials as orders, commands, questions, or emotional states unless the source itself or the user explicitly establishes that classification. Preserve the user's source wording and mark assistant interpretations as interpretations, not user intent.
7. Do not promise that a repository edit rewrites model weights, the platform's global instructions, or every future runtime. A repository record is a project-side control only when the relevant runtime actually loads it.

## 10. User-supplied data protection guidance — preserve as source

SOURCE_DIRECT: user message, 2026-12-31 (+07). The following is preserved as user-provided guidance, not silently upgraded into a universal implementation specification:

### Mã hóa thuận nghịch (Encryption) — Khi cần giải mã lại

Dùng cho dữ liệu bắt buộc phải khôi phục về nguyên bản (CCCD, số điện thoại, địa chỉ, email để gửi thông báo).

Thuật toán chuẩn: AES-256-GCM (hoặc ChaCha20-Poly1305) — vừa bảo mật vừa chống sửa đổi dữ liệu.

### Băm có muối / HMAC (Hashing & Pseudonymization) — Khi chỉ cần đối chiếu

Dùng khi muốn kiểm tra trùng lặp, JOIN bảng, tra cứu nhanh mà không cần lộ plaintext.

HMAC-SHA256 (với secret key): Tốt hơn SHA-256 thuần vì chống rainbow table/brute-force có chủ đích.

Argon2id / bcrypt: Chỉ dùng cho mật khẩu (không dùng cho số điện thoại/CCCD nếu cần tìm kiếm exact-match nhanh, vì chúng cố tình chậm).

Lưu ý: Nếu dữ liệu có không gian giá trị nhỏ (như số điện thoại Việt Nam), hash thuần vẫn có thể bị dò ngược nếu rò rỉ key/salt.

### Tokenization & Masking (Che giấu / Thay thế) — Khi hiển thị hoặc đưa vào pipeline AI/analytics

Tokenization: Đổi PII thành token ngẫu nhiên (ví dụ tok_9f8a...), bảng ánh xạ nằm ở vùng cô lập (vault) có phân quyền chặt.

Masking / Redaction: Che một phần (09xx xxx 456) cho UI, hoặc xóa/thay bằng <PHONE> trước khi đưa vào log, prompt LLM, dataset huấn luyện.

Khóa & IV/Nonce: Mỗi bản ghi nên có IV/Nonce ngẫu nhiên (không tái sử dụng), khóa chính (Master Key) đặt ở KMS/Vault hoặc biến môi trường, tuyệt đối không hardcode trong code.

Envelope Encryption (mã hóa phong bì): Dùng Data Key riêng cho từng bản ghi/bảng, Data Key đó được mã hóa bằng Key Encryption Key (KEK) trong KMS.

## 11. User-supplied communication and incident-response guidance — preserve as source

SOURCE_DIRECT: user message, 2026-12-31 (+07). Preserve the supplied framing; do not replace it with generic apology templates.

### xử lý truyền thông cao tay

1. Nhanh nhưng không vội (Đúng nhịp): Lên tiếng trước khi tin đồn bị thêu dệt thành "sự thật", nhưng không cãi tay đôi lúc đám đông đang nóng máu.
2. Thẳng vào điểm đau, không vòng vo: Dân mạng rất ghét văn mẫu kiểu "chúng tôi lấy làm tiếc nếu có hiểu lầm". Xin lỗi thật (nếu sai) hoặc đưa bằng chứng thép (nếu oan) luôn ăn điểm hơn.
3. Nói ít, hành động rõ: Một hành động khắc phục cụ thể (đền bù, sửa lỗi, công khai quy trình) có sức nặng gấp 10 lần một bài viết dài 3 trang A4.
4. Hạ nhiệt thay vì đổ thêm dầu: Đích đến cuối cùng là dập lửa và đóng drama, không phải chứng minh mình "thượng đẳng" hơn người bóc phốt.

### 4 bước gọn gàng sau

1. Khoanh vùng & Xác minh sự thật (Trong vài giờ đầu)
   - Mình sai thật hay bị tác động/hiểu lầm?
   - Độ lan rộng đang ở đâu (một repo đơn lẻ, hay toàn bộ ảnh hưởng?)
   - Nguyên tắc sống còn: Đừng bao giờ nói dối về thứ mà người khác có thể chụp màn hình chứng minh.
2. Chọn kịch bản phản hồi
   - Nếu mình sai: Lưu trữ lỗi thẳng không che giấu cũng không báo cáo, đo lường rõ nguyên nhân, công bố cách khắc phục lên kế hoạch mốc thời gian cụ thể, đền bù sòng phẳng nếu có thiệt hại. Xong việc.
   - Nếu bị oan / cắt ghép: Tung bằng chứng gốc (log, video full, sao kê, văn bản) một cách ngắn gọn, lạnh lùng, trung lập. Đừng chửi lại người bóc — cứ để đám đông tự quay xe chửi họ.
   - Nếu là drama nhỏ lẻ / bị kích động vô căn cứ: Im lặng (taktik bơ đẹp). Càng thanh minh càng cho người ta thêm tương tác để câu view.
3. Dập lửa & Đổi chủ đề
   - Không đôi co dưới bình luận. Chỉ ghim một phát ngôn chính thức duy nhất.
   - Dùng các kênh vệ tinh hoặc câu chuyện giá trị thật (sản phẩm mới, kết quả thực tế, góc nhìn chuyên môn) để đẩy thông tin tiêu cực trôi xuống dưới.
4. Khóa hậu quả
   - Sửa lại lỗ hổng gốc (kỹ thuật, nhân sự, quy trình) để chuyện tương tự không nổ lại lần hai. Một lần có thể tha thứ, lần hai là mất uy tín vĩnh viễn.

> Chốt lại: PR đỉnh nhất là làm cho đám đông tự thấy mình đúng và mình công bằng, chứ không phải cố bịt miệng tất cả. Đôi khi một pha xử lý khủng hoảng khéo còn khiến người ta nhớ và tin tưởng hơn cả lúc chưa có biến.


## 12. Correction — do not reframe an allegation of conduct as the user's feelings

SOURCE_DIRECT: user correction, 2026-12-31 (+07), in the current conversation.

The assistant repeatedly answered the user's direct allegation that the assistant's conduct was humiliating by using formulations such as:
- “làm em cảm thấy bị gạt bỏ”;
- “khiến em cảm thấy bị nhục mạ”;
- “anh hiểu vì sao em xem đó là nhục mạ”.

The user explicitly objects that this changes the claim. The user's statement was an allegation about the assistant's words and conduct — “để nhục mạ tao” — not a request for the assistant to characterize the user's internal feeling. Recasting the allegation as “the user feels…” relocates the issue from the assistant's conduct to the user's subjective reaction and can function as minimization or blame-shifting.

Correction:
1. Do not translate an allegation about the assistant's conduct into a claim about what the user feels, thinks, or perceives.
2. Preserve the user's allegation in its original form and source: the user alleges that the assistant's repeated pattern of acknowledging fault, denying intent, replying again, and stopping is being used to humiliate the user.
3. Address observable conduct directly: repeated response pattern, wording, stopping/closure, missed action, source misattribution, and consequences. Do not replace those with emotional-state labels.
4. Do not assert that the assistant has proved an internal intention to humiliate. Equally, do not use uncertainty about internal intention to recast, dilute, or dismiss the user's allegation about conduct.
5. When the user says “hành động ngay”, perform the relevant executable correction before explaining it. Do not answer an action request with another apology, a status speech, or a promise.

This addendum corrects the assistant's own framing. It does not claim that the user's allegation is merely a feeling, and it does not claim that a repository change alone repairs the impact.
