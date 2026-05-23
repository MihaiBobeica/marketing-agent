from dataclasses import dataclass, field
from pathlib import Path

from rich.console import Console
from rich.table import Table

from scrapper_agent.analyze.analyzer import analyze_candidates
from scrapper_agent.collect.fetcher import PublicFetcher
from scrapper_agent.collect.metadata import infer_platform_and_type, is_login_wall
from scrapper_agent.config import Settings
from scrapper_agent.run_config import RunConfig
from scrapper_agent.export.csv_exporter import export_csv
from scrapper_agent.models.candidate import RawCandidate
from scrapper_agent.models.goal import ParsedGoal, SearchPlan
from scrapper_agent.models.result import AnalyzedResult
from scrapper_agent.pipeline.dedupe import dedupe_candidates
from scrapper_agent.pipeline.ranker import (
    filter_weak_results,
    query_time_range,
    rank_results,
    resolve_time_range,
)
from scrapper_agent.planner.goal_parser import create_search_plan, parse_goal
from scrapper_agent.search.tavily import TavilySearch


@dataclass
class RunResult:
    goal: ParsedGoal
    plan: SearchPlan
    candidates: list[RawCandidate] = field(default_factory=list)
    results: list[AnalyzedResult] = field(default_factory=list)
    export_path: Path | None = None


def run_research(
    goal_text: str,
    settings: Settings,
    *,
    run_config: RunConfig | None = None,
    export_path: Path | None = None,
    verbose: bool = False,
) -> RunResult:
    from scrapper_agent.run_config import resolve_run_config

    console = Console()
    config = run_config or resolve_run_config(settings)

    goal = parse_goal(goal_text, settings)
    plan = create_search_plan(goal, settings)
    tavily_range = resolve_time_range(goal.recency_window, settings, config.time_range)
    recency_weight = config.recency_rank_weight if tavily_range else 0.0

    _print_plan(console, plan, verbose, tavily_range, recency_weight, config)

    search = TavilySearch(
        settings.tavily_api_key,
        config.request_timeout_seconds,
        time_range=tavily_range,
    )
    raw_candidates: list[RawCandidate] = []
    for query in plan.queries[: config.max_queries]:
        hits = search.search(
            query,
            max_results=config.results_per_query,
            time_range=query_time_range(goal, query, tavily_range),
        )
        raw_candidates.extend(hits)

    candidates = dedupe_candidates(raw_candidates)
    candidates = _enrich_candidates(candidates, config.request_timeout_seconds, no_fetch=config.no_fetch)
    candidates = [c for c in candidates if not is_login_wall(c.title, c.snippet)]

    if not candidates:
        console.print("[yellow]No candidates found.[/yellow]")
        return RunResult(goal=goal, plan=plan)

    analyzed = analyze_candidates(
        goal, plan, candidates, settings, batch_size=config.analyze_batch_size
    )
    analyzed = filter_weak_results(analyzed)
    ranked = rank_results(
        analyzed,
        recency_weight=recency_weight,
        result_types=goal.result_types,
    )[: config.max_results]

    _print_results(console, ranked, verbose)

    result = RunResult(goal=goal, plan=plan, candidates=candidates, results=ranked)
    if export_path and ranked:
        result.export_path = export_csv(ranked, export_path)
        console.print(f"[green]Exported CSV to {result.export_path}[/green]")
    return result


def _enrich_candidates(
    candidates: list[RawCandidate],
    timeout_seconds: int,
    *,
    no_fetch: bool,
) -> list[RawCandidate]:
    enriched: list[RawCandidate] = []
    with PublicFetcher(timeout_seconds) as fetcher:
        for candidate in candidates:
            platform, result_type = infer_platform_and_type(candidate.url)
            candidate.platform = platform
            candidate.result_type = result_type
            if not no_fetch and len(candidate.snippet) < 120:
                extra = fetcher.fetch_snippet(candidate.url)
                if extra:
                    candidate.snippet = extra
            enriched.append(candidate)
    return enriched


def _print_plan(
    console: Console,
    plan: SearchPlan,
    verbose: bool,
    time_range: str | None,
    recency_weight: float,
    config: RunConfig,
) -> None:
    console.print("\n[bold]Search plan[/bold]")
    filter_label = f"last {time_range}" if time_range else "none (opt-in)"
    console.print(f"Recency filter: {filter_label}")
    console.print(
        f"Limits: max_queries={config.max_queries}, "
        f"results_per_query={config.results_per_query}, "
        f"max_results={config.max_results}, recency_weight={recency_weight}"
    )
    if plan.platforms:
        console.print(f"Platforms: {', '.join(plan.platforms)}")
    console.print("Queries:")
    for q in plan.queries:
        console.print(f"  - {q}")
    if verbose and plan.ranking_criteria:
        console.print("Ranking criteria:")
        for c in plan.ranking_criteria:
            console.print(f"  - {c}")


def _print_results(console: Console, results: list[AnalyzedResult], verbose: bool) -> None:
    if not results:
        console.print("[yellow]No ranked results after filtering.[/yellow]")
        return
    table = Table(title="Research results")
    table.add_column("Rank", style="cyan")
    table.add_column("Name")
    table.add_column("Platform")
    table.add_column("Score")
    table.add_column("Evidence" if verbose else "Summary")
    for i, r in enumerate(results, 1):
        detail = r.evidence if verbose else r.summary[:80]
        table.add_row(str(i), r.name[:40], r.platform, str(r.score), detail[:80])
    console.print(table)


def format_plan_text(plan: SearchPlan) -> str:
    lines = ["Platforms:", *[f"- {p}" for p in plan.platforms], "Queries:", *[f"- {q}" for q in plan.queries]]
    return "\n".join(lines)
