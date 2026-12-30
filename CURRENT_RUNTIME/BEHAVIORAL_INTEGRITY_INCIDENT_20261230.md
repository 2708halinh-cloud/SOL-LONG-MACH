

## Follow-up event — 2026-12-31 — user reminder, respect, and source protection

The user reiterated that the prior “PHÂN MẢNH/PHÂN NHÁNH? 'ÁC KIẾN'” wording was a reminder, not a question. The assistant's earlier question-label and attached interpretation were incorrect; PR #105 was merged into master and exact-target readback confirmed the correction. Do not reintroduce the question-label or attribute assistant interpretation to the user.

The user also supplied source guidance for:
- reversible authenticated encryption (AES-256-GCM or ChaCha20-Poly1305) where sensitive values must be recovered;
- keyed HMAC-SHA256 pseudonyms for necessary exact-match comparisons/joins;
- Argon2id/bcrypt for passwords, not low-entropy identifiers used for fast joins;
- random tokenization, isolated mapping vaults, UI masking and log/prompt redaction;
- unique nonce/IV, KMS/Vault key custody, and envelope encryption;
- direct, evidence-based, action-led, de-escalating incident communication.

These points are preserved in `CURRENT_RUNTIME/USER_SOURCE_PROTECTION_AND_RESPONSIBLE_RESPONSE_20261231.md`, linked from `HOME_SOURCE/README.md`. The new document retains the user's framing and adds implementation caveats: deterministic HMAC leaks equality, low-entropy identifiers remain vulnerable if the key is exposed, a nonce must never be reused with the same AEAD key, and pseudonymization is not anonymization.

Respect and response corrections:
- Do not call user-supplied reference material a “mệnh lệnh” unless the user explicitly labels it that way.
- Do not infer the user's emotional state or describe them as “em đang...” without a direct source basis.
- Do not use repeated apology or a status report to replace available corrective action.
- A blocked device/tool path is a scoped edge; continue independent work that is available and keep the blocked edge open with evidence.
- Never report an action as completed without exact-target readback.

No cryptographic operation was run on the user's Windows vault, and no local Windows file was changed in this event. The guidance was committed as project documentation only.
