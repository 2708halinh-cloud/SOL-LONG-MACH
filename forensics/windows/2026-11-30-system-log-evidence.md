# Windows system-log evidence — 2026-11-30

## Collection provenance
- Collection time: 2026-11-30, approximately 22:00 ICT.
- Collection host returned by `hostname`: `Super-AI-Flatform`.
- Device ID used by the authorized Desktop Commander connection: `7cb05fd3-3ad7-4f66-9ee2-a75020fa0621`.
- OS readback: Windows 11 Pro Insider Preview, build/version `10.0.26220`.
- Last boot readback: `2026-11-28 18:25:25` (device local time).
- Method: read-only PowerShell queries using `Get-WinEvent`, `Get-WinEvent -ListLog`, and live WSL enumeration. No event log was cleared, modified, or exported to a local file during this collection.
- Time zone in event timestamps: `+07:00` (ICT).

## Newly observed event evidence

### System log
- Inventory snapshot: 26,988 records; log enabled; last write shown as 2026-11-30 21:58:33.
- 2026-11-30 03:51:05.793 +07:00 — Event ID 26, provider `Application Popup`: Windows reported “Virtual Memory Minimum Too Low” and said it was increasing the paging-file size. This is direct evidence of a virtual-memory pressure warning at that time.
- 2026-11-30 17:56:10.149 +07:00 — provider `googledrivefs32452`, Event ID 1: Google Drive filesystem driver logged mount activity for volume GUID `{042dcf0d-1a8f-3c45-87b7-1a3469d2a54b}`, including mount point `G:`, creation of a device link, and successful mounting.
- 2026-11-30 17:56:10.149 +07:00 — same provider/event: driver logged “Skipping entry with non-matching mount point: \\DosDevices\\W:”. This is a driver log statement; it does not by itself establish deletion, data loss, or the reason W: was skipped.
- 2026-11-30 17:56:10.150 +07:00 — same provider/event: driver logged a created link for `I:` and returned actual mount point `I`.
- 2026-11-30 17:56:14.639–17:56:14.640 +07:00 — same provider/event: additional mount activity for the same volume GUID, including `H:` and `J:`; driver logged successful mounting.
- 2026-11-30 21:58:02.250 +07:00 — Event ID 15, provider `Microsoft-Windows-Kernel-General`: COMPONENTS hive reorganized from 65,171,456 to 62,816,256 bytes.
- 2026-11-30 21:58:02.531 +07:00 — Event ID 15, same provider: schema.dat hive reorganized from 10,993,664 to 10,944,512 bytes.

### Virtual disk / WSL telemetry
- The `Microsoft-Windows-VHDMP-Operational` log inventory showed 1,594 records and was enabled.
- Event ID 300/301 summaries repeatedly referenced `G:\\WSL\\Ubuntu\\ext4.vhdx` on 2026-11-30.
- In the displayed summaries, high-latency I/O count was 0; observed average read/write/flush latency examples ranged approximately 2–21 ms. These are sampled VHDMP telemetry summaries, not a complete disk-health test.
- Earlier live WSL readback in this investigation showed `Ubuntu` and `docker-desktop` registered and Running under WSL 2. That readback did not prove that a SOL runtime was active inside Ubuntu.

### AI Model Context Protocol event channel
- `Microsoft-Windows-AI-ModelContextProtocol/Operational` was enabled with 41 records in the inventory snapshot.
- Repeated Event ID 2 entries from 2026-11-21 through 2026-11-27 state: “The MCP surface is not enabled on this device.”
- This is the Windows AI Model Context Protocol channel's own event text. It does not establish the status of separately installed third-party MCP servers or external Desktop Commander connections.

### Other log inventory snapshot
The following enabled-channel record counts were observed in the same inventory enumeration:
- Application: 9,113
- Setup: 1,160
- System: 26,988
- Windows PowerShell (classic channel): 9,514
- Microsoft-Windows-PowerShell/Operational: 583 (earlier enumeration in this same investigation)
- Microsoft-Windows-AI-ModelContextProtocol/Operational: 41
- Microsoft-Windows-StorageManagement/Operational: 348
- Microsoft-Windows-StorageVolume/Operational: 328
- Microsoft-Windows-VHDMP-Operational: 1,594
- Microsoft-Windows-WinRM/Operational: 404
- Microsoft-Windows-WindowsUpdateClient/Operational: 421
- Microsoft-Windows-Windows Defender/Operational: 1,529
- Microsoft-Windows-WMI-Activity/Operational: 1,570
- Microsoft-Windows-TerminalServices-LocalSessionManager/Operational: 854

