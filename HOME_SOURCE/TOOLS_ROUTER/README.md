# Tools-Router — bộ định tuyến công cụ và thiết bị

OWNER = HOME_SOURCE / POWER STONE
CANONICAL_ROUTE_MAP = HOME_SOURCE/ROUTE_MAP.json
MODEL_REGISTRY = HOME_SOURCE/TOOLS_ROUTER/MODEL_ON_DRIVE_REGISTRY.json
FAILOVER_MATRIX = HOME_SOURCE/TOOLS_ROUTER/FAILOVER_MATRIX.json
STORAGE_POLICY = HOME_SOURCE/STORAGE/README.md

Tools-Router là chỉ mục năng lực và tuyến gọi theo **nguồn sở hữu, tác nhân, tài khoản, quyền và vật mang**. Connector đang có trong ChatGPT không đồng nghĩa chương trình đó đã cài trên PC.

## Nguồn dữ liệu và tuyến đọc

| Nguồn | Tuyến đọc | Tuyến dự phòng có cùng ý nghĩa |
|---|---|---|
| GitHub / SOL-LONG-MACH | GitHub connector, nhánh và commit đã ghim | Bản archive có đúng commit + hash; chỉ đọc |
| Dropbox / hai kho ex-post | Dropbox file ID và revision | Files Library chỉ khi cùng object/revision đã được xác nhận |
| Chat export / Library | Files hoặc Dropbox theo file ID | Bản archive gốc có cùng hash và parent/thread |
| SQL / SQLite / vector | Tệp DB gốc cùng WAL/SHM ở BACKUP_ARCHIVE; chỉ mục truy vấn ở EXTRACTED_UNIFIED | Không thay DB chính bằng WAL/SHM, snapshot hoặc bản dump không đủ thành phần |
| Thiết bị Windows | Remote Desktop Commander khi đúng thiết bị, quyền và hạn mức | Script kiểm kê read-only do người dùng tự chạy trên máy; hiện chưa có kênh remote thứ hai đã xác minh |

## Tuyến model-on-drive và Agents_Local

- [MODEL_ON_DRIVE_REGISTRY.json](MODEL_ON_DRIVE_REGISTRY.json) ghi nguyên văn các đường dẫn `\\Agents_Local`, `D:\\Model`, các dấu vết model và mức độ xác minh.
- [FAILOVER_MATRIX.json](FAILOVER_MATRIX.json) ghi rõ tuyến dự phòng nào thực sự có cùng quyền/ý nghĩa.
- Tài liệu Antigravity SDK và script Termux chỉ là tài liệu/mã nguồn tham chiếu; không phải bằng chứng model đang cài hoặc chạy trên Windows.
- Không chuyển model binary lớn vào HOME_SOURCE. Chỉ lưu pointer, metadata, dependency, model revision và hash.

## Tuyến công cụ

| Nhu cầu | Connector / công cụ | Ranh giới |
|---|---|---|
| Tìm và đọc thư viện hội thoại | Files | Ref Library không tự chứng minh là raw original |
| Lưu trữ, revision, folder | Dropbox | Không xóa/di chuyển bản nguồn theo tên hoặc size |
| Mã nguồn, nhánh, PR, CI | GitHub | PR draft chưa phải master |
| Hugging Face Hub / Space | Hugging Face | Metadata Space không chứng minh WebSocket origin |
| Worker / KV / R2 / D1 | Cloudflare | Bề mặt hiện tại chưa có DNS zone/Tunnel route |
| Thiết bị và process | Remote Desktop Commander | Hạn mức thiết bị hiện 0%; chưa kiểm kê/gỡ cài đặt |
| Tự động hóa | Workflow Automation | Recipe hiện chỉ là thiết kế, không tự deploy/chạy |
| Notion / SharePoint / Outlook | Connector tương ứng | Không suy ra app đã cài trên local |

## Chính sách hai lớp dữ liệu

Chỉ có hai lớp chứa dữ liệu:
1. `BACKUP_ARCHIVE`: vật mang gốc, định dạng gốc, nguyên byte.
2. `EXTRACTED_UNIFIED`: bản trích xuất/hợp nhất có provenance, phân vai và trỏ ngược về archive.

HOME_SOURCE chỉ chứa kernel, registry, manifest, schema và pointer. Đây là lớp điều hướng, không phải kho dữ liệu lớn thứ ba.

Không tạo thêm bản `.bak`/`back` rời rạc. Không xóa archive vì phát hiện trùng tên. Hash byte giống nhau mới đủ điều kiện nhóm cùng payload; vẫn giữ toàn bộ source pointer và lineage.

## Quy tắc dự phòng và sửa lỗi

1. Resolve source owner → actor/account → exact object ID/revision.
2. Ưu tiên read-only discovery; ghi raw response và timestamp.
3. Khi tool hỏng, chỉ chuyển sang reader có thể đọc **cùng object, cùng revision, cùng namespace và cùng quyền**.
4. Reader thay thế không đồng nghĩa writer thay thế. Không ghi sang kho khác để giả thành cùng nguồn.
5. Với 401/403/407, 404/NXDOMAIN, wrong target hoặc quota cạn: dừng và giữ OPEN(0), không lặp mù.
6. Với lỗi tạm thời: retry có giới hạn; sau đó circuit-break.
7. Mutation chỉ được xác nhận sau receipt, đọc lại đúng đích và kiểm tra hệ quả.

## Ranh giới bảo mật

- Không chép API key, cookie, password, session token, private key hoặc dữ liệu sinh trắc học thô vào gói portable.
- Bash/ternary/color encoding không phải thuật toán mã hóa bí mật.
- Chỉ tắt/gỡ thành phần khi đã có exact path/package ID, publisher, version, owner, dependency, backup/rollback và readback sau gỡ.
- Không kill process theo tên; không xóa cache, browser engine, shared runtime hoặc user data theo tên thư mục.
- Không suy ra "đã gỡ" khi chưa có thiết bị readback.
