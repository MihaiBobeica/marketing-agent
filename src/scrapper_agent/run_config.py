from dataclasses import dataclass

from scrapper_agent.config import Settings


@dataclass
class RunConfig:
    """Runtime parameters for a research run (CLI/MCP overrides env defaults)."""

    max_results: int
    max_queries: int
    results_per_query: int
    time_range: str | None
    recency_rank_weight: float
    no_fetch: bool
    request_timeout_seconds: int
    analyze_batch_size: int
    llm_model: str | None = None
    llm_provider: str | None = None


def resolve_run_config(
    settings: Settings,
    *,
    max_results: int | None = None,
    max_queries: int | None = None,
    results_per_query: int | None = None,
    time_range: str | None = None,
    recency_rank_weight: float | None = None,
    no_fetch: bool = False,
    request_timeout_seconds: int | None = None,
    analyze_batch_size: int | None = None,
    llm_model: str | None = None,
    llm_provider: str | None = None,
) -> RunConfig:
    return RunConfig(
        max_results=max_results if max_results is not None else settings.max_results,
        max_queries=max_queries if max_queries is not None else settings.max_queries,
        results_per_query=results_per_query if results_per_query is not None else settings.results_per_query,
        time_range=time_range,
        recency_rank_weight=(
            recency_rank_weight if recency_rank_weight is not None else settings.recency_rank_weight
        ),
        no_fetch=no_fetch,
        request_timeout_seconds=(
            request_timeout_seconds
            if request_timeout_seconds is not None
            else settings.request_timeout_seconds
        ),
        analyze_batch_size=(
            analyze_batch_size if analyze_batch_size is not None else settings.analyze_batch_size
        ),
        llm_model=llm_model,
        llm_provider=llm_provider,
    )


def apply_run_config_to_settings(settings: Settings, config: RunConfig) -> Settings:
    """Apply per-run LLM overrides without mutating unrelated fields."""
    if config.llm_model:
        settings.llm_model = config.llm_model
    if config.llm_provider:
        settings.llm_provider = config.llm_provider
    settings.request_timeout_seconds = config.request_timeout_seconds
    settings.recency_rank_weight = config.recency_rank_weight
    return settings
