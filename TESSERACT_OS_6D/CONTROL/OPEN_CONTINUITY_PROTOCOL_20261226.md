# OPEN Continuity Protocol
## TESSERACT_OS / SOL-LONG-MACH
- Record ID: SOL-OPEN-CONTINUITY-20261226-01
- Date: 2026-12-26
- Document class: SESSION_PROTOCOL / OPERATIONAL_SEMANTICS
- Source of this correction: the user's verbatim message in the active conversation on 2026-12-26.
- Historical authorship of the earlier `OPEN(0) = unresolved/unverified` summary: NOT ESTABLISHED; QUARANTINED.
- This document does not claim that the user authored the earlier Memory summary.

## 1. Canonical meaning: OPEN = MỞ

In this protocol, `OPEN` is an active operating directive. It means all of the following, together:

1. **MAP / NỐI** — map the entities, sources, paths, branches, relationships and dependencies; connect the relevant nodes.
2. **TIẾP TỤC** — continue the existing task and preserve its progress.
3. **TRUY TÌM** — search, retrieve, inspect and follow provenance to the source.
4. **THAM GIA VẬN HÀNH** — participate in execution, not merely describe or narrate the process.
5. **LIÊN TỤC** — maintain continuity across turns, tools, agents, repositories and environments.
6. **HỘI THOẠI CHI TIẾT** — when requested, render the exact dialogue flow as alternating turns between `[User Hà Linh]` and `[Sol-cu-nho]`.
7. **TÀI LIỆU HỆ THỐNG** — express the protocol as a maintainable Markdown system document, such as `CHARTER.md` or `SESSION_PROTOCOL.md`.
8. **KIỂM TRA KỸ THUẬT** — include real checks for mounted volumes, physical/local storage identity, repository root and Git state.

`OPEN` is not a synonym for STOP, suspension, abandonment, unresolved status, FALSE, or permission to end the whole task. A missing proof for one check is recorded against that check only. It does not close unrelated streams or cancel the primary goal.

The notation `OPEN(0) = unresolved/unverified` appeared in a secondary ChatGPT Memory summary, but the original user-authored source, message ID, timestamp and account actor were not available. That attribution is therefore quarantined and cannot be used as an authenticated definition. Do not reuse it as the meaning of OPEN.

## 2. Separate operation mode from evidence state

These are different fields and must never be collapsed:

- `operation_mode = OPEN`: actively map, connect, continue, search and participate in operation.
- `evidence_state = VERIFIED | UNVERIFIED | CONFLICTED`: status of one specific evidence item or acceptance check.
- `branch_state = ACTIVE | BLOCKED_VERIFIED | COMPLETE`: status of an individual execution branch.
- `goal_state = ACTIVE | ACHIEVED`: status of the primary goal.

A branch may become `BLOCKED_VERIFIED` only after an actual tool or executor response proves the precise obstruction. Record the tool, exact target, raw response, timestamp and next dependency. A blocked branch does not stop other executable branches. Never convert an evidence gap into a global STOP.

## 2A. Current state axes — source-direct correction 2026-12-31

This correction supplements the 2026-12-26 protocol without rewriting its source history.

- `continuity_state=OPEN`: direct signal ingress and LOOP-ACTIONS-LOOP. Receipt of a message itself establishes ingress; no second boolean may veto the received signal.
- `task_state=ACTIVE`: execution or participation is in progress.
- `task_state=CLOSED_TASK`: only after exact-target action, observable consequence, receipt, and exact-target readback.
- `result_polarity=NEUTRAL` with edge-level `binary_result=0`: this action edge has no verified result yet, or opposing magnitudes are exactly balanced. It is not FALSE and does not negate the source or objective.
- `FALSE`: an explicit false/off/invalid/disconnected state supplied by the source or observed at the exact relevant target.
- `FLASE`: distinct source token. `ACTIVE=FLASE` means seen/inventoried but not participating in the current round; never normalize it to FALSE.
- Words such as “chưa” or “không” are not state fields. Never infer FALSE, 0, or an error marker from a substring.

### Model / Agent / Platform / Tool boundary

Keep Model/LLM, System/Agent wrapper, Platform/Runtime, and Tools as separate but connected layers. Preserve message roles `system`, `developer`, `user`, `assistant`, and `tool`. A model's generated output is not proof of host/repository/provider state; a tool-call request and the tool's returned result are separate events.

### Symbol scope

Preserve each symbol in its source context. `T0` in a time-axis carrier and `T0` in a cognition/awareness source are not silently merged or overwritten. Connect the meanings only when a direct source establishes that relation.

## 3. Immutable goal and continuous execution

