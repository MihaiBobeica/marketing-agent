import json
from pathlib import Path
from typing import Annotated, Optional

import typer

from scrapper_agent.config import Settings, get_settings
from scrapper_agent.run_config import apply_run_config_to_settings, resolve_run_config
from scrapper_agent.pipeline.runner import run_research

app = typer.Typer(no_args_is_help=True, help="Research discovery agent")


def _settings() -> Settings:
    return get_settings()


@app.command()
def run(
    goal: Annotated[str, typer.Argument(help="Natural-language research goal")],
    export_path: Annotated[Optional[Path], typer.Option("--export", help="CSV export path")] = None,
    max_results: Annotated[
        Optional[int], typer.Option("--max-results", help="Max ranked results to return")
    ] = None,
    max_queries: Annotated[
        Optional[int], typer.Option("--max-queries", help="Max search queries from the plan")
    ] = None,
    results_per_query: Annotated[
        Optional[int], typer.Option("--results-per-query", help="Tavily hits per search query")
    ] = None,
    time_range: Annotated[
        Optional[str],
        typer.Option("--time-range", help="Recency filter: day, week, month, year"),
    ] = None,
    recency_weight: Annotated[
        Optional[float],
        typer.Option("--recency-weight", help="Ranking boost when a time window is active (default 0)"),
    ] = None,
    analyze_batch_size: Annotated[
        Optional[int],
        typer.Option("--analyze-batch-size", help="Candidates per LLM analysis batch"),
    ] = None,
    timeout: Annotated[
        Optional[int],
        typer.Option("--timeout", help="HTTP timeout in seconds for search/fetch"),
    ] = None,
    no_fetch: Annotated[bool, typer.Option("--no-fetch", help="Use search snippets only")] = False,
    model: Annotated[Optional[str], typer.Option("--model", help="LLM model override")] = None,
    llm_provider: Annotated[
        Optional[str], typer.Option("--llm-provider", help="LLM provider: openai or anthropic")
    ] = None,
    output_json: Annotated[Optional[Path], typer.Option("--output-json", help="Save full run JSON")] = None,
    verbose: Annotated[bool, typer.Option("--verbose", "-v", help="Show evidence + ranking criteria")] = False,
) -> None:
    """Run full research pipeline from a natural-language goal."""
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

    result = run_research(goal, settings, run_config=run_config, export_path=export_path, verbose=verbose)

    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "goal": result.goal.model_dump(),
            "plan": result.plan.model_dump(),
            "results": [r.model_dump() for r in result.results],
            "export_path": str(result.export_path) if result.export_path else None,
            "config": {
                "max_results": run_config.max_results,
                "max_queries": run_config.max_queries,
                "results_per_query": run_config.results_per_query,
                "time_range": run_config.time_range,
                "recency_rank_weight": run_config.recency_rank_weight,
                "no_fetch": run_config.no_fetch,
                "analyze_batch_size": run_config.analyze_batch_size,
            },
        }
        output_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        typer.echo(f"Wrote run JSON to {output_json}")


@app.command()
def mcp(
    transport: Annotated[str, typer.Option("--transport", help="sse, stdio, or streamable-http")] = "sse",
    host: Annotated[Optional[str], typer.Option("--host")] = None,
    port: Annotated[Optional[int], typer.Option("--port")] = None,
) -> None:
    """Start MCP server (SSE for Docker, stdio for local)."""
    from scrapper_agent.mcp.server import run_server

    settings = _settings()
    run_server(
        transport=transport,
        host=host or settings.mcp_host,
        port=port or settings.mcp_port,
    )


if __name__ == "__main__":
    app()
