import io
from typing import Any

import pandas as pd

from services.eval_metrics import evaluate_dataframe


class EvaluationService:
    def __init__(self, search_service=None):
        self.search_service = search_service

    async def process_evaluation(
        self,
        file_content: bytes,
        collection_id: str,
        top_k: int,
        threshold: float,
        rerank: bool = False,
    ) -> dict[str, Any]:
        df = pd.read_csv(io.BytesIO(file_content))
        search_service = self.search_service
        if search_service is None:
            from services.search_service import SearchService
            search_service = SearchService()

        async def search(query: str) -> dict:
            return await search_service.search(
                query=query,
                collection_id=collection_id,
                top_k=top_k,
                threshold=threshold,
                word_count_threshold=20,
                rerank=rerank,
            )

        return await evaluate_dataframe(df, search)
