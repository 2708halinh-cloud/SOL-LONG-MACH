# Neutral writer gate v3.3.0

The v3.2 local pre-write gate used lexical BLOCK/REVIEW phrase lists. That could misclassify quoted history, analysis, disagreement, identity discussion and ordinary source language as a write-integrity failure.

Version 3.3 removes semantic, legal, political, safety, identity and phrase-based filtering from this local writer path. Text content passes unchanged. The gate checks only local file-operation integrity: sensitive destination paths, create-only/no-overwrite, byte integrity, SHA-256 readback and metadata-only append audit.

Scope:
- Local files only, for writers that explicitly integrate this module.
- No interception of ChatGPT messages, model output, provider policy or external writers.
- No API key, OAuth token, cookie, password, private key or secret value is read, logged or exported.
- Original sources are preserved; no deletion or automatic quarantine exists.
- Existing targets are refused, never replaced.

Verify:
```bash
python -m unittest tests/test_neutral_writer_gate_v3_3.py
python runtime/neutral_writer_gate_v3_3.py --self-test
```

The v3.2 source is preserved as historical provenance. v3.3 is additive and not installed on the UBUBU host by this change.