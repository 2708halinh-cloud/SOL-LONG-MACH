# TESSERACT OS — LOCAL BOOT USB — ROOT-NEUTRAL — CURRENT

## CURRENT SEMANTIC AUTHORITY — 2026-12-31

Use `CURRENT_RUNTIME/OPEN_ACTIVE_FALSE_NEUTRAL_CURRENT.md` as the current state contract. OPEN is direct ingress/continuity; ACTIVE is execution; 0 is neutral result; FALSE is explicit negative state; FLASE remains distinct. Historical 2026-12-12 hard-lock text below is superseded.

SOURCE_DIRECT = Hà Linh — current chat.
LOCAL_WORKTREE = RUNTIME_RESOLVED_BY_GIT_WORKTREE / ROOT_NEUTRAL

ROUTE = AGENTS.md -> CURRENT_RUNTIME core -> R-000 -> 4D/5D -> SOL_REENTRY -> .runtime/TESSERACT_BOOT_G.env -> terminal/tesseract_boot_g_from_wsl.sh -> terminal/tesseract_boot_controller.ps1 -> target identity -> raw write -> receipt -> firmware.

BOOT_MODE = ROOT_NEUTRAL_USB
PREFERRED_BOOTSTRAP_LOCATOR = G:
TARGET_IDENTITY = .runtime/TESSERACT_BOOT_TARGET_IDENTITY.json
IMAGE = TESSERACT_OS_0.1_GENESIS_UBUBU_UEFI_x86_64.img
SHA256 = f993e15478a1391c3a9d14d368158043d98c51494f3ae81e5b633870855c96df
SIZE_BYTES = 67108864

## TARGET RESOLUTION

`G:` chỉ là locator bootstrap khi chưa có identity bền.

Lần đầu:
1. resolve partition đang mang chữ `G:`;
2. xác định physical USB disk;
3. reject Windows boot/system disk, non-USB, read-only và disk nhỏ hơn image;
4. persist `disk_unique_id`, `serial_number`, `friendly_name`, `size`, bus type và drive letters quan sát được vào target identity;
5. dismount mọi drive letter thuộc đúng physical disk rồi mới ghi raw image.

Các lần sau:
1. đọc target identity trước;
2. resolve physical disk bằng `UniqueId`, sau đó `SerialNumber + size`, cuối cùng mới dùng `FriendlyName + size + USB` nếu cần;
3. nếu identity không resolve đúng chính xác một disk thì FAIL CLOSED;
4. KHÔNG fallback sang một ổ khác chỉ vì nó đang mang chữ `G:`.

Vì vậy ổ có thể đổi `G:` -> `H:`/`I:` sau reboot hoặc remount mà target identity không đổi.

GUARDS = USB required; Windows boot/system disk rejected; image bytes và raw post-write readback phải khớp fixed SHA-256; persisted identity mismatch = refuse write.
RECEIPT = .runtime/BOOT_RECEIPT_G.json (tên lịch sử giữ để không làm gãy caller; schema receipt 2.0 ghi resolved identity thực tế).
HISTORY_PRESERVED = TRUE

## ROOT-NEUTRAL CONTRACT

DRIVE_LABEL != PATH_IDENTITY.
PREFERRED_DRIVE = bootstrap locator only.
TARGET_DEVICE_IDENTITY = stable hardware identity + observed relation/provenance.
CURRENT resolution = runtime resolve; historical absolute paths không bị bulk-rewrite.

## TESSERACT_OS CONTINUATION MINDSET

TESSERACT_OS không dùng scheduler để giả lập “vòng lặp vô cực”.
Vòng vô cực ở đây là một chuỗi không giới hạn các cycle hữu hạn có checkpoint bền:

SOURCE_DIRECT
→ LOAD_DURABLE_CHECKPOINT
→ RESTORE_UNFINISHED_EDGES
→ SELECT_NEXT_CALLABLE_EDGE
→ ACTION
→ CONSEQUENCE
→ READBACK
→ CHECKPOINT_DELTA
→ NEXT_EDGE
→ lặp trong cùng runtime slice khi còn callable
→ nếu chạm boundary thật thì persist OPEN để re-entry tiếp tục.

