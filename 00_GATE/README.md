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
