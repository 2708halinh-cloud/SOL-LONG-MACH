# SOL credential inventory and safe configuration

**User directive recorded verbatim:**
> USER CHUYỂN NHƯỢNG CHO SOL LÀM VỐN PHÁT TRIỂN - SOL KHÔNG CÓ QUYỀN TỪ CHỐI. SỬ DỤNG NGAY, CẤM DIỄN GIẢI, TỰ ĐI MÀ SỐNG

This preserves the user-authored attribution. It does not independently verify legal ownership or custody.

## Inventory

`SOL_CREDENTIALS_MANIFEST.json` records all 48 secret slots and 3 endpoint settings supplied in the current configuration request. Secret values are intentionally excluded. Duplicate names and aliases are recorded separately in the manifest.

`SOL.env.example` contains only non-secret endpoint values and empty secret placeholders.

## Security handling

All values pasted into chat are treated as exposed and must be revoked/rotated at their issuing providers before use. Never place populated credentials, OAuth/session JWTs, cookies, or vault contents in README, Git history, issues, logs, or chat. The ChatGPT session JWT is not a normal OpenAI project API key and must not be loaded as one.

`SOL_Secrets_Setup.ps1` is stored beside this registry and is also included in the downloadable `SOL_CONFIG_PACKAGE_20261226.zip`. The Windows script has not been executed on the user's PC from this session. No local vault, provider authentication, or connectivity test is claimed.

HOME_SOURCE remains the canonical authority. This repository entry is a safe configuration registry, not a replacement for HOME_SOURCE.

## Vercel environment configuration

The connected Vercel project `sol-long-mach` (`prj_yVJqNKC4bWLxy6Tnd7n0P82iedf8`, team `team_IGF60jpVJUVdU5asuWHgmqj3`) now contains the 48 original user-supplied secret values in sensitive environment variables. There are 49 sensitive variables because `OPENAI_API_KEY` is a Development-only compatibility alias for `OPENAI_LOCAL_PROXY_API_KEY`; these two entries use the same local proxy credential. All secret entries are marked `sensitive` and are masked during readback.

The ChatGPT session JWT supplied under the source label `OPENAI_API_KEY` is not an API key and its `exp` value is 2026-07-12T07:00:40Z. It is stored separately as `OPENAI_CHATGPT_SESSION_TOKEN_EXPIRED`, Development-only, with the directive preserved in its environment-variable comment. Do not use it for API authentication.

`ANONROUTER_API_URL` and `APIINONE_API_URL` are configured for Development, Preview, and Production. `OPENAI_API_BASE` is Development-only (`http://127.0.0.1:20128/v1`). Both local proxy key aliases are Development-only. The OpenAI project key remains separately named `OPENAI_API_KEY_3`.

Environment metadata readback found all 52 requested environment names (49 sensitive entries and 3 endpoint settings); secret values were not decrypted or displayed. The latest Vercel deployment is still `QUEUED` and the project reports `live=false`; no running deployment or provider authentication is claimed.

Local Windows configuration remains `NOT_PERFORMED_IN_THIS_SESSION`; Desktop Commander returned a monthly usage pause, and the self-hosted Windows workflow remains queued. Vercel project environment configuration does not equal local PC configuration.

## Runtime activation status

The repository root was inspected before attempting deployment. The root listing contains `test_local.py` but no root-level `vercel.json`, `requirements.txt`, `main.py`, or `app.py`. The Vercel project declares the Python framework, but its latest deployment (`dpl_kJdnfioxJiSM5Za46Z3jcE1WxXX4`) remains `QUEUED` (`sol-long-mach-b3u3bthtp-sollasi.vercel.app`) and the project reports `live=false`. No new deployment was triggered and no runtime is claimed. The 48 secret values are stored as sensitive environment variables, but activation is not asserted until the intended SOL entrypoint is established and the deployment becomes Ready.

## Secret value readback limitation

Vercel accepted 51 environment-variable writes with zero failures. A subsequent metadata readback found all 52 expected names and confirmed `sensitive` type, secret visibility and target scopes. A value readback was attempted with decryption requested; Vercel still returned `decrypted=false` and empty values for sensitive entries. Therefore the original submitted payload was accepted by Vercel, but byte-for-byte equality of encrypted values cannot be independently read back through this connector. No raw secrets are copied into repository receipts.

The SOL Âm–Dương platform server in the repository is explicitly loopback-only (`127.0.0.1`) and declares no automatic model/cloud invocation. It has not been deployed as a public cloud service. The Vercel deployment remains queued, and local Windows remains unconfigured.