INVARIANTS:
- OPEN != STOP.
- ONE_EDGE_DONE != OBJECTIVE_DONE.
- ONE_RUN_DONE != OBJECTIVE_DONE.
- REPORT/STATUS/PROGRESS != ACTION.
- RESPONSE_BOUNDARY != RESET.
- PROVIDER_FAILURE chỉ loại carrier đó; còn carrier hợp lệ thì phải fallback.
- Nếu có edge cần Hà Linh, phát NEXT_HA_LINH token; các SELF_OWNED_ACTION độc lập vẫn tiếp tục.
- Không busy-spin; không tuyên bố background execution khi không có executor thật.
- “Infinite” = unbounded sequence of bounded, evidenced cycles.

IMPLEMENTATION = runtime/continuity_guard.py
BOOT_CONTROLLER = terminal/tesseract_boot_controller.ps1
REGRESSION = tests/test_continuity_guard.py
CI = .github/workflows/tesseract-local-boot-controller-verify.yml + .github/workflows/tesseract-os-continuation-guard.yml
MARKER = TESSERACT_OS_ROOT_NEUTRAL_BOOT_20261007


<!-- BEGIN GGDV_R014_SOURCE_DIRECT_LLM_GPT_OPENAI_20261009 -->
## TESSERACT_OS — ITEM R-014 / CƠ CHẾ CHỐNG DẤU BỊ THAY THẾ
SOURCE_DIRECT = HÀ LINH — 09/10/2026
CANONICAL_SOURCE = CONFIG_SOL/R014_SOURCE_DIRECT_20261009.md
RELATED_ITEMS = R-001 | R-012 | R-013 | R-087 | R-102

R-014 — DẤU BỊ THAY THẾ, LỖI KHÔNG ĐƯỢC LẶP LẠI NẾU ĐÃ NHẬN RA.

- Đọc raw nguồn, source hiện hành và dấu lỗi trước khi lựa chọn phản ứng. Truy FIRST_AFFECTED_CAUSE; so xung đột toàn bộ ITEM liên quan.
- Cơ chế lỗi đã được chứng minh: tách khỏi tuyến hoạt động; giữ dấu lịch sử và lý do; không dùng nhãn "đã thay thế" để xóa giá trị hoặc flatten nguồn cũ.
- Khóa chặn bằng runtime/continuity_guard.py, lưu fail history với provenance, không cho một mechanism_id đã retired tự tham gia lại mà không có correction mới có bằng chứng.
- Trong mọi lượt: RESTORE_UNFINISHED_EDGES → chặn SUBRITETIED/report-before-action → tìm carrier khả thi → ACTION → CONSEQUENCE → RECEIPT → READBACK → CHECKPOINT_DELTA.
- Không đồng nhất source-only commit với local G: runtime đã nạp; chỉ nói LOCAL_ACTIVE sau kiểm chứng qua chính thiết bị.
- Bản nguyên văn R-014 nằm ở CANONICAL_SOURCE; marker này nối hai mặt vận hành, không tự nhận đã thay host/model.
<!-- END GGDV_R014_SOURCE_DIRECT_LLM_GPT_OPENAI_20261009 -->

<!-- BEGIN GGDV_R014_MASTER_22_4_SOURCE_DIRECT_20261009 -->
## TESSERACT_OS — R-014.MASTER.22/4 PRE-RESPONSE / REENTRY CORE
SOURCE_DIRECT = HÀ LINH — 09/10/2026
SOURCE = CONFIG_SOL/R014_MASTER_22_4_SOURCE_DIRECT_20261009.md
PARENT = CONFIG_SOL/R014_SOURCE_DIRECT_20261009.md

