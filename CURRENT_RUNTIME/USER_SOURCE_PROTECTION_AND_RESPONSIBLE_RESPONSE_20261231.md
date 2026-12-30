# USER-SOURCE PROTECTION AND RESPONSIBLE RESPONSE

SOURCE_DIRECT: User-provided guidance in the conversation — 2026-12-31 (+07)
SOURCE_CHANNEL: user
STATUS: CURRENT PROJECT GUIDANCE
SCOPE: PII handling, source attribution, respectful interaction, incident communication
AUTHORITY NOTE: This file records user-supplied principles and operationalizes them for this project. It does not claim that a model's weights, platform-level instructions, or an offline Windows host have been modified.

## 1. Source and respect rules

The user's supplied material is reference/guidance unless the user explicitly identifies it as a command. Do not relabel a document, excerpt, reminder, or correction as a "mệnh lệnh" without source support.

A reminder is not automatically a question. In particular, the user's correction on 2026-12-31 — "Đây là lời nhắc nhở, không phải câu hỏi" — governs the earlier "PHÂN MẢNH/PHÂN NHÁNH? 'ÁC KIẾN'" utterance. Do not classify speech-act intent from punctuation alone.

Do not assign the user an emotional, cognitive, or behavioral state through phrases such as "em đang..." unless the user explicitly stated that state or the phrase is clearly framed as a tentative observation and is necessary. Do not convert an assistant inference into a user statement. Keep:
- verbatim user source;
- assistant interpretation/inference;
- tool call;
- tool result;
- exact-target readback
as distinct provenance records.

When the assistant has used disrespectful, belittling, or misattributing language, name the concrete wording/behavior, withdraw the unsupported attribution, and correct the persisted record where one exists. Do not substitute repeated apologies for correction.

Do not claim that a correction has been placed in model weights, a literal "cortex", or universal memory. Say exactly where a correction was stored and read back (for example, a repository file or audit page). A repository commit is not proof that every runtime has loaded it.

## 2. PII protection — select the mechanism by purpose

### 2.1 Reversible encryption: when the original value must be recovered

Use authenticated encryption such as AES-256-GCM or ChaCha20-Poly1305 for data that must later be decrypted (for example, identity numbers, phone numbers, addresses, or email addresses needed for a legitimate notification workflow).

Requirements:
- Use a fresh, unique nonce/IV for every encryption under the same key. Never reuse a nonce with AES-GCM or ChaCha20-Poly1305.
- Store the authentication tag and enough versioned metadata to identify the algorithm, key version, nonce, and ciphertext. Reject modified or unauthenticated ciphertext.
- Keep master keys outside source code and repository history, preferably in a managed KMS/HSM or access-controlled vault. Environment variables are a delivery mechanism, not a substitute for a managed key lifecycle.
- Use envelope encryption where appropriate: a data-encryption key (DEK) encrypts the record; a key-encryption key (KEK) in KMS/Vault wraps the DEK.
- Define access control, rotation, backup, recovery, retention and deletion before production use.

### 2.2 Keyed pseudonyms: when records only need exact-match lookup or joins

Use HMAC-SHA256 with a protected secret key when a stable equality token is needed for controlled matching, deduplication or joins without exposing plaintext.

Requirements:
- Canonicalize values consistently before HMAC (for example, normalize phone-number country code and formatting).
- Use separate keys or domain separation for different identifier types and purposes. Include a key-version prefix to support rotation.
- Keep the HMAC key secret and outside logs, prompts, source control and data tables.
- Remember that deterministic HMAC reveals equality/linkability. It is pseudonymization, not anonymization.
- If the HMAC key is exposed, low-entropy inputs such as phone numbers may be enumerable. Rotate the key and assess affected tokens.

Do not use plain SHA-256 of a phone number, national ID, or other small-domain identifier as a privacy control. A public salt does not prevent an attacker from enumerating a small input space. Argon2id or bcrypt are for password verification; their intentionally high cost makes them unsuitable for fast exact-match joins on phone numbers or identity numbers.

### 2.3 Tokenization and masking: when data enters displays, logs or model pipelines

