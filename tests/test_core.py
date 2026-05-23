import pytest

from scrapper_agent.collect.metadata import infer_platform_and_type, normalize_url
from scrapper_agent.export.csv_exporter import COLUMNS, export_csv
from scrapper_agent.models.candidate import RawCandidate
from scrapper_agent.models.result import AnalyzedResult, ScoreBreakdown
from scrapper_agent.pipeline.dedupe import dedupe_candidates
from scrapper_agent.pipeline.ranker import (
    filter_weak_results,
    query_time_range,
    rank_results,
    resolve_time_range,
)
from scrapper_agent.models.goal import ParsedGoal


def test_normalize_url_strips_tracking():
    url = "https://Reddit.com/r/test/comments/abc/?utm_source=google&ref=1"
    assert normalize_url(url) == "https://reddit.com/r/test/comments/abc"


def test_dedupe_merges_source_queries():
    a = RawCandidate(url="https://example.com/a", snippet="short", source_query="q1")
    b = RawCandidate(url="https://example.com/a?utm_source=x", snippet="longer snippet", source_query="q2")
    merged = dedupe_candidates([a, b])
    assert len(merged) == 1
    assert set(merged[0].source_queries) == {"q1", "q2"}
    assert merged[0].snippet == "longer snippet"


def test_infer_platform_reddit_post():
    platform, rtype = infer_platform_and_type("https://reddit.com/r/ai/comments/abc/title")
    assert platform == "Reddit"
    assert rtype == "post"


def test_infer_platform_linkedin_profile():
    platform, rtype = infer_platform_and_type("https://linkedin.com/in/jane-doe")
    assert platform == "LinkedIn"
    assert rtype == "profile"


def test_filter_weak_results():
    strong = AnalyzedResult(
        name="A",
        result_type="post",
        platform="Reddit",
        url="https://example.com",
        summary="s",
        why_relevant="w",
        evidence="quote here",
        suggested_action="comment",
        confidence="high",
        score_breakdown=ScoreBreakdown(
            topic_match=4,
            audience_match=3,
            intent_signal=3,
            recency=2,
            engagement=1,
            contactability=2,
        ),
    )
    weak = strong.model_copy(update={"score_breakdown": ScoreBreakdown(
        topic_match=1,
        audience_match=1,
        intent_signal=1,
        recency=0,
        engagement=0,
        contactability=0,
    )})
    filtered = filter_weak_results([strong, weak])
    assert len(filtered) == 1
    assert filtered[0].name == "A"


def test_rank_results_descending():
    low = AnalyzedResult(
        name="low",
        result_type="post",
        platform="Web",
        url="https://a.com",
        summary="s",
        why_relevant="w",
        evidence="e",
        suggested_action="save_lead",
        confidence="low",
        score_breakdown=ScoreBreakdown(
            topic_match=2, audience_match=2, intent_signal=2,
            recency=1, engagement=1, contactability=1,
        ),
    )
    high = low.model_copy(update={"name": "high", "score_breakdown": ScoreBreakdown(
        topic_match=5, audience_match=5, intent_signal=5,
        recency=3, engagement=3, contactability=3,
    )})
    ranked = rank_results([low, high])
    assert ranked[0].name == "high"


def test_rank_results_favors_recency_on_tie():
    base = ScoreBreakdown(
        topic_match=4, audience_match=3, intent_signal=3,
        recency=1, engagement=2, contactability=2,
    )
    older = AnalyzedResult(
        name="older",
        result_type="post",
        platform="Web",
        url="https://a.com",
        summary="s",
        why_relevant="w",
        evidence="e",
        suggested_action="comment",
        confidence="medium",
        score_breakdown=base,
    )
    newer = older.model_copy(
        update={
            "name": "newer",
            "score_breakdown": ScoreBreakdown(
                topic_match=4, audience_match=3, intent_signal=3,
                recency=3, engagement=2, contactability=2,
            ),
        }
    )
    ranked = rank_results([older, newer], recency_weight=2.0)
    assert ranked[0].name == "newer"


