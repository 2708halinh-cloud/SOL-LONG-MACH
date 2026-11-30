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
