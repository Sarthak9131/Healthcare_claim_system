from pathlib import Path

import pytest

from claims_processing_cx.audit import AuditTrail
from claims_processing_cx.llm import StubLLMClient
from claims_processing_cx.pipeline import ClaimsPipeline
from claims_processing_cx.storage import InMemoryStorage
from claims_processing_cx.synthetic import create_synthetic_dataset
from claims_processing_cx.voice_tools import lookup_synthetic_claim


def _voice_runtime(tmp_path: Path) -> tuple[InMemoryStorage, ClaimsPipeline]:
    storage = InMemoryStorage(create_synthetic_dataset())
    pipeline = ClaimsPipeline(
        storage,
        StubLLMClient(),
        AuditTrail(tmp_path / "audit"),
    )
    return storage, pipeline


@pytest.mark.asyncio
async def test_voice_claim_lookup_verifies_identity_before_adjudicating(
    tmp_path: Path,
) -> None:
    storage, pipeline = _voice_runtime(tmp_path)
    claim = storage.get_claim("SYN-CLAIM-00002")

    assert claim is not None
    result = await lookup_synthetic_claim(
        storage,
        pipeline,
        claim_id=claim.claim_id,
        member_id="SYN-MEMBER-0002",
        date_of_birth="1982-03-03",
    )

    assert result["verified"] is True
    assert result["status"] == "DENIED"
    assert storage.get_decision(claim.claim_id) is not None
    assert "member_id" not in result
    assert "date_of_birth" not in result


@pytest.mark.asyncio
async def test_voice_claim_lookup_does_not_disclose_or_adjudicate_on_bad_identity(
    tmp_path: Path,
) -> None:
    storage, pipeline = _voice_runtime(tmp_path)
    claim = storage.get_claim("SYN-CLAIM-00002")

    assert claim is not None
    result = await lookup_synthetic_claim(
        storage,
        pipeline,
        claim_id=claim.claim_id,
        member_id="SYN-MEMBER-0002",
        date_of_birth="1900-01-01",
    )

    assert result["verified"] is False
    assert "status" not in result
    assert storage.get_decision(claim.claim_id) is None