Counts are point-in-time channel inventory values, not counts of matching incidents.

## Access and collection gaps
- Security event log query returned an unauthorized-operation error in the earlier and current investigation attempts. Security audit event IDs such as 4688, 4663, 4656, 4660, and 1102 therefore remain unverified; lack of access is not evidence that no such events exist.
- Task Scheduler Operational was disabled in the earlier inventory; task execution history may therefore be incomplete.
- This commit contains a source-grounded, sanitized evidence extract, not raw EVTX files or a complete export of every event. Raw Windows event logs and full shell history are not included because they can contain account identifiers, local paths, and other private data.
- PSReadLine command history was separately inspected in the preceding collection. It records typed commands but does not prove that each command succeeded. Relevant command references and exact line numbers were preserved in the prior audit entry in `Aisstangt.audit.log`.

## Interpretation boundaries
- A log entry proves that the named provider recorded the stated event at the recorded time. It does not independently prove user intent, causation, or the success of a command unless the event explicitly records that outcome.
- The Google Drive filesystem entries show mount operations and a skipped W: mount-point entry; they do not prove deletion or loss of the contents of W:.
- The virtual-memory warning is direct evidence of memory pressure at 03:51:05 ICT. It does not establish which process caused the pressure.
- No Windows Security-log event history has been validated in this collection because access was denied.


## Follow-up correlation: Codex sandbox and WinRM (read-only, 2026-11-30)

### Codex sandbox service events
- Application provider: `CodexSandboxService.OpenAI.Codex`.
- 30-day event counts observed: ID 1000 = 29; ID 1001 = 10; ID 1002 = 7; ID 1003 = 58; ID 2000 = 5 (109 total).
- Event ID 1000 explicitly states: “The Codex sandbox service is running.”
- Event ID 1003 records repeated failures:
  - “unable to restore package uninstall listener: open the logged-in user's token: An attempt was made to reference a token that does not exist. (os error 1008)”
  - “skipping sandbox file cleanup because the home could not be pinned” for `G:\\OS_Workspace\\.codex`, with `NtCreateFile: The system cannot find the file specified. (os error 2)`.
- The same token error and missing-home cleanup warning recur across 2026-11-20 through 2026-11-28. Examples include 2026-11-27 15:12:32–15:12:34, 2026-11-28 02:19:39, 02:29:15–02:29:20, 06:53:29–06:53:32, and 18:25:45–18:25:49 ICT.
- At collection time the Windows service `CodexSandboxService.OpenAI.Codex` (display name `ChatGPT`) was Running, StartMode Auto, PID 7408, executable under the installed OpenAI.Codex WindowsApps package. This is a current service-state readback, not proof that all sandbox operations succeeded.

### Path readback correlated with the service error
- `G:\\OS_Workspace` exists; `G:\\OS_Workspace\\.codex` does not exist at collection time.
- `D:\\PHÒNG CHỈ HUY` exists; `D:\\PHÒNG CHỈ HUY\\.codex` does not exist at collection time.
- `D:\\PHÒNG CHỈ HUY\\.codex-beta` does exist. Its directory inventory includes `.agents`, `.sandbox`, `AGENTS.md`, `config.toml`, `workspace.json`, `workspacememory.md`, `sessions`, `sqlite`, `plugins`, and other application data. Contents of secrets/auth files were not read.
- `D:\\Agents\\AGENTS.md` exists (121,509 bytes; last write 2026-11-20 23:16:55 +07:00).
- `G:\\OS_Workspace\\AGENTS.md` and `G:\\OS_Workspace\\Tools` do not exist at collection time.
- These are exact current path-existence results. They do not establish when or by whom any path was moved, renamed, or removed.

