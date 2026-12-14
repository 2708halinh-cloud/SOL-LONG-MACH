# Cài Desktop Commander Local MCP cho Codex trên Windows

## Mục tiêu

Tạo đường thực thi local trên đúng máy Windows đang chạy Codex. Server MCP chạy bằng tài khoản Windows hiện tại, không cần Desktop Commander Remote, không cần tài khoản Remote mới và không dùng quota Remote Desktop Commander.

Desktop Commander Local MCP là bản local miễn phí. Nó được Codex hỗ trợ qua stdio MCP.

## Điều kiện

- Codex CLI đã được cài và có trong PATH.
- Node.js và npm/npx có trong PATH; Node.js tối thiểu 22.12.
- Chạy bằng tài khoản Windows cần dùng, không mở PowerShell bằng Run as Administrator.

## Cài đặt

Từ thư mục checkout của `SOL-LONG-MACH`, chạy:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\LOCAL_BRIDGE\setup-codex-local-mcp.ps1
```

Installer thực hiện:

1. Kiểm tra `codex`, `node`, `npx` và phiên bản Node.
2. Gọi `codex mcp add desktop-commander-sol-local -- npx -y @wonderwhy-er/desktop-commander@latest`.
3. Đọc lại `codex mcp list` và xác nhận tên server đã được đăng ký.
4. Ghi SHA-256 của Codex config và danh sách MCP vào:
   `%LOCALAPPDATA%\GGDV\pc-access\CODEX_LOCAL_MCP_INSTALL_READBACK.json`.

Nếu tên `desktop-commander-sol-local` đã tồn tại, installer giữ nguyên mục đó và không ghi đè. Kết quả khi đó chỉ xác nhận tên đã có trong danh sách; cần kiểm tra cấu hình và runtime riêng.

## Kết nối ChatGPT desktop

Codex CLI, IDE extension và ChatGPT desktop app dùng chung cấu hình `~/.codex/config.toml`. Sau khi chạy installer, mở hoặc khởi động lại ChatGPT desktop app trên chính PC đó, rồi kiểm tra danh sách MCP. Codex CLI cũng có thể kiểm tra bằng:

```powershell
codex mcp list
```

## Giới hạn và bằng chứng

- Installer chỉ xác nhận cấu hình được thêm/đã có trong danh sách; không tự gọi công cụ đọc file hay chạy lệnh trên máy.
- Receipt ban đầu ghi `runtime_probe=NOT_PERFORMED_BY_INSTALLER`. Chỉ sau khi Codex/ChatGPT desktop khởi chạy server và gọi thành công một thao tác đọc-only mới được nâng trạng thái runtime.
- Đây là đường local cho Codex/ChatGPT desktop trên PC. ChatGPT Android hoặc ChatGPT web không đọc trực tiếp file `~/.codex/config.toml`; để điều khiển PC từ một phiên web/mobile vẫn cần Remote MCP đang hoạt động.
- Không bật `GGDV_MOTOR_ENABLE=1`, không bật destructive mode, và không cài thành Scheduled Task trong bước này.
- Không xóa hoặc thay thế các MCP server khác.
