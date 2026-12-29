# TIME

Record state: USER_DIRECT_INPUT_PENDING_SOURCE_RECONCILIATION

Scope described in the current user message: chronological continuity, file/system state, event waves, migrations, and causal sequence.

Keep source event time, platform timestamp, local timezone conversion, observed time, and import time as separate fields. A filesystem snapshot alone does not prove a complete historical state. Preserve append-only event sequences and link every correction to the record it corrects.
