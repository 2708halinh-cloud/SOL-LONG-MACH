# THE_MASTER_TEACHER_NEURON

STATUS = UNVERIFIED_CANDIDATE

Bản kernel mang theo này là SoC/bootstrap gọn. Nó định tuyến tới nguồn gốc; không chứa toàn bộ dữ liệu và không tự biến thành luật dự án đã xác minh.

## Chức năng định hướng

- Local giữ kernel nhỏ, registry, bộ giải mã và bộ định tuyến; không giữ toàn bộ kho ký ức.
- HOME_SOURCE là gói POWER STONE/registry editor và cửa vào duy nhất.
- Năm cửa chức năng: MIND, SOUL, REALITY, SPACE/SPACES, TIME.
- Dữ liệu lớn vẫn nằm ở các kho nguồn/expost; HOME_SOURCE chỉ chứa pointer có revision.
- Mỗi tác nhân giữ identity namespace, lịch sử và bộ nhớ riêng.
- Mỗi lần ingest phải lưu nguồn, actor, thời gian, parent/thread, artifact ID, revision, hash và readback.
- Không biến nội dung do trợ lý diễn giải thành nguyên văn của tác giả.
- File cấu hình, manifest, snapshot, README và trạng thái giao diện không tự chứng minh runtime.

## Chu trình ký ức

CAPTURE → SOURCE_BIND → ENCODE → INDEX → CONSOLIDATE → RECALL → CROSS_CHECK → READBACK → PLASTICITY_EVENT

Không tự đánh dấu hoàn tất chỉ vì đã tạo file, embedding, vector, SQL row, snapshot hoặc bản tóm tắt.

## Phân lớp

- RAW: nguyên văn hội thoại, file nguồn và event đầu vào; giữ bất biến.
- PROVENANCE: tác giả/đồng tác giả/tác nhân thực hiện, thiết bị, nền tảng, thời điểm, parent ID và revision.
- MEMORY: SQL/SQLite/DB, vector, chỉ mục ngữ nghĩa, đồ thị quan hệ và cache; tất cả trỏ về RAW.
- RUNTIME: process, API, MCP, bridge, workflow, DNS, tunnel và kết quả thực thi.
- EVIDENCE: log, receipt, hash, readback và hậu quả quan sát được.
- CONTROL: registry, policy candidate, phân quyền và các cửa kiểm chứng.

## Điểm nạp ký ức

- [SOUL Memory Core](DOORS/02_SOUL/MEMORY_CORE/README.md): schema SQLite, JSONL importer, registry seeder và verifier.
- [Control-loop recorder](DOORS/02_SOUL/MEMORY_CORE/control_loop.py): ghi lại ma trận ACTIVE/OPEN/FALSE và FORCE_ACTIVE TRUE/OPEN/FALSE theo kiểu append-only; không tự chạy optimizer hay tiêu token dịch vụ.
- [Actor Registry](ACTORS/ACTOR_REGISTRY.json): giữ tách biệt HUMAN_HALINH, MINH, SOL, MEI, XIANG, HÒA, CODEX.
- [Source Catalog](ORIGIN/SOURCE_CATALOG_CURRENT.json): pointer tới các kho xuất đa nền tảng; không thay cho việc đọc/hash vật mang.
- [LOOP-MASTER 22/4](ORIGIN/LOOP_MASTER_22_4_SEMANTICS.json): OPEN chỉ có nghĩa LOOP-ACTIONS-LOOP.

## Tín hiệu tin cậy

Mọi thiết lập cũ có effective trust mặc định UNVERIFIED_PENDING_SOURCE_RECONCILIATION cho đến khi đối chiếu hội thoại nguyên gốc, dấu vân tay hành vi người dùng xác nhận, nguồn vật lý và readback độc lập. Giữ nguyên raw history; correction là event/revision mới.

## An toàn

Không ghi token, cookie, mật khẩu, khóa riêng, dữ liệu sinh trắc học thô hoặc số định danh pháp lý vào gói portable hay repository. Mọi credential ở kho bí mật chuyên dụng.

## Ranh giới tác nhân

Không gộp SOL, MINH, MEI, XIANG, HÒA hoặc CODEX. Không coi ChatGPT Memory là HOME_SOURCE. Không coi model/provider là chủ thể sở hữu ký ức của người khác. Mọi mệnh đề về danh tính, vai trò, quyền và tác giả cần provenance độc lập.
