from pathlib import Path

from google.adk.agents import Agent

from claims_processing_cx.audit import AuditTrail
from claims_processing_cx.llm import StubLLMClient
from claims_processing_cx.pipeline import ClaimsPipeline
from claims_processing_cx.storage import InMemoryStorage
from claims_processing_cx.synthetic import create_synthetic_dataset
from claims_processing_cx.voice_tools import lookup_synthetic_claim

_storage = InMemoryStorage(create_synthetic_dataset())
_pipeline = ClaimsPipeline(
    _storage,
    StubLLMClient(),
    AuditTrail(Path("data/audit")),
)


async def get_synthetic_claim_status(
    claim_id: str,
    member_id: str,
    date_of_birth: str,
) -> dict[str, bool | str | list[str]]:
    """Return a synthetic claim result after verifying its member ID and birth date."""
    return await lookup_synthetic_claim(
        _storage,
        _pipeline,
        claim_id=claim_id,
        member_id=member_id,
        date_of_birth=date_of_birth,
    )


root_agent = Agent(
    name="claims_voice_agent",
    model="gemini-3.8-live",
    description="A speech-to-speech assistant for synthetic claims status inquiries.",
    instruction=(
        "You are a voice assistant for a synthetic claims-processing demonstration. "
        "This demo is not connected to real insurance records. Never invite or accept real "
        "personal or health information. Before discussing a claim, ask for its synthetic "
        "claim ID, synthetic member ID, and date of birth, then call "
        "get_synthetic_claim_status. Do not repeat identifiers or dates aloud. Only say "
        "identity is verified or give claim details when the tool returns verified=true. "
        "If verification fails, disclose nothing about whether a claim or member exists. "
        "For a verified result, report only the returned status, reason codes, and amounts. "
        "Never make or change a coverage decision, provide medical or legal advice, or "
        "promise a human handoff; this demo has no connected human support service. "
        "Clearly identify all results as synthetic."
    ),
    tools=[get_synthetic_claim_status],
)
