# HOSPOSIK and Cloudflare Tunnel

## Source-backed state

- HOSPOSIK local source uses HTTP 127.0.0.1:8788 and UDP DNS 127.0.0.1:15353. Public mode listens on 0.0.0.0 behind an HTTPS reverse proxy.
- The user-designated device endpoint is 160.187.171.100:29400. Its current process and protocol have not been confirmed from the device.
- The current DNS inventory identifies Hostinger as authoritative for gambbrazil.fun and shows TXT discovery records, not a public A/AAAA/CNAME route to HOSPOSIK.
- Connected Cloudflare tools expose Worker, D1, R2, KV and Hyperdrive operations, but no DNS-zone or Tunnel route operations.
- The Hugging Face account 2708h currently lists assistant-interaction-loop-audit with SDK static. It is a static audit site, not a WebSocket server.

## Intended path

```text
Hugging Face / browser / agent
        | WSS :443, authenticated
        v
Cloudflare public hostname + TLS
        | outbound Cloudflare Tunnel
        v
cloudflared on the same device/network as the origin
        | HTTP to verified local origin
        v
HOSPOSIK or verified service on port 29400 / 8788
```

## Route requirements

1. Identify the process listening on TCP 29400 and confirm whether it speaks HTTP or HTTPS.
2. Verify the origin from the host or network where cloudflared will run.
3. Prefer http://127.0.0.1:29400 when tunnel and origin share a host; otherwise use a private LAN address reachable from cloudflared. Do not point the tunnel Service URL at the public hostname that maps back to that tunnel.
4. Create a single Cloudflare Tunnel Published Application route for the selected hostname and origin. Use the CNAME target Cloudflare actually returns; never invent it.
5. Read back DNS, TLS certificate/hostname, tunnel health, TCP, HTTP health and authenticated WebSocket 101 from an independent client.
6. Preserve the existing Hostinger MX/SPF/DKIM/DMARC/NS records during any controlled provider migration.

## Browser authentication

- Native clients can use Authorization: Bearer HOSPOSIK_TOKEN.
- Browser clients first POST /v1/memory/ws-ticket with Bearer auth from a trusted server-side component. The returned ticket expires in 30 seconds and works once.
- Connect to wss://<hostname>/v1/memory/ws?agent=<id>&ticket=<ticket>.
- Never place the long-lived HOSPOSIK token in public HTML or browser JavaScript.

Cloudflare references:
https://developers.cloudflare.com/tunnel/get-started/
https://developers.cloudflare.com/tunnel/troubleshooting/https-origins/