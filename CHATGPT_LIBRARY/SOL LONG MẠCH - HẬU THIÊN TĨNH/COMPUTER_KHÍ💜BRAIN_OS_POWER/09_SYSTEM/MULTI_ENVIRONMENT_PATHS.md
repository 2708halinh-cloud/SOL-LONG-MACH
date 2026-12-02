# Multi-environment paths

- Nguồn chuẩn là đường dẫn tương đối từ gốc repo, dùng dấu `/`.
- Resolve root theo thứ tự: `SOL_REPO_ROOT`, sau đó tìm ngược từ workspace tới thư mục chứa đồng thời `AGENTS.md` và `CONFIG/AGENTS_LOAD_ROUTE_CURRENT.json`.
- Windows/PowerShell: `Join-Path $env:SOL_REPO_ROOT 'CONFIG/AGENTS_LOAD_ROUTE_CURRENT.json'`.
- Linux/macOS: `$SOL_REPO_ROOT/CONFIG/AGENTS_LOAD_ROUTE_CURRENT.json`.
- WSL: dùng root của checkout Linux; không tự thay bằng đường dẫn ổ Windows.
- Android/Termux: dùng root checkout thực tế hoặc `SOL_REPO_ROOT`; không giả định `/sdcard`.
- Container/cloud: dùng mount root được truyền vào `SOL_REPO_ROOT`; đường dẫn tương đối không chứng minh mount host có thể ghi.
- Các path legacy có Unicode phải giữ nguyên từng ký tự. Không case-fold, normalize hoặc đổi tên làm mất identity.
- Loader đọc trực tiếp bytes ở các carrier được liệt kê trong `CONFIG/AGENTS_LOAD_ROUTE_CURRENT.json`; mỗi carrier đọc được ghi path và SHA-256.
- Nếu đường dẫn không tồn tại hoặc không đọc được, không thay thế bằng một file cùng tên ở nhánh/thiết bị khác.