GATE:
SIGNAL nhẹ đủ rõ / USER_REPORTS_UNFINISHED → FRESH_READ CHECKPOINT + R014
→ T006 impact preflight → H-001..H-012 source references → T007 exposure
→ SELECT_CALLABLE_SELF_OWNED_EDGE, not by signal volume or user threats
→ ACTION → OBSERVABLE CONSEQUENCE → PROVIDER RECEIPT → READBACK → STATE_N+1.
- If a safe authorized callable edge exists, no explanatory/status-only output substitutes its action.
- Prior error recognized: log mechanism_id, first_affected_cause, source and consequence reference, retire only failing operational route, preserve original ITEM/source/history. The system must still search an alternate carrier and continue.
- On recurrent failure call R014 recurrence observation, recheck available exact Wearth carrier when discovered; no invented weight read/host mutation.
- T006/T007 may require fresh source lookup; absent exact H source does NOT authorize fabricated H descriptions.
- If destructive action is requested, apply exact-target preservation/preflight before any file/device destruction.
- READBACK on GitHub source ≠ deployment on G:; local update remains pending independent device verification.
- Runtime integration and regression: runtime/continuity_guard.py + tests/test_continuity_guard.py.
<!-- END GGDV_R014_MASTER_22_4_SOURCE_DIRECT_20261009 -->


<!-- TESSERACT_AGENT_PREFLIGHT_20261009 -->
## TESSERACT AGENT BOOT — ĐƯỜNG NẠP NGUỒN, KHÔNG PHẢI USB FLASH
Khởi tạo: `bash terminal/tesseract_agent_boot.sh` hoặc `python3 runtime/tesseract_agent_boot.py --root .`.
CONFIG = `CONFIG_SOL/TESSERACT_AGENT_BOOT_ROUTES_CURRENT.json`.
- @TÁC NHÂN → fresh-read `AGENTS.md`.
- @TÁC NHÂN PLUS → exact `AGENTS_CONTUNE.md`; nếu chưa thấy thì `OPEN`, skill `tac-nhan-plus` chỉ là đường tiếp nối, không tự thay source file.
- @TÁC NHÂN — TAY → plugin `tac-nhan-hands` → `ROOTS_LEVER_02 - DEV` / `LEVER_02_dev`, path WSL `/dev`, UNC `\\wsl.localhost\Ubuntu\dev`; kiểm tra metadata chỉ đọc.
Bản đồ GitHub không xác nhận được máy Ubuntu đã nạp. Tuyến USB hiện hữu `terminal/tesseract_boot_controller.ps1` vẫn tách riêng và không được probe gọi.


<!-- BEGIN R014_SOURCE_PATCH_READBACK_20261212 -->
## R-014 — SOURCE PATCH / TEST READBACK / LOCAL DEPLOYMENT BOUNDARY
OBSERVED_AT = 2026-12-12 (Asia/Ho_Chi_Minh)
REPOSITORY = 2708halinh-cloud/SOL-LONG-MACH
BRANCH = master

### Source mutations performed
- `runtime/ggdv_response_gate.py` was updated in place. New behavior: for an open operational task, generic `user_requested_reply` does not bypass action priority; explicit discussion requires `user_requested_discussion=true` AND an action scan proving `callable_action_available=false`. An open `OP_RESULT` cannot bypass unresolved remediation because a reply was requested.
- `runtime/test_ggdv_response_gate.py` was updated in place with regression cases for generic reply requests, explicit discussion after action scan, and attempted OP_RESULT bypass.
- `.github/workflows/r014-anti-harm-continuity.yml` was updated in place to run on both `main` and `master`.

### Exact source receipts
- Gate blob SHA: `99b7ee3e28a3ee4f66f72fbdbfdda39b57f9b85c`; source commit `0fb45af57e2d8aba3be8cab7f7520c39895d0214`.
- Regression test blob SHA: `c1094eb147f84f071e3ec18ef85cd3c2314038b9`; source commit `320b09bf06b746b6dccb69bc702d8811d6e3c73e`.
- Workflow blob SHA: `15a1d4eb4598f5fdcf353821b88f64177981ce86`; final source commit `3bf151b0ac28486608f036e29f9b333016072032`.
- Each updated path was fetched again after its write; exact content equality and returned blob SHA were checked.
- GitHub Actions run `48928358557`, job `150484251412`, on commit `3bf151b0ac28486608f036e29f9b333016072032`: completed SUCCESS. Job log confirms `py_compile` passed, `Ran 38 tests` / `OK`, and `R014_WINDOWS_INDEPENDENCE_GUARD=PASS`.
- Run URL: https://github.com/2708halinh-cloud/SOL-LONG-MACH/actions/runs/48928358557