def test_resolve_run_config_from_cli_overrides():
    from scrapper_agent.config import Settings
    from scrapper_agent.run_config import resolve_run_config

    settings = Settings(max_results=20, max_queries=10)
    config = resolve_run_config(
        settings,
        max_results=5,
        max_queries=2,
        results_per_query=3,
        time_range="week",
        recency_rank_weight=3.0,
    )
    assert config.max_results == 5
    assert config.max_queries == 2
    assert config.results_per_query == 3
    assert config.time_range == "week"
    assert config.recency_rank_weight == 3.0


def test_resolve_time_range_priority():
    from scrapper_agent.config import Settings

    settings = Settings(tavily_time_range="month")
    assert resolve_time_range(None, settings, "week") == "week"
    assert resolve_time_range("year", settings, None) == "year"
    assert resolve_time_range(None, settings, None) == "month"

    no_default = Settings()
    assert resolve_time_range(None, no_default, None) is None


def test_query_time_range_mixed():
    goal = ParsedGoal(result_types=["profile", "post"])
    assert query_time_range(goal, "site:reddit.com topic", "week") == "week"
    assert query_time_range(goal, 'site:linkedin.com/in "person"', "week") is None
    assert query_time_range(goal, "site:reddit.com topic", None) is None


def test_query_time_range_timely_only():
    goal = ParsedGoal(result_types=["post"])
    assert query_time_range(goal, 'site:linkedin.com/in "person"', "week") == "week"


def test_rank_results_skips_recency_boost_for_profiles():
    profile = AnalyzedResult(
        name="profile",
        result_type="profile",
        platform="LinkedIn",
        url="https://linkedin.com/in/x",
        summary="s",
        why_relevant="w",
        evidence="e",
        suggested_action="connect",
        confidence="high",
        score_breakdown=ScoreBreakdown(
            topic_match=4, audience_match=4, intent_signal=3,
            recency=0, engagement=2, contactability=3,
        ),
    )
    post = profile.model_copy(
        update={
            "name": "post",
            "result_type": "post",
            "url": "https://reddit.com/r/x",
            "score_breakdown": ScoreBreakdown(
                topic_match=4, audience_match=3, intent_signal=3,
                recency=3, engagement=2, contactability=2,
            ),
        }
    )
    older_post = post.model_copy(
        update={
            "name": "older_post",
            "score_breakdown": ScoreBreakdown(
                topic_match=5, audience_match=5, intent_signal=5,
                recency=0, engagement=2, contactability=2,
            ),
        }
    )
    ranked = rank_results(
        [profile, post, older_post],
        recency_weight=2.0,
        result_types=["profile", "post"],
    )
    assert ranked[0].name == "post"
    assert ranked[1].name == "older_post"
    assert ranked[2].name == "profile"


def test_export_csv_columns(tmp_path):
    result = AnalyzedResult(
        name="Test Post",
        result_type="post",
        platform="Reddit",
        url="https://reddit.com/r/x",
        summary="About AI tools",
        why_relevant="Matches workspace topic",
        evidence='"On-topic discussion quote"',
        suggested_action="comment",
        confidence="high",
        score_breakdown=ScoreBreakdown(
            topic_match=4, audience_match=3, intent_signal=4,
            recency=2, engagement=2, contactability=2,
        ),
    )
    path = export_csv([result], tmp_path / "out.csv")
    text = path.read_text(encoding="utf-8-sig")
    assert COLUMNS[0] in text
    assert "Test Post" in text
    assert "On-topic discussion quote" in text


def test_analyzed_result_rejects_empty_evidence():
    with pytest.raises(ValueError):
        AnalyzedResult(
            name="X",
            result_type="post",
            platform="Web",
            url="https://x.com",
            summary="s",
            why_relevant="w",
            evidence="   ",
            suggested_action="ignore_weak_match",
            confidence="low",
            score_breakdown=ScoreBreakdown(
                topic_match=2, audience_match=2, intent_signal=2,
                recency=1, engagement=1, contactability=1,
            ),
        )
