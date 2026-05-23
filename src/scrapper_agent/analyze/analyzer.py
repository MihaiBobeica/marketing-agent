import json

from scrapper_agent.config import Settings
from scrapper_agent.llm.client import LLMClient, load_prompt
from scrapper_agent.models.candidate import RawCandidate
from scrapper_agent.models.goal import ParsedGoal, SearchPlan
from scrapper_agent.models.result import AnalyzedResult, BatchAnalysisResponse, CandidateAnalysis


def analyze_candidates(
    goal: ParsedGoal,
    plan: SearchPlan,
    candidates: list[RawCandidate],
    settings: Settings,
    batch_size: int = 5,
) -> list[AnalyzedResult]:
    client = LLMClient(settings)
    system = load_prompt("analyze_score.txt")
    analyzed: list[AnalyzedResult] = []

    for i in range(0, len(candidates), batch_size):
        batch = candidates[i : i + batch_size]
        payload = {
            "goal": goal.model_dump(),
            "plan": plan.model_dump(),
            "candidates": [c.model_dump() for c in batch],
        }
        user = json.dumps(payload, indent=2)
        response = client.complete_json(system, user, BatchAnalysisResponse)
        by_url = {c.url: c for c in batch}
        for item in response.results:
            if not item.include:
                continue
            candidate = by_url.get(item.url)
            if candidate is None:
                continue
            try:
                analyzed.append(_to_analyzed_result(item, candidate))
            except ValueError:
                continue
    return analyzed


def _to_analyzed_result(item: CandidateAnalysis, candidate: RawCandidate) -> AnalyzedResult:
    return AnalyzedResult(
        name=item.name or candidate.title or candidate.url,
        result_type=candidate.result_type,
        platform=candidate.platform,
        url=candidate.url,
        summary=item.summary,
        why_relevant=item.why_relevant,
        evidence=item.evidence,
        suggested_action=item.suggested_action.value,
        action_rationale=item.action_rationale,
        confidence=item.confidence,
        score_breakdown=item.score_breakdown,
        pain_point=item.pain_point,
    )
