from pydantic import BaseModel, Field, field_validator

from scrapper_agent.models.goal import SuggestedAction


class ScoreBreakdown(BaseModel):
    topic_match: int = Field(ge=0, le=5)
    audience_match: int = Field(ge=0, le=5)
    intent_signal: int = Field(ge=0, le=5)
    recency: int = Field(ge=0, le=3)
    engagement: int = Field(ge=0, le=3)
    contactability: int = Field(ge=0, le=3)

    @property
    def total(self) -> int:
        return (
            self.topic_match
            + self.audience_match
            + self.intent_signal
            + self.recency
            + self.engagement
            + self.contactability
        )


class AnalyzedResult(BaseModel):
    name: str
    result_type: str
    platform: str
    url: str
    summary: str
    why_relevant: str
    evidence: str
    suggested_action: str
    action_rationale: str = ""
    confidence: str
    score_breakdown: ScoreBreakdown
    pain_point: str = ""

    @property
    def score(self) -> int:
        return self.score_breakdown.total

    @field_validator("evidence")
    @classmethod
    def evidence_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("evidence is required")
        return v


class ExportRow(BaseModel):
    rank: int
    name: str
    result_type: str
    platform: str
    url: str
    summary: str
    why_relevant: str
    evidence: str
    suggested_action: str
    confidence: str
    score: int

    @classmethod
    def from_analyzed(cls, rank: int, result: AnalyzedResult) -> "ExportRow":
        action = result.suggested_action
        if result.action_rationale:
            action = f"{action}: {result.action_rationale}"
        return cls(
            rank=rank,
            name=result.name,
            result_type=result.result_type,
            platform=result.platform,
            url=result.url,
            summary=result.summary,
            why_relevant=result.why_relevant,
            evidence=result.evidence,
            suggested_action=action,
            confidence=result.confidence,
            score=result.score,
        )


class CandidateAnalysis(BaseModel):
    """LLM output for a single candidate."""

    url: str
    name: str
    summary: str
    pain_point: str = ""
    why_relevant: str
    evidence: str
    suggested_action: SuggestedAction
    action_rationale: str = ""
    confidence: str
    score_breakdown: ScoreBreakdown
    include: bool = True


class BatchAnalysisResponse(BaseModel):
    results: list[CandidateAnalysis]
