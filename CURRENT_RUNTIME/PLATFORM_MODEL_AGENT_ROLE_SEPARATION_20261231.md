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


## 9. Behavioral correction guard

The durable project guard for respectful interaction, source identity, no unsupported mental-state attribution, no harm metaphors, and full-objective continuity is:
`HOME_SOURCE/DOORS/01_MIND/RESPECT_REPAIR_AND_FULL_OBJECTIVE_LOOP_20261231.md`.

This link supplements the exact-source corrections above; it does not replace them or claim that all ChatGPT sessions automatically load the file.
