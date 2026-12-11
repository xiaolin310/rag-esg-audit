from services.rerank_service import get_rerank_service, recall_limit, rerank_results


def test_recall_limit_is_four_times_top_k_and_at_least_20():
    assert recall_limit(3) == 20
    assert recall_limit(10) == 40


def test_rerank_orders_by_cross_encoder_and_keeps_cosine_score():
    results = [
        {"text": "low", "score": 0.95, "metadata": {"page": "1"}},
        {"text": "high", "score": 0.4, "metadata": {"page": "2"}},
    ]

    def score_pairs(pairs):
        assert pairs == [("q", "low"), ("q", "high")]
        return [0.1, 0.9]

    ranked = rerank_results("q", results, top_k=1, score_pairs=score_pairs)
    assert ranked == [{
        "text": "high",
        "score": 0.4,
        "metadata": {"page": "2"},
        "rerank_score": 0.9,
    }]
    assert "rerank_score" not in results[1]


def test_rerank_empty_results_does_not_score():
    def score_pairs(pairs):
        raise AssertionError("should not score")

    assert rerank_results("q", [], top_k=3, score_pairs=score_pairs) == []


def test_rerank_service_is_process_singleton_and_lazy():
    service = get_rerank_service()
    assert service is get_rerank_service()
    assert service._model is None
