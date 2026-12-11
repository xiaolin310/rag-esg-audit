from functools import lru_cache
from typing import Callable

RERANK_MODEL = "BAAI/bge-reranker-base"


def recall_limit(top_k: int) -> int:
    return max(top_k * 4, 20)


def rerank_results(
    query: str,
    results: list[dict],
    top_k: int,
    score_pairs: Callable[[list[tuple[str, str]]], list[float]],
) -> list[dict]:
    if not results:
        return []
    scores = score_pairs([(query, item["text"]) for item in results])
    ranked = [
        {**item, "rerank_score": float(score)}
        for item, score in zip(results, scores)
    ]
    ranked.sort(key=lambda item: item["rerank_score"], reverse=True)
    return ranked[:top_k]


class RerankService:
    def __init__(self, model_name: str = RERANK_MODEL):
        self.model_name = model_name
        self._model = None

    def score_pairs(self, pairs: list[tuple[str, str]]) -> list[float]:
        if not pairs:
            return []
        if self._model is None:
            from sentence_transformers import CrossEncoder
            self._model = CrossEncoder(self.model_name)
        return [float(score) for score in self._model.predict(pairs)]


@lru_cache(maxsize=1)
def get_rerank_service() -> RerankService:
    return RerankService()