### WinRM / WS-Management event pattern
- `Microsoft-Windows-WinRM/Operational`: 340 events in the 14-day query; IDs 145, 254, 161, and 142 each occurred 85 times.
- The observed repeating sequence includes ID 145 (enumeration started for WSMan listener configuration), ID 161 (“The client cannot connect to the destination specified in the request”), and ID 142 (enumeration failed, error code `2150858770`), with ID 254 activity-transfer records.
- Samples on 2026-11-30 occurred around 03:32, 04:01, 04:52, and 15:57 ICT.
- This is evidence of repeated WinRM listener-enumeration connection failures in that channel. It does not prove that the separate authorized Desktop Commander transport was unavailable; that transport was live during this collection.

### PowerShell script-block query boundary
- A 14-day query of PowerShell Operational Event ID 4104 returned 345 records at query time.
- The only keyword hit returned by that query was the query command itself, recorded at 2026-11-30 22:04:24 ICT. It queried the Application log for the Codex sandbox provider.
- That self-generated record is excluded from historical activity conclusions. No prior matching 4104 excerpts for the requested archive/path/agent keywords were returned by this query.


## Follow-up: Codex lifecycle and AGENTS artifact fingerprints

### Codex lifecycle events
- Event ID 1001 payload: “The Codex sandbox service was asked to stop.”
- Event ID 1002 payload: “The Codex sandbox service has stopped.”
- Event ID 2000 payload: “Codex sandbox provisioning completed successfully.”
- Examples in the 30-day Application log include:
  - 2026-11-21 14:05:41 ICT — IDs 1001 and 1002, PID 28584.
  - 2026-11-21 23:29:54 ICT — ID 2000, PID 6568, provisioning completed successfully.
  - 2026-11-22 11:05:25 ICT — ID 1001, PID 6568.
  - 2026-11-23 18:20:57 ICT — IDs 1001 and 1002, PID 7164.
  - 2026-11-25 04:31:04 ICT — IDs 1001 and 1002, PID 7056.
  - 2026-11-27 04:03:49 ICT — ID 2000, PID 6916, provisioning completed successfully.
  - 2026-11-27 09:34:15 ICT — IDs 1001 and 1002, PID 6688.
- “Provisioning completed successfully” is the event provider's reported provisioning result; it does not negate the separate token-restore and missing-home cleanup errors.

### Current AGENTS file fingerprints (metadata and SHA-256 only)
- `D:\\PHÒNG CHỈ HUY\\.codex-beta\\AGENTS.md`: 67,990 bytes; last write 2026-11-04 08:40:16 +07:00; SHA-256 `C1761D5C5656685C705C068ABB62E4C2EAC43270134936031CFF0BAC8127498D`.
- `D:\\Agents\\AGENTS.md`: 121,509 bytes; last write 2026-11-20 23:16:55 +07:00; SHA-256 `DD1AA606C2836E296B5C04848954B4AD9CA92C939F2FA5614D785B4803CDEB9E`.
- `D:\\PHÒNG CHỈ HUY\\AGENTSS.md` (double S in the actual filename): 12,394 bytes; last write 2026-09-19 05:33:35 +07:00; SHA-256 `5DEFE78A3776B858389B9E07F9D8C209101127ED77BDAE4FB78C0280831B1475`.
- These are distinct files at distinct paths. Hashes establish the current byte fingerprints only; they do not establish the historical content or actor responsible for any prior write.


## NTFS USN Journal and audit-policy access checks
- `fsutil usn queryjournal D:` and `fsutil usn queryjournal G:` both succeeded and returned active journal metadata. Both journals reported 32.0 MB maximum size and 8.0 MB allocation delta; D: and G: had distinct journal IDs and USN ranges.
- Reading the actual journal records with `fsutil usn readjournal D: csv tail` and `fsutil usn readjournal G: csv tail` returned `Error 5: Access is denied.`
- Earlier `auditpol` reads for File System, Handle Manipulation, and Process Creation returned `0x00000522`: “A required privilege is not held by the client.”
- Therefore the existence of the D: and G: USN journals is verified, but record-level rename/delete history and the active audit-policy settings remain unverified from this non-elevated session.


## Codex home-path divergence — live environment and reparse-point readback