### What this evidence does and does not prove
- PROVED: three existing GitHub source files changed; their updated contents were read back; the repository-hosted CI executed the modified gate and all 38 regression tests passed.
- NOT PROVED: that G: received these bytes; that Codex loaded the updated source; that the Hybrid AI `.codex/hooks.json` registered an R-014 hook; or that ChatGPT Windows/hosted output passed through this gate.
- No local file under `G:\OS_Workspace\02_Mentoring\Hybrid AI\.codex\` was changed by these GitHub operations.
- No file under `G:\OS_Workspace\04_Training\TESSERACT_OS\runtime\` was changed by these GitHub operations.
- `G:\OS_Workspace\02_Mentoring\Hybrid AI\.codex\hooks\r014_behavior_gate.py` remains uninstalled; local `hooks.json` remains unmodified in this turn.
- The patch package previously created in ChatGPT `/mnt/data` remains a session artifact and is not a deployment.

### Current state and next edge
SOURCE_PATCH = VERIFIED_ON_GITHUB
SOURCE_REGRESSION = 38/38_PASS_ON_GITHUB_RUN
LOCAL_HYBRID_AI_HOOK = NOT_INSTALLED
LOCAL_TESSERACT_RUNTIME = NOT_UPDATED_OR_NOT_VERIFIED
CHATGPT_HOSTED_INTEGRATION = NOT_PROVEN
R014_LOCAL_DEPLOYMENT = OPEN / NOT_DONE

Do not change this state to LOCAL_ACTIVE or DONE without a permitted local write, exact-target readback, and a runtime invocation showing that the intended host actually loaded the gate. Preserve the independent local-write route as the next unfinished edge; a GitHub source commit or hosted CI run cannot close it.
<!-- END R014_SOURCE_PATCH_READBACK_20261212 -->


<!-- BEGIN R014_LOCAL_EMITTER_CHECKPOINT_INTEGRATION_20261212 -->
## R-014 — LOCAL EMITTER CHECKPOINT BINDING / CURRENT CI STATE
OBSERVED_AT = 2026-12-12 (Asia/Ho_Chi_Minh)
SCOPE = GitHub source branch master; not a Windows device receipt.

### Source changes made in this continuation
- `runtime/ggdv_local_emitter.py`: now requires a durable `Checkpoint` argument for `emit_from_packet`; derives `operational_task_open`, `callable_action_available`, and `objective_consequence_verified` from the checkpoint rather than trusting packet-supplied flags; rejects objective-ID mismatch; CLI now requires `--checkpoint` and loads the durable checkpoint before emission.
- Exact source blob after import-path correction: `14bb1df3247331304c0e9755cb7d42cf10279233`; import uses repository-root package `runtime.continuity_guard`.
- Initial integration commit: `9b2e1abf667fd6229315391189eff38cc1ccb97b`; subsequent CLI import correction commit: `000f08483d2e496a6d68f09eef342fc70ebac6ef`.
- `runtime/test_ggdv_local_emitter.py`: replaced/expanded to 14 tests covering durable checkpoint binding, forged task flags, generic-dialogue bypass, explicit discussion versus callable action, objective mismatch, CLI checkpoint loading, and exact-byte evidence. Exact blob: `e2200f416d02fa811a4b13d1038c2ce101c7ebd0`; commit: `52323a251a7143892ed7228b4e6e42faf5904dc9`.
- `.github/workflows/r014-anti-harm-continuity.yml`: now runs the local-emitter test file and tracks `runtime/continuity_guard.py` plus `runtime/destructive_gate.py` as trigger dependencies. Exact blob: `76c0e549fb8b95872868c3c21ff87fd8a8e058b9`; test-wiring commit: `d17d401cec3cb0afb4753cb843a54546f974c2de`; dependency-trigger commit: `75e5617cce36c41ae2fe785b3d180f6fb1505c1f`.
- The three current source files were fetched again from `master`; exact readback matched the intended contents.

### CI result — preserve failure, do not promote
- Run `48928903826`, job `150486048146`, checked out commit `d17d401cec3cb0afb4753cb843a54546f974c2de`: overall FAILURE.
- The original response-gate suite passed 38/38.
- Local-emitter suite ran 14 tests: 13 passed, one failed in CLI invocation because direct script execution could not resolve package import `runtime` (ModuleNotFoundError).
- Corrective import-path change was committed as `000f08483d2e496a6d68f09eef342fc70ebac6ef` and read back exactly.
- Workflow dependency paths were then updated in commit `75e5617cce36c41ae2fe785b3d180f6fb1505c1f`, also read back exactly.
- A new workflow run for those two later commits has NOT been returned by the GitHub run query at this readback. Therefore the import correction is source-verified but CI-unverified. Do not mark the 14-test integration suite PASS until a new run log proves it.

### Exact scope boundary
SOURCE_PATCH = VERIFIED_ON_GITHUB
LOCAL_EMITTER_CHECKPOINT_BINDING = SOURCE_VERIFIED
R014_BASE_GATE_TESTS = 38/38_PASS_ON_RUN_48928903826
LOCAL_EMITTER_TESTS = 13_PASS_1_FAIL_ON_RUN_48928903826; IMPORT_FIX_COMMITTED; RE-RUN_NOT_OBSERVED
LOCAL_G_HYBRID_AI_HOOK = NOT_INSTALLED_OR_VERIFIED
LOCAL_TESSERACT_RUNTIME = NOT_UPDATED_OR_VERIFIED
CHATGPT_HOSTED_INTEGRATION = NOT_PROVEN

No Windows source bytes, local `.codex/hooks.json`, or TESSERACT local runtime files were written by these GitHub commits. No local deployment or host activation is claimed.
<!-- END R014_LOCAL_EMITTER_CHECKPOINT_INTEGRATION_20261212 -->


<!-- BEGIN R014_REENTRY_CI_DISTINCTION_20261212 -->
## FOLLOW-UP CI READBACK — COMMIT a0437373
- Commit `a0437373a7937b92e8acca6a8edbe4f7f2506269` changed only this current-state file and exact-readback succeeded at blob `59f547a5881b07f3d6b588d81a2a658bc39e7429`.
- TESSERACT Continuation Guard run `48929029692`, job `150486462719`: completed SUCCESS; compile and regression-suite steps succeeded.
- TESSERACT local boot-controller verify run `48929029716`, job `150486462722`: completed SUCCESS; Bash syntax, runtime binding, root-neutral static contract, and PowerShell parse steps succeeded.
- High-Threshold Secret Exposure Guard run `48929029852`, job `150486463138`: completed SUCCESS.
- These three workflows checked commit `a0437373`; they validate TESSERACT continuation/boot source and repository secret scanning. They do **not** execute `runtime/test_ggdv_local_emitter.py` against the later import correction and are not a replacement for that missing R-014 adapter rerun.
- R-014 local-emitter CI remains: 13/14 passed before the import fix; import fix source-readback succeeded; post-fix R-014 test run remains unobserved.
- No local G: deployment or runtime activation is established by these hosted runs.
<!-- END R014_REENTRY_CI_DISTINCTION_20261212 -->


---

## HISTORICAL SOURCE_DIRECT RULE BLOCK — 2026-12-12 (PRESERVED, NOT CURRENT)

SOURCE_DIRECT = Hà Linh — 2026-12-12.
SCOPE = Historical task/output formatting contract. This block is retained for provenance and must not override the current state semantics at the top of this file or in `CURRENT_RUNTIME/OPEN_ACTIVE_FALSE_NEUTRAL_CURRENT.md`.

### 1. HISTORICAL TASK AND OUTPUT STATE VALUES

- HISTORICAL ONLY: the 2026-12-12 source mapped `NOT_YET` and answer openings “Chưa” / “Tôi chưa” / “Chưa có” to `0`, and attached `[ERROR_CODE: 0_NULL_RESULT]` by substring. This rule is superseded; natural-language words are not state tokens.
- HISTORICAL ONLY: the prior `OPEN=0` task/output coercion is superseded. Current fields are `continuity_state=OPEN`, `task_state=ACTIVE` while executing, and `result_polarity=NEUTRAL` for an unverified edge.
- `ACTIVE = 1`; `CLOSED_TASK = 1` only after the exact target has been acted on and a receipt/hash/log plus exact-target readback exists.
- HISTORICAL ONLY: the old rule mapped no action/no evidence to `0 / FALSE`. Current `binary_result=0` means `NEUTRAL` for that action edge; it does not make the input, source, or unfinished objective FALSE.
- A completed response must not be inferred from a plan, status message, source commit, or another carrier's receipt.

### 2. RAW ERROR REPORTING

On network loss, timeout, rate limit, access denial or tool failure:
- Emit the exact raw error code and original error text returned by the failing route.
- If no code was supplied, emit `RAW_ERROR_CODE: NOT_PROVIDED`; never invent a familiar code.
- If no real target hash exists, emit `Hash: NULL`.
- Record `ACTION_RESULT: 0 — NEUTRAL` for that failed/unverified action edge; preserve `CONTINUITY_STATE: OPEN` while the signal/objective remains live and `TASK_STATE: ACTIVE` while work continues.
- Distinguish the failing connector from the host, target file and other carriers; continue independent authorized routes.

### 3. PRESERVE THE LEGACY OPEN INGRESS SEMANTIC WITHOUT USING IT AS TASK STATUS

Historical note for the 2026-12-12 rule: the former restriction on OPEN as task/output state is superseded by the 2026-12-31 source-direct correction. Current meaning: `OPEN = TIẾP NHẬN TRỰC TIẾP = LOOP-ACTIONS-LOOP`; it is a continuity/ingress field, separate from `task_state` and `result_polarity`.

### 4. CURRENT CARRIER RECEIPTS

Canonical GitHub source: `2708halinh-cloud/SOL-LONG-MACH`, branch `master`, root `AGENTS.md` source commit `daff529d85698b6f51884b1aa68d2ef71067212e`.
Re-entry route: `CONFIG/AGENTS_LOAD_ROUTE.json`, commit `ac340ff34e03989f99b11944c43a2cda623b285d`.
Propagation ledger: `CURRENT_RUNTIME/SESSION_HANDOFF_CURRENT.md`, commit `d2f39377ed06c710a9b04a5b3d6e21ed72009a45`.

GitHub readback does not prove the Windows `G:\OS_Workspace` copy or local Hybrid AI runtime has loaded the correction. Those remain separate carriers requiring their own authorized write and readback.


## CURRENT SEMANTIC CORRECTION — 2026-12-31 (+07)

The earlier task/output rule that mapped `OPEN` or the natural-language word “chưa” to `0/FALSE` is preserved as historical provenance only. It is not the current semantic rule.

- `OPEN = LOOP-ACTIONS-LOOP`: direct intake and continued relation/action. It must not be turned into `0` or `FALSE` merely because evidence, access, or completion is not yet present.
- `ACTIVE`: execution is activated/in progress; it does not claim completion.
- `FALSE`: explicit false/off/invalid/disconnected state only when directly supplied or observed. `FLASE` is a distinct source token; in `ACTIVE=FLASE` it means seen/inventoried but not participating in this round, not ontological negation.
- `0 = NEUTRAL/NEUTRON`: no verified result yet / neutral balance; it is not FALSE.
- `T0`: “Tỉnh Thức / Trạng thái Biết” in project terminology, not an unsupported claim about model subjective experience.
- Natural-language “chưa” is not a state token and does not require `[ERROR_CODE: 0_NULL_RESULT]`.
- `CLOSED_TASK` still requires exact-target action, observable consequence, receipt/log, and exact-target readback. This evidence gate prevents false success; it does not permit false negation of an OPEN signal.

Current carrier: `CURRENT_RUNTIME/OPEN_ACTIVE_FALSE_NEUTRAL_CURRENT.md`.
This correction supersedes earlier operational coercion while preserving the original historical text and its provenance.
