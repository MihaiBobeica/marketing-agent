from scrapper_agent.config import Settings
from scrapper_agent.models.goal import ParsedGoal
from scrapper_agent.models.result import AnalyzedResult

TIMELY_TYPES = frozenset({"post", "comment", "event"})


def rank_results(
    results: list[AnalyzedResult],
    *,
    recency_weight: float = 0.0,
    result_types: list[str] | None = None,
) -> list[AnalyzedResult]:
    types = set(result_types or [])
    timely_only = bool(types) and types <= TIMELY_TYPES

    def sort_key(result: AnalyzedResult) -> tuple[float, int, int]:
        breakdown = result.score_breakdown
        boost = recency_weight if recency_weight and (timely_only or result.result_type in TIMELY_TYPES) else 0.0
        weighted = breakdown.total + breakdown.recency * boost
        return (weighted, breakdown.total, breakdown.recency)

    return sorted(results, key=sort_key, reverse=True)


def filter_weak_results(results: list[AnalyzedResult]) -> list[AnalyzedResult]:
    return [
        r
        for r in results
        if r.score_breakdown.topic_match >= 2 and r.evidence.strip()
    ]


def resolve_time_range(
    goal_window: str | None,
    settings: Settings,
    override: str | None = None,
) -> str | None:
    """CLI override > parsed goal > settings; null = no Tavily date filter."""
    for value in (override, goal_window, settings.tavily_time_range):
        if value:
            normalized = _normalize_time_range(value)
            if normalized:
                return normalized
    return None


def query_time_range(goal: ParsedGoal, query: str, active: str | None) -> str | None:
    """Apply date filter to timely queries only when the goal mixes entity types."""
    if not active:
        return None
    types = set(goal.result_types)
    if types and types <= TIMELY_TYPES:
        return active
    return active if _is_timely_query(query) else None


def _is_timely_query(query: str) -> bool:
    q = query.lower()
    if "linkedin.com/in" in q or "linkedin.com/company" in q or "linkedin.com/school" in q:
        return False
    return True


def _normalize_time_range(value: str) -> str | None:
    normalized = value.strip().lower()
    aliases = {"d": "day", "w": "week", "m": "month", "y": "year"}
    if normalized in aliases:
        return aliases[normalized]
    if normalized in {"day", "week", "month", "year"}:
        return normalized
    return None