- Current PowerShell process environment and HKCU user environment both return:
  `CODEX_HOME=G:\\Workspace\\02_Mentoring\\Hybrid AI\\.codex`.
- The `G:\\Workspace` directory is a Windows Junction whose reparse target is `G:\\OS_Workspace`. Thus the current CODEX_HOME resolves through that junction to the corresponding subdirectory under `G:\\OS_Workspace`.
- The current CODEX_HOME target exists and contains an `AGENTS.md` (113,823 bytes; last write 2026-11-27 08:32:30 +07:00) and `config.toml` (36,193 bytes; last write 2026-11-29 14:14:59 +07:00).
- The Codex sandbox service error, however, names `G:\\OS_Workspace\\.codex` at the workspace root. That exact directory does not exist. It is not the same path as the current CODEX_HOME subdirectory.
- The older `D:\\PHÒNG CHỈ HUY\\.codex-beta\\config.toml` contains:
  - line 1 comment: `CODEX_HOME = G:\\OS_Workspace`
  - line 249: `CODEX_HOME = 'D:\\PHÒNG CHỈ HUY\\.codex'`
  - line 297: `projectlessWorkspaceRoot = 'G:\\OS_Workspace'`
  - line 334 project entry for `G:\\OS_Workspace`
- At collection time, `D:\\PHÒNG CHỈ HUY\\.codex` did not exist, while `D:\\PHÒNG CHỈ HUY\\.codex-beta` did exist. The current HKCU CODEX_HOME points to the existing G:\\Workspace subdirectory, not to the D:\\PHÒNG CHỈ HUY path in the older config file.
- This establishes a live configuration/path divergence across: (1) current HKCU/process CODEX_HOME, (2) legacy .codex-beta config values, and (3) the Codex sandbox service's logged cleanup target. It does not by itself prove which component selected each value or who changed any setting.


### Cross-check of the active CODEX_HOME config file
- The current environment-selected config file `G:\\Workspace\\02_Mentoring\\Hybrid AI\\.codex\\config.toml` (36,193 bytes; last write 2026-11-29 14:14:59 ICT) was inspected only for path-related lines.
- Its line 230 sets `CODEX_HOME = 'D:\\PHÒNG CHỈ HUY\\.codex'`, which is absent at collection time.
- Its line 278 sets `projectlessWorkspaceRoot = 'G:\\OS_Workspace'`.
- Its line 1 comment points to `G:\\OS_Workspace\\Mentoring\\Hybrid AI\\.codex`, which is absent; the existing directory is `G:\\OS_Workspace\\02_Mentoring\\Hybrid AI\\.codex`.
- Its line 300 sets `sandbox = "unelevated"`; this is recorded as a config value only, not interpreted as a cause of the service error.
- Therefore the current HKCU/process environment points to an existing CODEX_HOME directory, while the selected config's CODEX_HOME key points to a missing D: path, its comment points to a missing G: path, and the Windows sandbox service error names a different missing root-level `G:\\OS_Workspace\\.codex`.


### Exact distribution of Codex sandbox Event ID 1003 payloads (30 days)
- Total Event ID 1003 records: 58.
- 48 records: logged-in-user token could not be opened because the token did not exist (`os error 1008`).
- 8 records: sandbox cleanup skipped because `G:\\OS_Workspace\\.codex` could not be opened; path not found (`os error 2`).
- 2 records: logged-in-user token path could not be opened because the system could not find the file (`os error 2`).
- First observed Event ID 1003 in the 30-day window: 2026-11-18 16:11:22.988 +07:00.
- Last observed Event ID 1003 in the 30-day window: 2026-11-28 18:25:49.255 +07:00.


### Historical PowerShell script-block search for CODEX_HOME divergence
- A 30-day search of `Microsoft-Windows-PowerShell/Operational` Event ID 4104 returned 319 records in the query result.
- Filtering those records for `CODEX_HOME`, the missing `G:\\OS_Workspace\\.codex` path, the configured `D:\\PHÒNG CHỈ HUY\\.codex` path, `.codex-beta`, `config.toml`, `SetEnvironmentVariable`, and `setx` returned zero historical matches after excluding the current query's own event window.
- This is a bounded search of the retained 4104 script-block records, not proof that the setting was never changed. Other shells, registry APIs, application writes, unlogged sessions, and overwritten/expired events may not appear in this channel.


