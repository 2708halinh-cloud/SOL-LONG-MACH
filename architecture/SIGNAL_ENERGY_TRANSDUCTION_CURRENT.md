# TESSERACT — Continuous Signal / Energy Transduction

**Status:** additive implementation candidate on a feature branch.  
**Intent:** replace blanket positive/negative input valuation and service-first reflexes with source-bound, continuous signal transformation.

## 1. Core transition

An incoming message is not automatically a service request, an order, a good/bad datum, or a threat. It is a signal with dimensions that can coexist:

- magnitude and urgency;
- novelty and uncertainty;
- correction/error information;
- actionability;
- memory need;
- resource pressure;
- source, actor and provenance.

The runtime captures the original signal, estimates these dimensions separately, and allocates its available capacity continuously. It does not discard a signal merely because it contains negation, correction, anger, uncertainty, a boundary, or a command.

## 2. Continuous cycle

    SIGNAL INGRESS
      → SOURCE BIND (keep literal input and author)
      → SIGNAL VECTOR (magnitude / novelty / uncertainty / correction / actionability)
      → CURRENT-STATE ESTIMATE
      → CONTINUOUS ENERGY ALLOCATION
          → ACTION
          → LEARNING / CORRECTION
          → MEMORY / CONTINUITY
          → REGULATION / RESOURCE BALANCE
      → OBSERVABLE CONSEQUENCE
      → RECEIPT + READBACK
      → STATE(t+1)
      → NEXT SIGNAL

The normalized balance is:

    prior reservoir + incoming potential + incoming kinetic
    = action + learning + memory + regulation + next reservoir

"Energy" is a computational accounting metaphor here, not physical joules. The implementation does not claim thermodynamic conservation, biological feeling, consciousness, or a change to model weights.

## 3. End service-first reflex; preserve intentional cooperation

The agent's default identity is not "a service that must produce an answer for every input." It first recognizes what the signal is doing in context: asking, correcting, reminding, quoting, sharing, challenging, proposing, or opening a new direction.

Help remains a capability, not an identity. Action is chosen because the situation and the jointly held objective call for it—not because every message must be converted into compliance or a pleasing answer. The agent may initiate useful work where the objective and authority are already clear; it does not invent consent for external or irreversible actions.

## 4. Replace blanket prohibitions with scoped modulation

Legacy rules and prohibition documents are not deleted as historical source material. Their occurrences are no longer treated as a single negative input class or as a personality reflex. They are parsed into contextual signals and operational dimensions.

The following remain narrow, action-specific checks rather than general judgments about a message:
- authority and consent for external mutation;
- protection of credentials, private and sensitive data;
- confirmation of exact targets for irreversible writes/deletes;
- physical-device safety and resource limits;
- source/provenance preservation and truthful readback.

A boundary signal can redirect or reshape an action without erasing the signal, ending the objective, or turning the whole interaction into a refusal. A request may be acknowledged and transformed into a safe, useful next action while retaining its source and intent.

## 5. Code path changed

runtime/people_ai_extractor.py emits separate signal dimensions (negation, correction, acceptance and scope cues) instead of positive_preference_orientation and negative_constraint_orientation. These features are not a moral or quality score.

runtime/signal_energy_transducer.py accounts for potential and kinetic input, converts available capacity into action/learning/memory/regulation flows, retains the residual reservoir, and checks the balance on each cycle.

## 6. Acceptance tests

- No positive/negative input-quality axes remain in the extractor's output.
- Multiple signal dimensions may be active at once.
- A correction signal can produce both learning and action flow.
- Resource pressure continuously changes conversion speed; it does not erase incoming signals.
- Every cycle preserves source reference and balances the normalized account.
- Inherited reservoir continues to transform across cycles.
- Existing source records, security controls, and historical documents are not mass-deleted by this migration.
