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