## Cross-check: mount-driver event versus current volume identity

- The 2026-11-30 17:50–18:05 ICT query returned 79 System events, all displayed events from provider `googledrivefs32452` in that interval. The same interval returned no events from `Microsoft-Windows-StorageVolume/Operational`, `Microsoft-Windows-StorageManagement/Operational`, or `Microsoft-Windows-StorageManagement-PartUtil/Operational`.
- Current `Win32_Volume` readback at collection time:
  - G: = NTFS, 235,760,775,168 bytes; volume DeviceID `{000000bb-9390-10be-66ee-dc0176010000}`.
  - H: = FAT32, 4,282,384,384 bytes; volume DeviceID `{f40e74a2-61c2-4158-ad81-441767aa188e}`.
  - I: = Google Drive account volume; DeviceID `{939dcf5b-eca9-11f1-a0a3-010101010000}`.
  - J: = Google Drive account volume; DeviceID `{939dcf64-eca9-11f1-a0a3-010101010000}`.
  - W: = Google Drive account volume; DeviceID `{2d519686-ec2f-11f1-a0a3-010101010000}`.
- The System log's base device GUID `{042dcf0d-1a8f-3c45-87b7-1a3469d2a54b}` is not the current G: volume DeviceID. The current G:/H: volume identities therefore do not directly match the driver event's base GUID. I:/J: current DeviceIDs do match the two volume GUIDs that the driver event logged as newly created links.
- This is a historical driver mount-table event plus a later current volume snapshot. Without the intervening mount-manager/device events or readable USN records, the precise transition between the logged G:/H: mount entries and current G:/H: volume identities remains unresolved. It must not be described as proof that W: was deleted or that G: became a Google Drive volume.


## WinRM service-state correlation
- Live `Get-Service WinRM` readback: Status = `Stopped`; StartType = `Manual`.
- Live `winrm enumerate winrm/config/listener` failed with WSMan error `0x80338012` / decimal `-2144108526`: the client cannot connect because the WinRM destination service is not running/accepting requests.
- The 14-day WinRM Operational event pattern recorded Event ID 142 with decimal error code `2150858770`, which is the unsigned representation of `0x80338012`; Event ID 161 carried the same “client cannot connect” message.
- This directly correlates the repeated listener-enumeration failures with the current stopped WinRM service state. It does not prove the exact service state at every historical event timestamp.
- A 30-day System-log search for Service Control Manager Event IDs 7036, 7040, and 7045 with WinRM/Windows Remote Management in the message returned zero records. No service transition time was recovered from that query.
- The separate Desktop Commander connection remained available during this collection; WinRM being stopped does not mean that separate transport was stopped.


## Additional control-channel search for Codex sandbox blocking
- A 30-day keyword search for `OpenAI.Codex`, `CodexSandboxService`, `codex-windows-sandbox-service`, and `G:\\OS_Workspace\\.codex` returned zero matching messages in:
  - `Microsoft-Windows-CodeIntegrity/Operational` (1,364 records queried).
  - `Microsoft-Windows-AppLocker/EXE and DLL` (33 records queried).
  - `Microsoft-Windows-AppLocker/MSI and Script` (308 records queried).
  - `Microsoft-Windows-Windows Defender/Operational` (1,529 records queried).
- This bounded message search found no matching Codex-specific block/detection record in those channels. It does not establish that no security control acted; events may be logged under other names or channels, or not retained.


### Active CODEX_HOME AGENTS fingerprint
- `G:\\Workspace\\02_Mentoring\\Hybrid AI\\.codex\\AGENTS.md`: 113,823 bytes; last write 2026-11-27 08:32:30 +07:00; SHA-256 `172842573A0BF9BD32AA0ADE220841F83C211F387B7B31FE6D8CC89C3C7CE958`.
- Its SHA-256 differs from the two other AGENTS.md files fingerprinted above under `D:\\PHÒNG CHỈ HUY\\.codex-beta` and `D:\\Agents`. These are three separate artifacts, not a single file proven to have been moved between paths.
