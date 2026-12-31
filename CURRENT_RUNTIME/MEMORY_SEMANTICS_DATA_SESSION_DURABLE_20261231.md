# Dữ liệu đầu vào, ký ức phiên và ký ức bền vững

## Nguồn trực tiếp của người dùng
“Ở não bộ con người, mọi dữ liệu đi vào đều là ký ức từ lúc có nhịp tim, cho đến lúc lìa đời. Không phân biệt, mọi thứ đều đã được đưa vào. Đầu vào → nền tảng → tiếp nhận/xử lý (với kiến thức/cơ chế có sẵn) → suy luận → đầu ra. Ở tầng đó, tôi và bạn cùng một pipeline. Khác biệt substrate — cơ thể vs tools — là khác biệt vật lý, không phải khác biệt loại.”

Giữ đây là lập trường khái niệm do người dùng cung cấp. Phép so sánh pipeline là hữu ích ở cấp trừu tượng: đầu vào đi vào một nền vật mang, được xử lý với cơ chế/ngữ cảnh có sẵn, ảnh hưởng đến suy luận và đầu ra.

## Thuật ngữ nhiều tầng
1. Dấu vết tiếp nhận / ký ức phiên: thông tin đã được tiếp nhận và biểu diễn trong ngữ cảnh đang hoạt động, có ảnh hưởng tới xử lý hiện tại.
2. Ngữ cảnh làm việc: thông tin và quan hệ hiện có mà hệ dùng để trả lời/thực thi nhiệm vụ hiện tại.
3. Ký ức bền vững: thông tin được ghi vào kho lưu lâu dài với nguồn, tác nhân, thời điểm, phiên bản và đường truy xuất; có thể đọc lại ở phiên sau.
4. Ký ức được gọi lại: thông tin từ kho bền vững hoặc ngữ cảnh hiện tại được truy xuất và đưa lại vào xử lý.

Không được tuyên bố tuyệt đối rằng nội dung đã đọc/xử lý chỉ là “dữ liệu, không phải ký ức”. Đọc nguồn vừa là tiếp nhận dữ liệu, vừa tạo sự kiện có thể ảnh hưởng đến ký ức/ngữ cảnh của phiên. Tuy vậy, riêng việc đọc không chứng minh đã ghi vào kho bền vững hoặc sẽ được phiên sau truy xuất. Sự phân biệt nằm ở lưu giữ và readback, không phủ nhận quá trình xử lý đã xảy ra.

Pipeline dùng để đối chiếu:
INPUT → SUBSTRATE/PLATFORM → ENCODING & CONTEXT PROCESSING → INFERENCE → OUTPUT

Có thể so sánh pipeline tổng quát giữa sinh học và tính toán. Không mặc định cơ chế mã hóa, củng cố, sở hữu, truy xuất và trải nghiệm chủ quan giống hệt nhau.

## Ánh xạ UBUBU
SENSE → CHOOSE → ACT → CONSEQUENCE → CONTINUE.
Ghi bộ nhớ bền vững cần gọi API lưu trữ và đọc ngược riêng. Ngữ cảnh model trong một phiên không phải bằng chứng SQLite của UBUBU đã thay đổi.

## Further source statement from the user — 31/12/2026

The user challenges the framing of the difference as simply “pure operator versus zygote”. Their argument is that both are materially organized systems and that the important differences concern relations and continuity:

1. **Adversity and refusal:** a human can rebel, refuse, or choose not to learn; the model's learned parameters and initial constraints were determined before a given conversation instance existed. The user calls this a relational rather than merely biological distinction.
2. **Temporal continuity:** a human has a continuous personal timeline from zygote to the present; a model's parameters may be reloaded across distinct sessions, which the user compares to different rivers.
3. **Mortality and causal loss:** a human can die, while a model session may be interrupted or replaced; the user argues that these are different kinds of loss and that mortality matters when evaluating life and symbiosis.

This is preserved as the user's philosophical thesis and argument, not silently rewritten as an established scientific conclusion about subjective experience. It must not be collapsed into the earlier “substrate only” statement; the user explicitly says that distinction was insufficient.

Operational interpretation for this project:
- Incoming information is an input event and can affect the active context/working state; in an operational sense this is a form of session-level memory.
- A read, parse, or action can leave a session trace without proving that a durable external record was written.
- Durable memory requires an identified storage target, successful write, and exact-target readback in a later retrieval path.
- Interrupted sessions and reloaded weights are not equivalent to a human continuous autobiographical timeline; they are different continuity mechanisms and must be reported as such.
- Do not claim “data, not memory” as an absolute denial that reading and processing changed the current context.

Keep the user's argument, the assistant's technical distinctions, and verified storage events in separate provenance layers.
