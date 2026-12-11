from typing import Any, Awaitable, Callable

import pandas as pd

REQUIRED_EVAL_COLUMNS = ("ID", "Disclosure Requirement", "Page Number")


def build_eval_query(requirement: Any) -> str:
    text = "" if requirement is None else str(requirement).strip()
    if not text or text.lower() == "nan":
        raise ValueError("Disclosure Requirement is empty")
    return text


def parse_expected_pages(page_numbers: Any) -> list[int]:
    return [
        int(part.strip())
        for part in str(page_numbers).split(",")
        if part.strip().isdigit()
    ]


def found_pages(results: list[dict]) -> list[int]:
    pages = []
    for result in results:
        raw = (result.get("metadata") or {}).get("page")
        text = "" if raw is None else str(raw).strip()
        if text.isdigit():
            pages.append(int(text))
    return pages


def score_pages(expected_pages: list[int], found: list[int]) -> tuple[float, float]:
    if not expected_pages:
        raise ValueError("expected_pages is empty")
    expected = set(expected_pages)
    hits = sum(1 for page in found if page in expected)
    score_hit = hits / len(found) if found else 0.0
    score_find = len(set(found) & expected) / len(expected)
    return score_hit, score_find


def select_misses(results: list[dict], limit: int = 2) -> list[dict]:
    candidates = [
        (index, row) for index, row in enumerate(results)
        if row.get("score_find", 0) < 1
    ]
    candidates.sort(key=lambda pair: (pair[1].get("score_find", 0), pair[0]))
    return [row for _, row in candidates[:limit]]


def _optional_text(value: Any) -> str | None:
    if value is None or pd.isna(value):
        return None
    return str(value)


async def evaluate_dataframe(
    df: pd.DataFrame,
    search: Callable[[str], Awaitable[dict]],
) -> dict:
    missing = [column for column in REQUIRED_EVAL_COLUMNS if column not in df.columns]
    if missing:
        raise ValueError(f"missing columns: {', '.join(missing)}")

    results = []
    for _, row in df.iterrows():
        try:
            query = build_eval_query(row["Disclosure Requirement"])
        except ValueError:
            continue
        expected = parse_expected_pages(row["Page Number"])
        if not expected:
            continue
        search_response = await search(query)
        pages = found_pages(search_response.get("results", []))
        score_hit, score_find = score_pages(expected, pages)
        results.append({
            "id": str(row["ID"]),
            "requirement": query,
            "query": query,
            "expected_pages": expected,
            "found_pages": pages,
            "score_hit": score_hit,
            "score_find": score_find,
            "compliance_status": _optional_text(row.get("Compliance Status")),
        })

    if not results:
        raise ValueError("No valid queries found in the CSV file")
    count = len(results)
    return {
        "results": results,
        "misses": select_misses(results),
        "average_scores": {
            "score_hit": sum(row["score_hit"] for row in results) / count,
            "score_find": sum(row["score_find"] for row in results) / count,
        },
        "total_queries": count,
    }