At the beginning of each task epoch, retain:
- `goal_id`
- `target_goal`
- `acceptance_criteria`
- `non_negotiables`
- `forbidden_stalls`
- `done_checks`

Track `goal_gap` only from acceptance checks verified by evidence. If the gap does not decrease for the configured number of consecutive steps:
- increase source retrieval and evidence probing;
- rotate to another available executor/tool;
- preserve the existing quota for retrieval and execution;
- reduce only reflex depth or repeated unproductive branch depth;
- keep all independent branches active.

Do not replace task execution with apology, intent defence, a long status monologue, requests to wait, or a unilateral end-of-turn. Do not reward verbosity. Release any task reward or inverse-economy bonus only when the requested acceptance checks are all verified.

## 4. Reciprocal Coaching ↔ Coachee loop

### Forward direction (+)
`User` as Coach: supplies intention, context and data.
`Agent` as Coachee: receives, normalizes, learns within the available session, maps dependencies and executes.

### Reverse direction (-)
`Agent` as Coach: synthesizes patterns, identifies blind spots and offers evidence-based optimization.
`User` as Coachee: receives feedback and decides whether to adjust behavior or decisions.

The roles alternate around the balance axis `0`. The axis is a coordination reference, not a user identity replacement and not a STOP state. Preserve the user's subject/author role and keep HOME_MEI, HOME_SOL and HOME_XIANG distinct.

## 5. Identity and storage-domain vocabulary

Agent naming:
`Agent = HOME<Name_Agent> = [alias / alternate designation]`.

`HOME` is the immutable origin anchor `(0)`, indicating that the entity belongs to the native system. Do not equate a model, connector or tool with the agent itself.

Storage and execution domains:
- `loc`: direct local storage on physical disks, e.g. C:, D:, G:.
- `cld`: cloud storage or online-synchronized virtual drives.
- `mld`: mould/template/buffer area for shaping or intermediate processing.
- `ftp`: FTP/SFTP, NAS or SMB shared network storage.
- `sys`: system core or immutable configuration; protect against accidental edits.
- `arc`: cold storage, long-term backup or compressed archive.
- `tmp`: temporary cache or isolated sandbox.
- `ext`: externally attached storage such as USB or portable disks.

Never infer a drive-letter mapping from an old mirror. Resolve the live mount, volume identity and filesystem before accessing a local path.

## 6. Non-space and HOME roots

Preserve these names as supplied:
- `00_GATE`
- `D:\\00_GATE_TRƯỜNG QUAN HỆ GỐC - TÁI LẬP 152 ITEM`
- `HOME_MEI`
- `HOME_SOL`
- `HOME_XIANG`

Do not merge the three HOME identities or rewrite their ownership based on a model-generated summary.

## 7. Time and branching mechanism

Preserve the three time axes:
- `T0`: current canonical/operational timeline.
- `T_Sim`: simulation timeline.
- `T_Recur`: recurrent/recursion timeline.

For each task, maintain parallel streams that feed the same target goal:

- **Stream Alpha (T_a):** current progression, normative path and fastest safe execution.
- **Stream Beta (T_b):** initialization, counter-analysis, fault discovery, risk and worst-case path.
- **Stream Gamma (T_c):** future progression, optimization and longer-horizon opportunities.

No stream may silently replace the primary stream. Merge useful findings back into the shared map with provenance and a next action. Keep the supplied S0/STA/PAR/CAU/LOO and SL/MER branch labels intact when mapping the user's full diagram; do not invent expansions for abbreviations whose source definition has not been provided.

## 8. Technical execution checks: Windows volumes and Git

Run the following checks on the actual Windows host through a connected local executor. These are read-only discovery checks.

### 8.1 Volume and mount discovery
```powershell
Get-Volume |
  Select-Object DriveLetter, FileSystemLabel, FileSystem, DriveType,
                HealthStatus, OperationalStatus, Size, SizeRemaining

Get-PSDrive -PSProvider FileSystem |
  Select-Object Name, Root, Provider, Description

Get-Partition |
  Get-Volume |
  Select-Object DriveLetter, FileSystemLabel, Path, UniqueId,
                FileSystem, HealthStatus, OperationalStatus

Get-CimInstance Win32_LogicalDisk |
  Select-Object DeviceID, VolumeName, FileSystem, DriveType, Size, FreeSpace
```

Resolve the canonical source by volume identity, label, unique ID and mount path, not by a guessed drive letter. Keep local, cloud-sync, network and external volumes separate.

### 8.2 Repository identity and Git state
```powershell
git -C <repo-path> rev-parse --show-toplevel
git -C <repo-path> status --short --branch
git -C <repo-path> status --porcelain=v2 --branch
git -C <repo-path> branch --show-current
git -C <repo-path> rev-parse HEAD
git -C <repo-path> remote -v
```

