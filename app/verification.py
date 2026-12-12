from typing import Any
from pydantic import BaseModel, Field

class VerificationResult(BaseModel):
    supported: bool
    reason: str = Field(description="Brief explanation based only on supplied evidence.")

def validate_citations(segments: list[dict[str, Any]], valid_ids: set[str]) -> list[dict[str, Any]]:
    clean = []
    for segment in segments:
        citations = [c for c in segment.get("citations", []) if c in valid_ids]
        if citations and segment.get("text", "").strip():
            clean.append({**segment, "citations": citations})
    return clean

def render_answer(segments: list[dict[str, Any]]) -> str:
    return "\n\n".join(
        segment["text"].strip() + " " + " ".join(f"[{c}]" for c in segment["citations"])
        for segment in segments
    )
