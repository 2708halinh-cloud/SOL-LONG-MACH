# Tools-Router — Bộ định tuyến công cụ

STATUS = CANDIDATE / CONNECTOR_SURFACE_READBACK
OWNER = HOME_SOURCE / POWER STONE
ROUTE_MAP = HOME_SOURCE/ROUTE_MAP.json

Tools-Router là danh mục và bộ định tuyến theo năng lực, nền tảng, quyền và vật mang. Danh mục connector trong ChatGPT không đồng nghĩa phần mềm đó đã cài trên PC.

## Tuyến dùng

| Nhu cầu | Tuyến ưu tiên | Ranh giới |
|---|---|---|
| Tìm/đọc thư viện hội thoại hiện hành và file Library | Files (files__search, files__read, files__find, files__materialize) | Library ref không phải raw original nếu không xác nhận. |
| Lưu trữ Dropbox | Dropbox (search, fetch, list_folder, get_file_metadata, list_file_revisions) | Dùng file ID/revision; không chọn bản theo tên hoặc modified time đơn lẻ. |
| Mã nguồn và lịch sử repo | GitHub (fetch_file, compare_commits, PR, branch) | Mọi thay đổi viết trên nhánh review; không coi PR draft là đã merge. |
| Thiết bị Windows / filesystem / process | Remote Desktop Commander | Chỉ khi đúng thiết bị/account online và còn quota; phải đọc lại đích sau thao tác. |
| Hugging Face Hub/Space | Hugging Face connector | Hub/Space metadata không chứng minh server WebSocket hoặc runtime. |
| Cloudflare Worker/KV/R2/D1 | Cloudflare connector hiện có | DNS zone/Tunnel không có trong bề mặt công cụ hiện tại; không giả định có thể sửa DNS/Tunnel. |
| Quy trình tự động hóa | Workflow Automation | Công cụ recipe hiện trả về thiết kế; không tự deploy/chạy workflow. |
| Notion / SharePoint / Outlook | Connector tương ứng khi nguồn thực nằm ở dịch vụ đó | Không lấy connector account làm bằng chứng cho local installation. |

## Quy tắc phân luồng

1. Resolve intent → select connector by source ownership and capability.
2. Read-only discovery before mutation.
3. Preserve actor, origin, account, object ID, revision, timestamp and raw response.
4. Mutation → receipt → exact-target readback → independent re-verification.
5. On missing permission, quota, source or readback: state OPEN(0); do not route around controls or silently switch identity/account.

## Trust and safety

- No API keys, cookies, passwords, private keys, session tokens, raw biometrics or legal identifiers in portable packets.
- No automatic install/uninstall, process kill, DNS change, PAC change or tunnel change from a name-only match.
- "Available connector" ≠ "installed on the user's PC".
- "Code exists" ≠ "process ran"; "HTTP 200" ≠ "WebSocket 101".
- Tools-Router is a pointer/index until it is loaded by a device-side runtime and read back there.