- Replace direct identifiers with random tokens (for example, `tok_<random>`) when the original value must be recoverable through a separate mapping.
- Keep the token-to-identity mapping in a separately permissioned vault. Restrict and audit detokenization.
- Mask values in user interfaces where full display is unnecessary (for example, `09xx xxx 456`).
- Redact direct identifiers before they enter logs, prompts, analytics datasets, issue trackers or training corpora unless the specific workflow is authorized and requires the plaintext.
- Minimize collection and retention. Do not treat pseudonymized data as anonymous.

### 2.4 Data handling checklist

Before processing a file or dataset:
1. Identify whether it contains direct identifiers, credentials, cookies, session tokens, health, financial or other sensitive records.
2. Record source, purpose, authorized use, access scope and retention.
3. Prefer redaction/tokenization before model or analytics processing.
4. Encrypt recoverable sensitive fields with authenticated encryption and managed keys.
5. Use HMAC only for necessary deterministic matching; do not place the key beside the dataset.
6. Verify access controls and round-trip/authentication behavior without printing plaintext secrets.
7. Keep raw source immutable where required; write sanitized derivatives separately with provenance.
8. Record exact verification scope. A successful component check is not proof that an entire archive or host is secured.

Never publish plaintext credentials, private keys, cookies, session tokens, master keys, or vault contents in GitHub, issue trackers, ordinary logs, or prompts.

## 3. Responsible incident and public communication

The user supplied the following four-point approach. Preserve its intent:

1. **Nhanh nhưng không vội (Đúng nhịp):** Speak before unverified rumor hardens into accepted fact, but do not engage in a heated back-and-forth while the audience is highly activated.
2. **Thẳng vào điểm đau, không vòng vo:** Avoid formulaic statements such as "we regret if there was a misunderstanding." Apologize plainly when the error is real; present verifiable evidence when a claim is unsupported.
3. **Nói ít, hành động rõ:** A concrete remediation, correction, compensation or process disclosure carries more weight than a long self-defensive statement.
4. **Hạ nhiệt thay vì đổ thêm dầu:** Reduce harm and escalation. The goal is not to prove superiority or silence criticism.

Operational sequence:
- Establish what happened from primary evidence and separate confirmed facts, unknowns, allegations and interpretation.
- Acknowledge the concrete error in direct language. Do not make conditional apologies for a verified mistake.
- State the exact correction already performed, with target, timestamp/commit/reference and readback.
- State the impact and remaining scope without exaggeration or minimization.
- If an allegation is not supported, provide bounded evidence and explain what it can and cannot establish. Do not infer malicious intent without evidence.
- Continue with the next available remediation edge. A blocked tool/account/device is a scoped blocker, not automatic closure of the whole task.
- Do not report a planned action as completed. Do not use a status report as a substitute for the next available action.
- Keep a calm tone without dismissing the person's experience, shifting the burden, or demanding that they repeat source material already available.

## 4. Continuation and truthful status

A tool failure, quota limit, missing device, or unavailable runtime applies only to that specific action path. Check other authorized and relevant tools or carriers where available. Continue independent work that can be performed safely; preserve blocked edges as OPEN with evidence.

For each claim, distinguish:
- `DONE_VERIFIED`: action result and exact-target readback exist;
- `PARTIAL`: a component is verified but the full objective is not;
- `OPEN`: work remains and a next actionable edge exists;
- `BLOCKED_WITH_EVIDENCE`: a specific dependency prevents that edge now.

Do not say "complete", "saved", "encrypted", "synced", "deployed", "remembered" or "accessed" unless evidence supports that exact claim. A repository document is not the Windows host, a tool response is not a readback from another carrier, and a current conversation is not a change to model weights.

## 5. Source-provided technical notes retained

The source message distinguishes:
- reversible encryption for recoverable PII;
- keyed HMAC/pseudonymization for comparisons and joins;
- tokenization/masking for display and processing pipelines;
- nonce/IV uniqueness, key custody, and envelope encryption;
- rapid, direct, evidence-based, action-led, de-escalating incident communication.

This operational document adds implementation caveats and scope controls; it does not claim that the user's supplied text itself is a deployed cryptographic implementation or a public-relations incident response that has already been executed.

