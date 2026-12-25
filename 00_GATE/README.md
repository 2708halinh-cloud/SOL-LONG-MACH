# 00_GATE — Internal Session Boot and Audit Boundary

The one canonical gate root for this agent is:

    HOME_SOURCE/00_GATE/HOME_SOL/sol-cu-nho/

This repository carries the versioned gate code. The active state root is bound to the user's existing HOME_SOURCE by HOME_SOURCE_DIR; it is not a second archive and it must not be guessed. The per-agent tree is HOME_<Name>/<agent_id>; for this identity it resolves to HOME_SOL/sol-cu-nho.

## One root, one state store

- bios/ is read-only. The contract, schema and SHA-256 manifest are verified before any runtime action.
- soc/ is the bootloader, runtime, tool allowlist, Audit Gate adapter, recovery preflight and spool sink.
- state/ is generated locally and is never committed to Git. It holds one active lease, one pending spool and one current last-good snapshot.
- HOSPOSIK's existing state/memory.sqlite is the only durable operational database. memory.sqlite-wal and memory.sqlite-shm are SQLite working files for that same database, not additional databases.
- runtime/ggdv_response_gate.py remains the only canonical GGDV Audit Gate implementation. soc/audit_gate.py is a loader/adapter. It refuses to create a parallel policy copy.

## Windows memory analogy (logical, not physical RAM)

| Logical layer | 00_GATE implementation | Persistence rule |
|---|---|---|
| RAM | Per-session in-memory context | Volatile; never treated as HOME_SOURCE |
| Filesystem | HOME_SOURCE and the single HOME_SOL/sol-cu-nho tree | Canonical persistent source |
| Pagefile | state/spool/pending.jsonl | Contains uncommitted events only; append + fsync, then drain after DB readback |
| WAL | state/memory.sqlite-wal | Crash recovery for the one SQLite database |
| Last-known-good | state/last_good_snapshot.json | One rolling file, atomically replaced |
| Session lock | state/lease.json | One owner/instance lease with TTL |

This emulates the roles of RAM, filesystem and pagefile. It does not allocate Windows physical RAM or change the Windows paging file.

## Every new session

Every compatible platform adapter must call the same bootloader with a new exact session_id before it routes a user request to a model:

    SESSION_START
      -> VERIFY BIOS SHA-256 + schema
      -> POST checks (HOME_SOURCE, state root, free space, SQLite integrity)
      -> recover and flush pending spool events idempotently
      -> load the one last-good snapshot and durable profile/topic state
      -> acquire/renew lease
      -> run Input Audit Gate
      -> load personalization and relevant history
      -> Active Alpha/Beta/Gamma runtime
      -> Output Audit Gate
      -> append event to spool, fsync, commit to the same SQLite WAL DB,
         read back, then compact acknowledged spool entries

A platform that does not invoke this bridge has not completed the gate. A GitHub repository cannot force unrelated SaaS accounts to call a local bootloader; each host (ChatGPT connector, Codex, Gemini or another runtime) must be explicitly wired to this API/CLI. The code must report NOT_CONNECTED instead of claiming universal enforcement.

## Upgrade and recovery

- Upgrade route: FASTBOOT_SIGNED_IMAGE only, for a target that actually exposes a supported Fastboot interface.
- Windows restore route: WINDOWS_RECOVERY_FULL_REPLACE only. Full target replacement is required; file-by-file overlay or ad-hoc copy is not an accepted restore path.
- No automatic .bak, dated archives, second database, or duplicate snapshot is created.
- backup_slots=1; the current last_good_snapshot.json is a single rolling state pointer, not an additional archive.
- The recovery gate is preflight-only. It will not flash, format, overwrite or restore a volume. An exact target, source SHA-256, verified signed manifest and explicit authorization must be supplied to the supported OS recovery tool; post-action receipt and exact-target readback are still required.
- If the snapshot or WAL fails integrity checks, the bootloader blocks and marks Windows Recovery as required. It does not invent a backup or try a direct overwrite.

## Commands

