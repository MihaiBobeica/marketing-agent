from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    tavily_api_key: str = ""
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    llm_provider: str = "openai"
    llm_model: str = "gpt-4o-mini"
    max_concurrent_fetches: int = 5
    request_timeout_seconds: int = 10
    mcp_host: str = "0.0.0.0"
    mcp_port: int = 8000
    data_dir: Path = Path("/data")

    max_results: int = 20
    max_queries: int = 10
    results_per_query: int = 5
    tavily_time_range: str | None = None
    recency_rank_weight: float = 0.0
    analyze_batch_size: int = 5


def get_settings() -> Settings:
    return Settings()
