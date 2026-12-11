import pandas as pd
import pytest

from services.eval_metrics import (
    build_eval_query,
    evaluate_dataframe,
    found_pages,
    score_pages,
    select_misses,
)
from services.evaluation_service import EvaluationService


def test_build_eval_query_uses_only_disclosure_requirement():
    assert build_eval_query("  Describe Scope 1 emissions  ") == "Describe Scope 1 emissions"


def test_build_eval_query_rejects_blank_requirement():
    with pytest.raises(ValueError):
        build_eval_query("  ")


def test_score_pages_counts_duplicate_hits_and_unique_expected_pages():
    score_hit, score_find = score_pages([2, 5], [5, 9, 5])
    assert score_hit == pytest.approx(2 / 3)
    assert score_find == pytest.approx(0.5)


def test_found_pages_skips_non_numeric_page():
    pages = found_pages([
        {"metadata": {"page": "4"}},
        {"metadata": {"page": "n/a"}},
        {"metadata": {"page": 9}},
    ])
    assert pages == [4, 9]


def test_select_misses_prefers_complete_misses_and_keeps_order():
    results = [
        {"id": "a", "score_find": 0.0},
        {"id": "b", "score_find": 0.5},
        {"id": "c", "score_find": 0.0},
    ]
    assert [row["id"] for row in select_misses(results, limit=2)] == ["a", "c"]


def test_select_misses_excludes_perfect_rows():
    results = [
        {"id": "a", "score_find": 1.0},
        {"id": "b", "score_find": 0.5},
    ]
    assert [row["id"] for row in select_misses(results)] == ["b"]


async def test_evaluate_dataframe_does_not_send_labeled_text():
    seen = []

    async def fake_search(query):
        seen.append(query)
        return {"results": [{"text": "chunk", "score": 0.8, "metadata": {"page": "9"}}]}

    df = pd.DataFrame([
        {
            "ID": "E1",
            "Disclosure Requirement": "Describe Scope 1 emissions",
            "Corresponding Text": "gold paragraph on page 4",
            "Page Number": "4",
            "Compliance Status": "Partial",
        }
    ])
    report = await evaluate_dataframe(df, fake_search)
    assert seen == ["Describe Scope 1 emissions"]
    assert report["results"][0]["query"] == "Describe Scope 1 emissions"
    assert report["results"][0]["score_find"] == 0
    assert report["misses"][0]["id"] == "E1"
    assert report["misses"][0]["found_pages"] == [9]
    assert report["average_scores"]["score_find"] == 0
    assert report["total_queries"] == 1


async def test_evaluate_dataframe_rejects_missing_columns():
    async def fake_search(query):
        raise AssertionError("search should not run")

    df = pd.DataFrame([{"ID": "E1", "Disclosure Requirement": "x"}])
    with pytest.raises(ValueError, match="Page Number"):
        await evaluate_dataframe(df, fake_search)


async def test_process_evaluation_passes_rerank_flag():
    captured = {}

    class FakeSearch:
        async def search(self, query, collection_id, top_k, threshold, word_count_threshold, rerank):
            captured["rerank"] = rerank
            captured["query"] = query
            return {"results": [{"text": "p", "score": 0.9, "metadata": {"page": "4"}}]}

    service = EvaluationService(search_service=FakeSearch())
    csv_bytes = (
        "ID,Disclosure Requirement,Corresponding Text,Page Number,Compliance Status\n"
        "E1,Describe Scope 1 emissions,gold paragraph,4,\n"
    ).encode()
    report = await service.process_evaluation(csv_bytes, "col", 5, 0.7, rerank=True)
    assert captured == {"rerank": True, "query": "Describe Scope 1 emissions"}
    assert report["results"][0]["score_find"] == 1
    assert report["results"][0]["compliance_status"] is None
    assert report["misses"] == []
