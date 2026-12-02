"""Identity-gated tools for the synthetic voice-agent demonstration."""

from datetime import date
from typing import TypeAlias

from claims_processing_cx.pipeline import ClaimsPipeline
from claims_processing_cx.storage import Storage

ClaimStatusToolResult: TypeAlias = dict[str, bool | str | list[str]]

_VERIFICATION_FAILURE: ClaimStatusToolResult = {
    "verified": False,
    "message": "I could not verify the member and claim. No claim information was retrieved.",
}


async def lookup_synthetic_claim(
    storage: Storage,
    pipeline: ClaimsPipeline,
    *,
    claim_id: str,
    member_id: str,
    date_of_birth: str,
) -> ClaimStatusToolResult:
    """Verify synthetic identity, then return minimum-necessary claim facts."""
    try:
        birth_date = date.fromisoformat(date_of_birth)
    except ValueError:
        return _VERIFICATION_FAILURE.copy()

    member = storage.get_member(member_id.strip())
    if member is None or member.date_of_birth != birth_date:
        return _VERIFICATION_FAILURE.copy()

    claim = storage.get_claim(claim_id.strip())
    if claim is None or claim.member_id != member.member_id:
        return _VERIFICATION_FAILURE.copy()

    decision = storage.get_decision(claim.claim_id)
    if decision is None:
        decision = await pipeline.adjudicate(claim.model_dump(mode="json"))

    return {
        "verified": True,
        "status": decision.status.value,
        "reason_codes": [
            f"{reason.code}: {reason.description}" for reason in decision.reason_codes
        ],
        "allowed_amount": str(decision.allowed_amount),
        "paid_amount": str(decision.paid_amount),
        "member_responsibility": str(decision.member_responsibility),
        "requires_human_review": decision.requires_human_review,
    }
