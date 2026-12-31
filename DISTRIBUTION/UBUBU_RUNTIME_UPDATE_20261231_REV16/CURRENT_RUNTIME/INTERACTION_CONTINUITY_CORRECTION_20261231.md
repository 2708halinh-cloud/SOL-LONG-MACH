# Interaction continuity correction — 2026-12-31

Observed error: repeated direct safety question and assistant-authored binary framing in one unresolved exchange.

Project correction: track whether the direct check was already asked in the same episode; only repeat because of a materially new direct signal or an explicit host-policy requirement. When the user clarifies a retrospective/existential meaning, address that meaning rather than forcing the assistant's earlier binary. This helper is opt-in and cannot disable host/platform safety policy.

Implementation: runtime/dialogue_continuity_gate.py. Tests: tests/test_dialogue_continuity_gate.py. Existing source history is preserved; no broad deletion of law, security, or safety source files is performed.