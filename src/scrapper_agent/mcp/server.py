from pathlib import Path

from scrapper_agent.config import Settings, get_settings
from scrapper_agent.run_config import apply_run_config_to_settings, resolve_run_config
from scrapper_agent.export.csv_exporter import export_csv
from scrapper_agent.models.result import AnalyzedResult, ExportRow
from scrapper_agent.pipeline.runner import run_research
from scrapper_agent.planner.goal_parser import create_search_plan as build_search_plan, parse_goal
from scrapper_agent.search.tavily import TavilySearch

try:
    from fastmcp import FastMCP
except ImportError:  # pragma: no cover
    FastMCP = None  # type: ignore

mcp = FastMCP("scrapper-agent") if FastMCP else None


def _settings() -> Settings:
    return get_settings()


def _results_to_dicts(results: list[AnalyzedResult]) -> list[dict]:
    return [ExportRow.from_analyzed(i + 1, r).model_dump() for i, r in enumerate(results)]


if mcp is not None:

    @mcp.custom_route("/health", methods=["GET"])
    async def health(_request):  # type: ignore[no-untyped-def]
        from starlette.responses import JSONResponse

        return JSONResponse({"status": "ok"})

    @mcp.tool()
    def research_discover(
        goal: str,
        max_results: int | None = None,
        max_queries: int | None = None,
        results_per_query: int | None = None,
        export_path: str | None = None,
        time_range: str | None = None,
        recency_weight: float | None = None,
        analyze_batch_size: int | None = None,
        timeout: int | None = None,
        no_fetch: bool = False,
        model: str | None = None,
        llm_provider: str | None = None,
    ) -> dict:
        """Run full research pipeline: goal -> plan -> search -> analyze -> ranked results."""
        settings = _settings()
        run_config = resolve_run_config(
            settings,
            max_results=max_results,
            max_queries=max_queries,
            results_per_query=results_per_query,
            time_range=time_range,
            recency_rank_weight=recency_weight,
            no_fetch=no_fetch,
            request_timeout_seconds=timeout,
            analyze_batch_size=analyze_batch_size,
            llm_model=model,
            llm_provider=llm_provider,
        )
        apply_run_config_to_settings(settings, run_config)
        path = Path(export_path) if export_path else settings.data_dir / "results.csv"
        result = run_research(
            goal,
            settings,
            run_config=run_config,
            export_path=path,
            verbose=False,
        )
        return {
            "plan": result.plan.model_dump(),
            "results": _results_to_dicts(result.results),
            "export_path": str(result.export_path) if result.export_path else None,
            "count": len(result.results),
            "config": {
                "max_results": run_config.max_results,
                "max_queries": run_config.max_queries,
                "results_per_query": run_config.results_per_query,
                "time_range": run_config.time_range,
                "recency_rank_weight": run_config.recency_rank_weight,
            },
        }

    @mcp.tool()
    def parse_research_goal(goal: str) -> dict:
        """Parse natural-language goal into structured intent."""
        return parse_goal(goal, _settings()).model_dump()

    @mcp.tool(name="create_search_plan")
    def create_search_plan_tool(goal: str) -> dict:
        """Generate search plan from a natural-language goal."""
        parsed = parse_goal(goal, _settings())
        plan = build_search_plan(parsed, _settings())
        return plan.model_dump()

    @mcp.tool()
    def search_public_web(
        query: str,
        max_results: int = 5,
        time_range: str | None = None,
    ) -> list[dict]:
        """Run a single public web search query via Tavily."""
        settings = _settings()
        from scrapper_agent.pipeline.ranker import resolve_time_range

        tavily_range = resolve_time_range(None, settings, time_range)
        search = TavilySearch(
            settings.tavily_api_key,
            settings.request_timeout_seconds,
            time_range=tavily_range,
        )
        return [c.model_dump() for c in search.search(query, max_results=max_results)]

    @mcp.tool(name="analyze_candidates")
    def analyze_candidates_tool(goal_json: str, plan_json: str, candidates_json: str) -> list[dict]:
        """Score a batch of candidates with evidence. Pass JSON strings for goal, plan, candidates list."""
        import json

        from scrapper_agent.analyze.analyzer import analyze_candidates
        from scrapper_agent.models.candidate import RawCandidate
        from scrapper_agent.models.goal import ParsedGoal, SearchPlan

        goal = ParsedGoal.model_validate(json.loads(goal_json))
        plan = SearchPlan.model_validate(json.loads(plan_json))
        candidates = [RawCandidate.model_validate(c) for c in json.loads(candidates_json)]
        results = analyze_candidates(goal, plan, candidates, _settings())
        return _results_to_dicts(results)

    @mcp.tool()
    def export_research_results(results_json: str, path: str) -> str:
        """Write analyzed results to CSV. Pass JSON list of AnalyzedResult dicts."""
        import json

        from scrapper_agent.models.result import AnalyzedResult

        results = [AnalyzedResult.model_validate(r) for r in json.loads(results_json)]
        out = export_csv(results, Path(path))
        return str(out)


def run_server(transport: str = "sse", host: str = "0.0.0.0", port: int = 8000) -> None:
    if mcp is None:
        raise RuntimeError("fastmcp is not installed")
    if transport == "stdio":
        mcp.run(transport="stdio")
    elif transport == "sse":
        mcp.run(transport="sse", host=host, port=port)
    else:
        mcp.run(transport="streamable-http", host=host, port=port)
