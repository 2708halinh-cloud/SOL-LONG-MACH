# HOSPOSIK DNS / agent memory router

- Service gốc: [SOL_COMPUTER/HOSPOSIK_AGENT_NETWORK](../../COMPUTER_KHÍ💜BRAIN_OS_POWER/EARTH_PEOPLE_XƯƠNG🔵THỦY_SPACE/HOSPOSIK_AGENT_NETWORK).
- Cây source thực thi: `CHATGPT_LIBRARY/SOL LONG MẠCH - HẬU THIÊN TĨNH/COMPUTER_KHÍ💜BRAIN_OS_POWER/EARTH_PEOPLE_XƯƠNG🔵THỦY_SPACE/HOSPOSIK_AGENT_NETWORK` trên `SOL-LONG-MACH/main`.
- Runtime kết nối Termux: `runit` service `hosposik`, HTTP local port `8788`, DNS UDP port `15353`.
- Bộ nhớ agent: SQLite WAL/FULL; production Termux hiện được xác nhận HTTP + SSE; WebSocket mới là mã nguồn ứng viên trong nhánh audit, chưa được nạp vào Termux runtime.
- `hosposik.test` là zone DNS local; Hostinger đã có TXT nhận diện `gambbrazil.gambbrazil.fun` và `_hosposik.gambbrazil.gambbrazil.fun`. Chưa có A/AAAA/TLS hoặc tuyến HTTP công khai tới runtime.
- Bộ nhớ ChatGPT và hội thoại không tự ghi vào SQLite; chương trình agent phải gọi API.
- Để xem bằng chứng: `CURRENT_RUNTIME/HOSPOSIK_AGENT_NETWORK_READBACK.json`.


## WebSocket deployment boundary

- Candidate endpoint: \`/v1/memory/ws?agent=<id>&after=<cursor>\`.
- Native client authentication: \`Authorization: Bearer <HOSPOSIK_TOKEN>\`; browser ticket: one use, 30-second expiry.
- Production Termux remains HTTP + SSE until the WebSocket candidate is deployed and a live \`101 Switching Protocols\` plus persisted event readback are observed.
- Do not direct clients to this WebSocket path based on source code alone.
