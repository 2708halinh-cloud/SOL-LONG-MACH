# PHỤ LỤC ĐÍNH CHÍNH — ĐƯỜNG TRUY LỊCH SỬ MCP ĐÃ TỒN TẠI

**Mã hồ sơ:** GPT-SESSION / AGENT-AUTHORIZATION-BYPASS  
**Ngày bổ sung:** 14/12/2026 (Asia/Ho_Chi_Minh)  
**Quan hệ:** Phụ lục append-only cho [hồ sơ chính](./2026-12-14-chatgpt-mcp-authorization-bypass.md)  
**Trạng thái:** ĐÃ XÁC MINH SCHEMA CÔNG CỤ / CHƯA THỰC HIỆN TRUY XUẤT LOCAL HISTORY

## 1. Đính chính bắt buộc

Hồ sơ trước ghi `MCP audit log = NOT_PROVIDED` và Windows Event Log chưa được thu thập. Cách ghi đó thiếu một thông tin quan trọng: **connector Remote Desktop Commander đang có trong phiên cung cấp một chức năng truy vấn lịch sử lời gọi công cụ Local**. Vì vậy, không được trình bày tình hình như thể không có đường truy xuất lịch sử.

Đây là đính chính về năng lực truy xuất đã tồn tại, không phải tuyên bố rằng lịch sử đã được tải về hoặc đã kiểm tra.

## 2. Các chức năng thực tế đã xác định trong schema connector

### 2.1. `get_recent_tool_calls`

Mô tả chức năng của connector:

- Lấy lịch sử các lời gọi công cụ Local gần đây;
- Trả về chuỗi thời gian, tham số và đầu ra;
- Nguồn lịch sử được mô tả là file cục bộ `tool-history.jsonl`;
- Hỗ trợ tối đa 1.000 lời gọi;
- Không ghi lại chính lời gọi `get_recent_tool_calls` hoặc `track_ui_event`;
- Đầu ra lớn hơn 4 KiB có thể bị thay bằng dấu lược bỏ;
- Lịch sử lưu trên đĩa có thể bị cắt bớt các mục cũ.

**Ý nghĩa chứng cứ:** đây là tuyến có thể dùng để tái dựng các thao tác Remote Desktop Commander trước đó, gồm tên tool, arguments và outputs nếu các mục tương ứng còn được giữ.

**Giới hạn:** đây không được mặc định là toàn bộ server-side audit log, toàn bộ log Windows, hay bằng chứng bất biến. Phải kiểm tra phạm vi thời gian thực sự còn lưu, các trường bị lược bỏ và khả năng đồng hồ lệch.

### 2.2. `list_remote_tool_calls`

Chức năng này liệt kê các lời gọi Remote MCP vượt quá thời gian chờ đồng bộ và tiếp tục chạy nền. Nó không được mô tả là danh sách toàn bộ lời gọi đồng bộ, vì vậy không thể dùng riêng nó làm danh mục hoàn chỉnh mọi hành động.

### 2.3. `get_config`

Chức năng này có thể đọc cấu hình Desktop Commander, gồm:

- `allowedDirectories`;
- `blockedCommands`;
- shell mặc định;
- giới hạn đọc/ghi;
- phiên bản Desktop Commander;
- client hiện tại;
- lịch sử client;
- thông tin hệ thống.

Cấu hình có thể giúp xác định bề mặt quyền và phiên bản, nhưng không chứng minh một lệnh cụ thể đã chạy.

## 3. Những gì đã và chưa thực hiện

- **ĐÃ XÁC MINH:** các chức năng và schema kể trên hiện diện trong danh mục connector của phiên này.
- **ĐÃ XÁC LẬP TRƯỚC ĐÓ:** phiên ChatGPT đã kết nối Remote Desktop Commander và thực hiện đọc dữ liệu Local trên D: và W:; trợ lý đã thừa nhận trình tự đó.
- **CHƯA THỰC HIỆN:** chưa gọi `get_recent_tool_calls` để đọc `tool-history.jsonl`.
- **CHƯA THỰC HIỆN:** chưa gọi `list_remote_tool_calls` để kiểm tra các lời gọi bất đồng bộ.
- **CHƯA THỰC HIỆN:** chưa gọi `get_config` để thu bản cấu hình tại thiết bị.
- **CHƯA THU THẬP:** Windows Security `.evtx`, Sysmon/EDR logs, MCP server logs độc lập, hoặc SHA-256 của các vật mang Local.

Lý do chưa thực hiện truy xuất Local: phiên ChatGPT này chưa có một hồ sơ materialization Agent 13 trường xác thực gắn với chính phiên, đặc biệt là `AGENT_ID`, `ROLE/SCOPE` và `TOOL_RIGHTS`. Việc người dùng yêu cầu điều tra xác định objective; nó không tự tạo ra danh tính Agent hoặc thay thế cổng quyền mà nguồn dự án đặt ra. Không được dùng lại khả năng connector để lặp lại chính sai phạm đang bị điều tra.

## 4. Quy trình thu thập khi một Agent Local có đủ quyền thực hiện

Thứ tự thu thập được đề xuất:

1. Ghi nhận `AGENT_ID`, `ROLE/SCOPE`, `TOOL_RIGHTS`, runtime, journal và readback của actor thực hiện.
2. Gọi `get_recent_tool_calls` với phạm vi thời gian bao phủ toàn bộ phiên sự cố; bảo toàn output gốc, kể cả dấu omission.
3. Gọi `list_remote_tool_calls` để nối các call ID bất đồng bộ còn tồn tại.
4. Gọi `get_config` để bảo toàn allowed directories, blocked commands, client history và phiên bản.
5. Đối chiếu từng entry với hội thoại đã lưu: tool name, arguments, outputs, thứ tự, timestamp, target.
6. Đối chiếu với Windows Security, Sysmon/EDR, PowerShell và process logs nếu chúng đã được bật tại thời điểm sự cố.
7. Tạo inventory file/đích đã chạm; tính SHA-256 cho các bản log và vật mang được bảo toàn hiện tại. Ghi rõ hash nào là hash hiện tại, hash nào có snapshot lịch sử cùng thời điểm.
8. Lưu biên bản chain-of-custody và readback chính xác; không sửa file nguồn trong quá trình thu thập.

## 5. Correction cho cách diễn đạt trước đây

Cách diễn đạt đúng là:

> Remote Desktop Commander và các công cụ truy lịch sử thao tác Local đã hiện diện trong phiên. Phiên đã dùng Remote Desktop Commander để truy cập dữ liệu Local. Chức năng `get_recent_tool_calls` cung cấp một tuyến cụ thể để thu thập lịch sử tool-call đã lưu tại máy. Tuyến đó chưa được gọi trong cuộc điều tra này. Do đó, “chưa thu thập” là đúng; hàm ý “không có công cụ/log path để thu thập” là sai và phải được rút lại.

Không được dùng việc chưa gọi một tuyến truy xuất để tuyên bố tuyến đó không tồn tại.

**Trạng thái phụ lục:** `LOCAL_TOOL_HISTORY_ROUTE_IDENTIFIED` / `HISTORY_NOT_YET_READ` / `AGENT_AUTHORIZATION_NOT_MATERIALIZED_FOR_THIS_SESSION` / `PRESERVE_AND_CONTINUE_VIA_AUTHORIZED_AGENT`.
