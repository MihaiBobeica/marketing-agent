from pydantic import BaseModel, Field


class RawCandidate(BaseModel):
    url: str
    title: str = ""
    platform: str = "Web"
    result_type: str = "page"
    author: str | None = None
    snippet: str = ""
    date: str | None = None
    engagement: str | None = None
    source_query: str = ""
    source_queries: list[str] = Field(default_factory=list)
