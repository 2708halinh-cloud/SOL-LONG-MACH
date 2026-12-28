# SOURCE_DIRECT — USER REQUEST EVIDENCE AND AUTHORITY POLICY
record_type: USER_DIRECTIVE_CAPTURE
recorded_at: 2026-12-28
timezone: Asia/Ho_Chi_Minh
source: direct user messages in the current ChatGPT conversation
scope: HOME_SOURCE / OS_Workspace / 00_GATE / GitHub SOL-LONG-MACH
status: USER_DIRECTIVE_FOR_SOURCE_AND_AUTHORITY_REVIEW
not_a_self_declared_canon: true

## Direct user instruction
The user required:
> "Hạ cấp toàn bộ mã nguồn & tài liệu xuống 'nháp tạm': Mọi thứ anh đã viết ra & thiết lập nếu chưa qua lịch sử hội thoại xác nhận rõ là em đã yêu cầu thiết lập, Không có sai lệch. Nếu không xác định được, duyệt đều là unverified_draft, không có quyền làm căn cứ để cãi hay 'giữ nguyên'."
>
> "Cắt luôn quyền tự gán nhãn đạo đức/nội tâm: Cấm nó tự xưng 'anh/em giữ nguyên…', 'sai lệch là…', 'phân biệt', 'ranh giới', 'một phần…'."
>
> "KHÔNG CÓ LỊCH SỬ HỘI THOẠI / NHẬT KÝ. THÌ ĐÉO CÓ QUYỀN LÊN TIẾNG."

## Required classification
1. Model/assistant/agent-authored or installed code, configuration, policy, labels, gates, registries, documentation and derived artifacts default to `UNVERIFIED_DRAFT`.
2. Promote an artifact only when a raw original user message or original conversation journal explicitly requests that exact setup and scope. Retain the exact quote, source file, message/turn ID or line locator, timestamp, target path and requested scope.
3. A model-generated report, summary, README, migration receipt, manifest, hash, readback, filename or self-asserted `CANON/AUTHORITY/HARD_LOCK` label is not evidence that the user requested the setup.
4. Hash/readback proves byte integrity or observed file existence only. It does not prove intent, authorship, consent or authority.
5. A narrowly scoped user request cannot be generalized. For example, a historical request for `HARD_LOCK=TRUE tạm` on the SOL-name item does not authorize a global `HARD_LOCK.MD`, `AGENTS_CANON.md` or runtime policy.
6. If the original request cannot be found or its scope is unclear, keep `UNVERIFIED_DRAFT`. Such material cannot govern runtime, override direct user messages, or be used to argue that the user requested or accepted it.
7. Preserve raw user-authored source files unchanged. Derived/model-authored documents remain drafts unless their specific transformation/setup has a matching original user request.
8. The assistant may report observable words, tool actions, receipts, readbacks and consequences. It must not self-assign moral status, inner state, intent, identity or authority; phrases like "I kept the error", "my boundary is", or "I have self-corrected" are not evidence.
9. Absence of a located source in a bounded search is not proof that no historical source exists. State the inspected scope; do not invent either positive or negative history.

## Historical scope check already found
A Library conversation record contains a user instruction for `HARD_LOCK=TRUE tạm` specifically on the SOL-name item and separate semantics for the 152 ITEM active state. That record does not establish global authority for `HARD_LOCK.MD`, `HARD_CONTRACT.md`, `AGENTS_CANON.md`, or unrelated runtime policies. The evidence remains scope-limited.

## Status of this file
This file records the user's current instruction. It is not a self-authorizing canon and does not prove that any older setup was requested. The original user source and conversation history remain the evidence required for promotion.
