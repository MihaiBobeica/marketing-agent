from enum import Enum

from pydantic import BaseModel, Field


class ResultType(str, Enum):
    POST = "post"
    PROFILE = "profile"
    COMMUNITY = "community"
    PROJECT = "project"
    PAGE = "page"


class SuggestedAction(str, Enum):
    COMMENT = "comment"
    CONNECT = "connect"
    DM = "dm"
    JOIN_COMMUNITY = "join_community"
    CONTACT_MODERATOR = "contact_moderator"
    SAVE_LEAD = "save_lead"
    IGNORE_WEAK_MATCH = "ignore_weak_match"


class ParsedGoal(BaseModel):
    target_audience: list[str] = Field(default_factory=list)
    pain_point: str = ""
    platforms: list[str] = Field(default_factory=list)
    result_types: list[str] = Field(default_factory=list)
    location: str | None = None
    language: str | None = None
    desired_count: int = 20
    exclusion_criteria: list[str] = Field(default_factory=list)
    recency_window: str | None = None
    raw_goal: str = ""


class SearchPlan(BaseModel):
    platforms: list[str] = Field(default_factory=list)
    queries: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    synonyms: list[str] = Field(default_factory=list)
    inclusion_criteria: list[str] = Field(default_factory=list)
    exclusion_criteria: list[str] = Field(default_factory=list)
    ranking_criteria: list[str] = Field(default_factory=list)
