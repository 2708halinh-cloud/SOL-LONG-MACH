# HOSPOSIK — SOL Agent DNS / Memory / Router

Node.js >=24, SQLite WAL/FULL, DNS UDP và HTTP agent message bus.

## Local endpoints

- DNS `127.0.0.1:15353/udp`; zone `hosposik.test` (DNS thử nghiệm nội bộ).
- A `router.hosposik.test`, `memory.hosposik.test`, `agent.hosposik.test` -> 127.0.0.1.
- SRV `_agent._tcp.hosposik.test`, `_memory._tcp.hosposik.test` -> router.hosposik.test:8788.
- HTTP `127.0.0.1:8788` lắng nghe local-only.

## API

- `GET /health` trạng thái hoạt động.
- `POST /v1/agents/register` đăng ký, heartbeat tác nhân.
- `GET /v1/agents` xem trạng thái online 90 giây.
- `POST /v1/memory/events` ghi sự kiện; `GET /v1/memory/events?agent=sol&after=0` đọc lại.
- `GET /v1/memory/stream?agent=sol&after=0` nhận sự kiện mới qua SSE.
- `POST /v1/route` xếp hàng tin nhắn; `GET /v1/inbox?agent=router` nhận; `POST /v1/ack` xác nhận.

Trừ `/health`, API yêu cầu bí mật xác thực do host nạp từ kho bí mật; không ghi token vào mã nguồn, cấu hình BIOS hoặc nhật ký. Cơ sở dữ liệu duy nhất là `HOME_SOURCE/00_GATE/HOME_SOL/sol-cu-nho/state/memory.sqlite`; không dùng data/ hoặc DB thứ hai.

## Cài đặt

```bash
npm ci
npm test
npm start
```

Termux (đã có termux-services):

```bash
sh termux/install-service.sh
sv status hosposik
```

Lệnh DNS:

```bash
dig @127.0.0.1 -p 15353 router.hosposik.test A
dig @127.0.0.1 -p 15353 _agent._tcp.hosposik.test SRV
curl http://127.0.0.1:8788/health
```

Service được runit giám sát khi Termux services chạy, nhưng không tự bảo đảm khởi chạy sau Android reboot nếu không có Termux:Boot hoặc cơ chế riêng.

## Phạm vi

HOSPOSIK có bản ghi TXT nhận diện trên Hostinger tại `gambbrazil.gambbrazil.fun` và `_hosposik.gambbrazil.gambbrazil.fun` (xem `config/domain_binding.json`). Hiện chưa có địa chỉ HTTPS/A/AAAA để định tuyến truy cập công khai vào tác nhân. DNS nội bộ ở port 15353 không thay DNS hệ thống port 53.
Bộ nhớ lưu những sự kiện mà agent thực sự gửi tới API; không tự lấy lịch sử ChatGPT. Để hoạt động liên thiết bị cần endpoint/tunnel HTTPS được xác thực, chưa cấu hình.



## 00_GATE — Windows-style session boot

Before opening the HOSPOSIK database, the service runs the one Python Bootloader at:

    00_GATE/HOME_SOL/sol-cu-nho/soc/bootloader.py

The authoritative tree is:

    HOME_SOURCE/00_GATE/HOME_SOL/sol-cu-nho/
      bios/boot_contract.toml
      bios/preflight_schema.json
      bios/checksums.sha256
      soc/bootloader.py
      soc/runtime.py
      soc/tool_runner.py
      soc/spool_sink.py
      soc/audit_gate.py
      soc/recovery_gate.py
      state/   (generated locally; not versioned)

The process verifies the contract and schema hashes, validates the strict BIOS schema, checks state-root and SQLite integrity, recovers pending spool entries, loads the single last-good snapshot and renews a PID/instance lease. The same bootloader runs again for every new session ID before the session is allowed through the Input Audit Gate.

The GGDV Audit Gate is not duplicated. The adapter at 00_GATE/HOME_SOL/sol-cu-nho/soc/audit_gate.py loads the existing canonical runtime/ggdv_response_gate.py. Both Input and Output Audit Gate endpoints are exposed at POST /v1/audit/input and POST /v1/audit/output.

All memory event writes go through state/spool/pending.jsonl (append + fsync), then into the existing state/memory.sqlite WAL database, then exact event_id readback. Only acknowledged JSONL entries are compacted. RAM is an in-memory session working set; Pagefile is the pending spool; HOME_SOURCE is the persistent filesystem authority. This is a logical Windows memory model, not a change to physical Windows RAM or pagefile.sys.

Production root binding:
- Set HOME_SOURCE_DIR to the exact, read-back HOME_SOURCE directory; the service resolves HOME_SOURCE_DIR/00_GATE/HOME_SOL/sol-cu-nho.
- Or set HOSPOSIK_GATE_ROOT to that exact agent root.
- A repo-local fallback is allowed only for tests with HOSPOSIK_ALLOW_REPO_GATE=1.
- HOSPOSIK_DATA_DIR cannot point somewhere else; the service rejects a second database root.

CLI:

    node bin/agent.mjs preflight
    node bin/agent.mjs bootstrap sol --session=<new-session-id>
    node bin/agent.mjs profile sol
    node bin/agent.mjs maintenance check

Account history is not exposed to this local service by the ChatGPT platform. It reports NOT_EXPOSED_TO_LOCAL_SERVICE until a separately authorized export/history connector imports summaries with provenance. Likewise, a local HTTP endpoint cannot force unrelated SaaS accounts to invoke it; each platform/host adapter must be wired to the same bootstrap endpoint. A host that does not run the boot sequence is NOT_BOOTED, not silently treated as ready.

## Upgrade and Recovery boundary

- Upgrade uses FASTBOOT_SIGNED_IMAGE only for a device with a supported Fastboot interface and a verified signed image.
- Windows restore uses WINDOWS_RECOVERY_FULL_REPLACE only; exact target and source SHA-256 are required.
- No automatic .bak, timestamped archive or duplicate database is created. There is one last_good_snapshot.json slot.
- Recovery preflight does not perform flashing, formatting, overwriting or restoration. Actual execution belongs to the supported recovery environment and must be followed by receipt plus exact-target readback.


## Agent CLI — ghi vào bộ nhớ đang chạy

Chạy tại thư mục runtime đã cài:

```bash
node bin/agent.mjs health
node bin/agent.mjs agents
node bin/agent.mjs register sol
node bin/agent.mjs remember sol observation "Sự kiện mới của tác nhân"
node bin/agent.mjs history sol 0
node bin/agent.mjs send sol router '{"task":"heartbeat"}'
node bin/agent.mjs inbox router
node bin/agent.mjs ack router 1
```

CLI đọc token từ file local, gọi HTTP router thật và không ghi tệp giả vào chat/GitHub. Tin nhắn chưa được ACK sẽ còn trong SQLite để tác nhân nhận lại.
## Cross-platform byte and Unicode rules

The 00_GATE BIOS and SoC sources are checked byte-for-byte by SHA-256. Their repository attributes pin LF line endings on both Windows and Linux; do not re-save those release files with an editor that silently converts them. The Bootloader emits JSON receipts as UTF-8 so Vietnamese HOME_SOURCE paths remain intact on Windows consoles with legacy code pages. A Windows checkout must pass both checksum preflight and the UTF-8 receipt test before deployment.
