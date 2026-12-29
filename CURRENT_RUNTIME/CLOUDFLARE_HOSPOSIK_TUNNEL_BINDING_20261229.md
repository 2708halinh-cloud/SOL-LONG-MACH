# HOSPOSIK and Cloudflare Tunnel

## Observed network boundary

- `160.187.171.100:29400` is the HTTP forward proxy selected for every URL by `2708halinh-cloud/Api/proxi`. It is not a verified device IP or HOSPOSIK origin.
- A GitHub-hosted runner connected to the proxy TCP port. The latest HTTP CONNECT to `gambbrazil.gambbrazil.fun:443` returned `502 Bad Gateway`; an earlier observation returned `407`. Neither response is an origin WebSocket result.
- Cloudflare DNS-over-HTTPS returned NOERROR with no A, AAAA or CNAME answers for `gambbrazil.gambbrazil.fun`. TXT still says `public_endpoint=pending`.
- Origin TCP/TLS/WSS all stopped at `ENOTFOUND`. No WebSocket HTTP 101 handshake has occurred.
- The repo's domain binding declares Hostinger as the DNS provider. The connected Cloudflare tools expose Worker, D1, R2, KV and Hyperdrive operations, but no DNS-zone or Tunnel route mutations.
- The inspected Worker `datasable-04-training` is a D1-backed JSON API, not a HOSPOSIK WebSocket endpoint.
- Hugging Face account `2708h` currently lists `assistant-interaction-loop-audit` with SDK `static`; it is not a WebSocket backend.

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

## Latest probe receipt

- Workflow run: [52484957118](https://github.com/2708halinh-cloud/SOL-LONG-MACH/actions/runs/52484957118)
- Artifact: [18129620930](https://github.com/2708halinh-cloud/SOL-LONG-MACH/actions/runs/52484957118/artifacts/18129620930)
- Probe JSON SHA-256: `0fbf4cac7088f116db940f0fbe3994cac0b20132f5792f7f0318dbe29182b5a1`
