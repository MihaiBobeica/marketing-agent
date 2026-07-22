# Research Discovery Agent

Turn a research question into a search plan, discover relevant public-web sources, and rank the results with LLM-generated evidence.

Built as a reusable research pipeline rather than a one-off scraper. It can run from the CLI or expose its workflow through MCP for tools such as Cursor.

## Pipeline

`goal → search plan → public-web discovery → deduplication → LLM scoring → ranked evidence`

## Requirements

- Python 3.12+
- [Tavily](https://tavily.com/) API key
- OpenAI or Anthropic API key

## Quick start (Docker)

1. Copy env file and add keys:

```bash
cp .env.example .env
```

2. Start MCP server:

```bash
docker compose up -d --build
```

3. Connect Cursor MCP to:

```json
{
  "mcpServers": {
    "scrapper-agent": {
      "url": "http://localhost:8000/sse"
    }
  }
}
```

4. One-shot CLI run:

```bash
docker compose run --rm scrapper-agent run \
  "Find forum posts discussing remote team collaboration tools" \
  --export /data/results.csv \
  --max-results 20 \
  -v
```

Results appear in `./data/results.csv` on the host.

## Writing effective goals

Template:

```
Find [entity types] about [topic] for [audience] on [platforms].
Exclude [noise]. [Optional: from the last week / this month.]
```

Entity types the agent understands: profiles, students, people, organizations, events, posts, comments, communities, projects, pages.

| Intent | Example |
|--------|---------|
| Profiles | Find LinkedIn profiles of {role} interested in {topic}. Exclude recruiters. |
| Organizations | Find company pages for {topic} in {location}. |
| Posts | Find forum posts discussing {topic}. |
| Posts + time | Find recent forum posts about {topic} from the last week. |
| Mixed | Find {role} profiles and recent posts about {topic}. |
| Events | Find upcoming {event_type} in {location}. |

Use `-v` to inspect generated queries before trusting CSV output. If queries look too broad, add exclusions or entity types to your goal.

## Recency behavior

Recency is **opt-in**. With no time words in your goal and no `--time-range` flag:

- No Tavily date filter is applied
- Results are ranked by relevance, not age

When you do request recency (in the goal or via `--time-range`):

| Entity | Time filter | Rank boost |
|--------|-------------|------------|
| Profiles, people, orgs | No | No |
| Posts, comments, events | Yes | Yes |

Example: `--time-range week` filters post/comment/event queries when the goal also asks for profiles or orgs; profile-shaped queries (`site:linkedin.com/in`) are not date-filtered.

## Run command options

Secrets stay in `.env` (`TAVILY_API_KEY`, `OPENAI_API_KEY`). Everything else is set on the command:

| Flag | Description | Default if omitted |
|------|-------------|--------------------|
| `--export PATH` | CSV output path | none |
| `--max-results N` | Max ranked rows | 20 |
| `--max-queries N` | Search queries to run | 10 |
| `--results-per-query N` | Tavily hits per query | 5 |
| `--time-range` | `day`, `week`, `month`, `year` | none |
| `--recency-weight N` | Boost newer results when a time window is active | 0 |
| `--analyze-batch-size N` | Candidates per LLM batch | 5 |
| `--timeout N` | HTTP timeout in seconds | 10 |
| `--no-fetch` | Snippets only, skip page fetch | off |
| `--model` | LLM model | gpt-4o-mini |
| `--llm-provider` | `openai` or `anthropic` | openai |
| `--output-json PATH` | Save full run JSON | none |
| `-v` / `--verbose` | Show evidence in table | off |

```bash
scrapper-agent run --help
```

## Local development

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
scrapper-agent run "your goal" --export data/results.csv -v
scrapper-agent mcp --transport stdio
```

## MCP tools

| Tool | Description |
|------|-------------|
| `research_discover` | Full pipeline |
| `parse_research_goal` | Goal → structured intent |
| `create_search_plan` | Goal → search plan |
| `search_public_web` | Single Tavily query |
| `analyze_candidates_tool` | Score a batch |
| `export_research_results` | Write CSV |

## Architecture

- **LLM:** parse goal, generate search plan, analyze and score candidates
- **Code:** Tavily search, public fetch, dedupe, rank, CSV export
- **Entry points:** Typer CLI (`run`, `mcp`) and Docker Compose

## Tests

```bash
pip install -e ".[dev]"
pytest
```
