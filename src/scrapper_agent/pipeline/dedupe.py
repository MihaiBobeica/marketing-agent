from scrapper_agent.collect.metadata import normalize_url
from scrapper_agent.models.candidate import RawCandidate


def dedupe_candidates(candidates: list[RawCandidate]) -> list[RawCandidate]:
    merged: dict[str, RawCandidate] = {}
    for candidate in candidates:
        if not candidate.url:
            continue
        key = normalize_url(candidate.url)
        if key in merged:
            existing = merged[key]
            queries = set(existing.source_queries or [existing.source_query])
            queries.add(candidate.source_query)
            existing.source_queries = sorted(q for q in queries if q)
            if len(candidate.snippet) > len(existing.snippet):
                existing.snippet = candidate.snippet
            if not existing.title and candidate.title:
                existing.title = candidate.title
        else:
            copy = candidate.model_copy(deep=True)
            copy.url = key
            if not copy.source_queries:
                copy.source_queries = [copy.source_query] if copy.source_query else []
            merged[key] = copy
    return list(merged.values())
