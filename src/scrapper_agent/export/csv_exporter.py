import csv
from pathlib import Path

from scrapper_agent.models.result import AnalyzedResult, ExportRow


COLUMNS = [
    "Rank",
    "Name / Title",
    "Type",
    "Platform",
    "URL",
    "Summary",
    "Why relevant",
    "Evidence",
    "Suggested action",
    "Confidence",
    "Score",
]


def export_csv(results: list[AnalyzedResult], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = [ExportRow.from_analyzed(i + 1, r) for i, r in enumerate(results)]
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(COLUMNS)
        for row in rows:
            writer.writerow(
                [
                    row.rank,
                    row.name,
                    row.result_type,
                    row.platform,
                    row.url,
                    row.summary,
                    row.why_relevant,
                    row.evidence,
                    row.suggested_action,
                    row.confidence,
                    row.score,
                ]
            )
    return path
