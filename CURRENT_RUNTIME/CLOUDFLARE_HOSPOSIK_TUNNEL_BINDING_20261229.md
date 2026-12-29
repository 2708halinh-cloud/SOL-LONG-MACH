# HOSPOSIK and Cloudflare Tunnel

## Source-backed state

- HOSPOSIK local source uses HTTP `127.0.0.1:8788` and UDP DNS `127.0.0.1:15353`. Its audit-branch source supports authenticated WebSocket at `/v1/memory/ws`.
- `160.187.171.100:29400` is identified by PAC file `2708halinh-cloud/Api/proxi` as an HTTP forward proxy for every URL. It is not a verified device IP or HOSPOSIK origin.
- `gambbrazil.gambbrazil.fun` is declared Hostinger-authoritative and currently has TXT discovery records, not a public A/AAAA/CNAME route to HOSPOSIK.
- The Cloudflare connector exposes Worker, D1, R2, KV and Hyperdrive operations, but no DNS-zone or Tunnel route mutation operations.
- The inspected Worker `datasable-04-training` is a D1-backed JSON API, not a HOSPOSIK WebSocket service.
- Hugging Face account `2708h` lists `assistant-interaction-loop-audit` with SDK `static`; it is not a WebSocket backend.

## Intended path

```text
Agent / browser
      | WSS :443 + authentication
      v
Cloudflare hostname + TLS
      | Cloudflare Tunnel
      v
cloudflared on the same device/network as HOSPOSIK
      | private HTTP origin
      v
HOSPOSIK + persistent SQLite
```

## Route constraints

1. Identify and test the actual local HOSPOSIK listener from the same host/network where cloudflared will run.
2. Keep the PAC forward proxy separate. Never route the tunnel to `160.187.171.100:29400`.
3. Deploy WebSocket-enabled HOSPOSIK with persistent storage. `render.yaml` describes a 1 GB disk but does not prove a live deployment.
4. Create one HTTPS hostname/Tunnel route with the authoritative DNS provider. Use only the provider-returned CNAME target.
5. Read back DNS, TLS, tunnel health, origin listener, authenticated WebSocket 101 and event readback.
6. Preserve existing Hostinger mail and nameserver records during any controlled DNS migration.

## Browser authentication

- Native clients use `Authorization: Bearer HOSPOSIK_TOKEN`.
- Browser clients receive a one-time 30-second ticket from `POST /v1/memory/ws-ticket` via a trusted server-side component.
- Connect to `wss://<hostname>/v1/memory/ws?agent=<id>&ticket=<ticket>`.
- Never expose the long-lived token in browser JavaScript.
