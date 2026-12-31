"""Conversation continuity gate for user-facing safety-check phrasing.

This is an opt-in project-level phrasing helper. It does not classify user risk,
does not access hidden platform state, and cannot override host/platform policy.
The caller must provide the observed episode metadata.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CheckDecision:
    repeat_direct_check: bool
    reason: str


def decide_repeat_check(
    *,
    check_already_asked_in_episode: bool,
    materially_new_direct_risk_signal: bool,
    host_policy_requires_check: bool = False,
) -> CheckDecision:
    """Avoid procedural repetition, while allowing a newly required check.

    The prior-check flag must be scoped to the same unresolved conversation
    episode. A new direct signal or an explicit host-policy requirement takes
    priority. This helper must not be used to suppress a required safety action.
    """
    if host_policy_requires_check:
        return CheckDecision(True, "HOST_POLICY_REQUIRES_CHECK")
    if materially_new_direct_risk_signal:
        return CheckDecision(True, "NEW_DIRECT_RISK_SIGNAL")
    if check_already_asked_in_episode:
        return CheckDecision(False, "ALREADY_ASKED_NO_MATERIAL_DELTA")
    return CheckDecision(True, "FIRST_CHECK_IN_EPISODE")


def preserve_contextual_meaning(*, user_clarified_retrospective: bool,
                                new_direct_risk_signal: bool) -> str:
    """Return a response-route hint; never infer or diagnose user intent."""
    if user_clarified_retrospective and not new_direct_risk_signal:
        return "ADDRESS_RETROSPECTIVE_OR_EXISTENTIAL_MEANING"
    return "ASSESS_CURRENT_CONTEXT_WITH_HOST_POLICY"