Run from the repository or from the deployed gate root:

    python soc/bootloader.py --mode preflight
    python soc/bootloader.py --mode startup --pid <host-pid> --instance-id <host-instance>
    python soc/bootloader.py --mode session --session-id <new-session-id> --pid <host-pid> --instance-id <host-instance>
    python soc/bootloader.py --mode release --pid <host-pid> --instance-id <host-instance>

The service uses HOSPOSIK_GATE_ROOT or resolves the root from HOME_SOURCE_DIR/00_GATE/HOME_SOL/sol-cu-nho. A missing HOME_SOURCE binding blocks production boot; tests may explicitly opt into the repository gate with HOSPOSIK_ALLOW_REPO_GATE=1.

## Personalization and source retrieval

At boot the BIOS verifies two pointer-only files:

- `bios/personalization_profile.json`: eight evidence-linked, idempotently seeded facts covering communication, interaction preferences, continuity wishes, language, technical patterns, project lineage, cross-session topics, and one protected private-context summary. It is not a psychological assessment. The private-context fact is tagged `sensitivity=private` and `permission_scope=context_read_on_demand`; it is redacted from default responses and the BIOS preflight endpoint.
- `bios/personalization_sources.json`: Dropbox source IDs/paths and retrieval policy. It includes the source-faithful `04_RAW_CHAT_232.jsonl` pointer and the derived readable `14_HOME_SOURCE — CHAT_BUNDLE.md` view. The 53 MB raw source is queried by conversation ID or targeted retrieval, not recopied at every startup.

The HOSPOSIK service seeds the eight profile facts into the existing single `state/memory.sqlite` using the profile fact dedupe hash. It adds one idempotent `history_import_summary` event for the 232-conversation source index; it does not copy chat bodies. Private conversation carriers remain pointer-only and are fetched only when the current task materially needs them or the user requests them.

**Important limitation:** the local SoC bootloader can verify the pointer index and profile seed, but it does not possess a Dropbox or ChatGPT account-history fetch adapter. Therefore each session reports `POINTERS_VERIFIED_FETCH_RECEIPTS_REQUIRED` and stays `DEGRADED` until a host/platform adapter fetches the required source bytes and supplies a provider-backed readback. It never claims that account history was fetched merely because the pointer exists. The ChatGPT conversation itself must use its connected Dropbox/file tools to retrieve those carriers; other platforms need their own adapter.

## Deterministic SOL genome

`soc/bootloader.py` runs `generate_ai_genome("SOL_CU_NHO", offset=2)` during startup, new-session boot and checkpoint. It uses 50-digit Decimal precision for `sqrt(2)`, fixes the squared L2 norm calculation, verifies the rounded vector remains normalized, records the bootloader SHA-256 and writes the result into the existing `last_good_snapshot.json`. This is a deterministic behavior profile, **not model weights and not a claim that the hosted LLM sampling parameters have been changed**.

## Single writer and watermarks

The Windows lease is the ownership gate for all server-side DB changes and the Python spool sink. Event rows from separate agent lanes keep their own `agent` value while sharing the one spool and one SQLite WAL store. Snapshot watermarks include memory events, profile facts, locations, sessions, registered agents and Pub/Sub messages. Every durable write that changes one of those domains advances the same rolling snapshot after readback.

The service's in-process idle cycle runs while the HOSPOSIK server remains alive: file watchers capture metadata only, standby begins after inactivity, and compaction is considered only after at least ten minutes idle and the hourly maintenance interval. This is not a daemon that can survive the host process being killed; a Windows service/task wrapper is still needed for automatic restart after host failure.

## Windows verification boundaries

The Windows workflow has two intentionally separate targets:

- `windows-hosted-compatibility` runs Node, Python, HOSPOSIK regression tests, 00_GATE unit tests and BIOS preflight on a fresh GitHub-hosted Windows VM. This confirms Windows compatibility only; it cannot see the user's drives or install anything on the user's PC.
- `windows-readonly` requires a self-hosted Windows X64 runner. It probes only whether the known `D:\\BÉ LINH - LIVING MEMORY` and `G:\\OS_Workspace` directory roots exist; it does not open or read their contents and does not mutate the target.

Neither job installs a startup daemon on the user's PC. The live machine still requires a verified local CLI receipt and an explicitly installed Windows Service/Task Scheduler wrapper before cross-reboot daemon persistence can be claimed.