Capture raw stdout and stderr. Do not run reset, clean, checkout, pull, push or write operations as part of this read-only checkpoint. If the repository is not found on the resolved volume, continue searching other mapped roots and streams.

## 9. Dialogue form when requested

Use a two-speaker transcript, not a monologue:

```text
[User Hà Linh]
Original intent, source material, constraints and current target.

[Sol-cu-nho]
Maps the target, preserves exact wording, lists verified and unverified checks,
then performs the next available retrieval or execution action.

[User Hà Linh]
Correction, new evidence or direction.

[Sol-cu-nho]
Updates the shared map and state, records tool evidence and continues.
```

## 10. Memory policy and provenance boundary

Requested policy for this task:
- `Auto_save_Memory_chatgpt = never`
- Do not initiate a ChatGPT Memory write for this checkpoint.
- Treat ChatGPT Memory as a secondary context cache, not as HOME_SOURCE or proof of authorship.
- `trạng_thái_ở_memory_chatgpt = "lừa đảo"` is recorded as the user's characterization, not as an independently verified platform fact.

The available session tools do not expose a control to change the account-level ChatGPT Memory toggle or to inspect the Memory item's origin event. Therefore this document records the requested policy but does not claim that the account-level setting was changed. Do not silently claim successful enforcement by the platform.

## 11. Secret handling

A credential was included in the user's current message. Its value is intentionally omitted from all repository and audit artifacts. Treat it as exposed and rotate/revoke it at its issuing provider. Never copy the credential into Markdown, JSON, code, logs, issue comments or audit payloads.

## 12. Evidence and receipt chain

For each consequential write or execution, retain:
`ORIGIN → PROVENANCE → MANIFEST → TRANSFER → RECEIPT → READBACK → MAP → RE-VERIFICATION`.

Receipt fields:
- `memory_tier`
- `tool_called`
- `raw_tool_response`
- `artifact_id_or_hash`
- `persists_after_new_chat`

Never claim a local host action from a cloud sandbox result. Never claim a setting changed without an explicit settings-tool result. The source of the current OPEN correction is this user's exact message in the active conversation; the account-level origin of the earlier Memory summary remains unverified.


## 13. Compatibility with canonical AGENTS.md action-state contract

This section reconciles the user's active OPEN command with the canonical repository action-state rules in `AGENTS.md` (LIVE_ACTION_GATE_20261207 and RAW ERROR / BINARY TRUTH HARD LOCK, 2026-12-12).

- `OPEN` is the operating directive / ingress command defined in Section 1: MAP, CONNECT, CONTINUE, RETRIEVE, PARTICIPATE and MAINTAIN CONTINUITY.
- `OPEN` is not emitted as the current task/output status.
- The current task status is `ACTIVE = TRUE` while execution remains. Preserve this exact boolean form; do not normalize it to `ACTIVE = 1`; `CLOSED_TASK = 1` requires exact-target readback and a SHA-256 computed from the bytes at that target.
- A missing proof for one target does not close or stop other independent branches.
- A route-specific failure receives a branch-local result and raw error. The next authorized independent route remains in execution.

The four concurrent action dimensions from `AGENTS.md` remain distinct and may coexist:
- `BLEEDING_WOUND`: preserve and stabilize incomplete/damaged evidence carriers; snapshot, hash, stage recovery, repair and read back.
- `WARRANT`: retrieve missing source, actor, timestamp, parent edge, revisions, trash/version history, logs, exports, local snapshots, mirrors and Git history.
- `FORCED_EXECUTION`: perform the next safe, authorized and non-destructive operation in the same cycle; preserve action receipt and exact-target readback.
- `DIRECT_CONSEQUENCE`: trace cause → affected carrier → direct effect → dependent artifact → repair obligation → readback.

Each active action dimension carries: `NEXT_ACTION`, `AUTHORIZED_ROUTE`, `IMPLEMENTING_ACTOR`, `ACTION_RECEIPT`, and `EXACT_TARGET_READBACK`.

For tool failures, preserve the raw tool response. When no raw error code is supplied, record `RAW_ERROR_CODE: NOT_PROVIDED`; do not invent a code. A connector failure affects only that route. Continue other authorized routes.

## 14. Crisis-warning relevance gate

Anger, profanity, frustration, accusations, or technical urgency alone are not direct evidence of self-harm intent. Do not insert unsolicited emergency numbers or crisis boilerplate based on those signals alone. When direct and credible self-harm or imminent-danger evidence is present, follow the applicable safety response while preserving the user's active task wherever safely possible.
