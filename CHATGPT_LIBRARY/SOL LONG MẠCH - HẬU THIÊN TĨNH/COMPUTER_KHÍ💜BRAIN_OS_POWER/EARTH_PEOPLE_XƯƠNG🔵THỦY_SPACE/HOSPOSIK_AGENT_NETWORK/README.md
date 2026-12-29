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
- `wss://<public-host>/v1/memory/ws?agent=sol&after=0` nhận sự kiện qua WebSocket. Client native/Python có thể gửi `Authorization: Bearer <agent token>`.
- Trình duyệt không gửi được header Authorization qua `WebSocket` thuần: dùng `POST /v1/memory/ws-ticket` với Bearer token để nhận ticket dùng một lần, hết hạn sau 30 giây; đưa ticket vào query `ticket=` của WebSocket URL. Không nhúng token dài hạn vào JavaScript công khai.
- `POST /v1/route` xếp hàng tin nhắn; `GET /v1/inbox?agent=router` nhận; `POST /v1/ack` xác nhận.

Trừ `/health`, API yêu cầu `Authorization: Bearer <local agent token>`. WebSocket chấp nhận Bearer token hoặc ticket một lần do endpoint đã xác thực cấp ra. Token sinh riêng ở `data/agent.token`; bộ nhớ SQLite trong `data/memory.sqlite`. Thư mục `data/`, `logs/` không commit.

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

HOSPOSIK có bản ghi TXT nhận diện trên Hostinger tại `gambbrazil.gambbrazil.fun`. PAC file `2708halinh-cloud/Api/proxi` trỏ mọi URL qua `160.187.171.100:29400`; đây là forward proxy, không phải origin WebSocket của HOSPOSIK. và `_hosposik.gambbrazil.gambbrazil.fun` (xem `config/domain_binding.json`). Hiện chưa có địa chỉ HTTPS/A/AAAA để định tuyến truy cập công khai vào tác nhân. DNS nội bộ ở port 15353 không thay DNS hệ thống port 53.
Bộ nhớ lưu những sự kiện mà agent thực sự gửi tới API; không tự lấy lịch sử ChatGPT. Để hoạt động liên thiết bị cần endpoint/tunnel HTTPS được xác thực, chưa cấu hình.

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
## Multi-route continuity client

Use `bin/resilient-agent.mjs` for route selection and a local durable outbox. It does not require a Cloudflare domain to exist before the local route can be tested.

Route order is explicit:
1. Local HOSPOSIK, default `http://127.0.0.1:8788`.
2. Cloudflare-managed HTTPS hostname, enabled only when `HOSPOSIK_CLOUDFLARE_URL` is set to a real, externally verified origin.
3. Optional `HOSPOSIK_BACKUP_1_URL`.
4. Optional `HOSPOSIK_BACKUP_2_URL`.

Set each route's credential in the OS secret store, using `HOSPOSIK_LOCAL_TOKEN`, `HOSPOSIK_CLOUDFLARE_TOKEN`, `HOSPOSIK_BACKUP_1_TOKEN` and `HOSPOSIK_BACKUP_2_TOKEN`. The legacy `HOSPOSIK_TOKEN` can be used as a shared secret. Do not put credentials in route JSON, Git, shell history or query strings.

```bash
node bin/resilient-agent.mjs probe
node bin/resilient-agent.mjs remember sol observation "event text"
node bin/resilient-agent.mjs history sol 0
node bin/resilient-agent.mjs outbox
node bin/resilient-agent.mjs flush
```

The outbox is append-only JSONL at `data/outbox.jsonl` by default (override with `HOSPOSIK_OUTBOX_FILE`) and is created with owner-only file permissions. It records the stable event ID before network delivery. If every health probe fails, the event stays queued and `flush` can replay the same event ID after a route returns.

**Failover boundary:** route changes are allowed before a memory write, while health checks or the idempotent agent-registration preflight fail. Once a memory POST has been attempted, a timeout, connection reset or non-success response becomes `DELIVERY_UNKNOWN`. The client will not write the same event to a second independent database automatically. Reconcile that event by its stable dedupe ID and readback first. This prevents split-brain copies when the first server may have committed but its response was lost.

This client currently provides HTTP health, append and history failover. It does not claim active WSS/SSE failover or a configured public Cloudflare origin; those require an externally verified hostname and their own readback.
