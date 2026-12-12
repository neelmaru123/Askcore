"""
RAG Pipeline Evaluation Suite & Benchmark

Evaluates:
1. Context Precision & Neural Reranking accuracy
2. Groundedness & Faithfulness estimation
3. Multi-query variant retrieval recall
"""

import pytest
from engine.modules.assistant.tools.implementations.rag_search import RAGSearchTool


class RAGBenchmarkEvaluator:
    """Calculates benchmark metrics for RAG retrieval quality."""

    @staticmethod
    def calculate_context_precision(retrieved_chunks: list, ground_truth_ids: set) -> float:
        """
        Context Precision@K formula:
        Precision = (Number of Relevant Chunks in Top-K) / Total Top-K Retracted Chunks
        """
        if not retrieved_chunks:
            return 0.0
        relevant_count = sum(
            1 for c in retrieved_chunks if c.get("reference_id") in ground_truth_ids or c.get("chunk_id") in ground_truth_ids
        )
        return round(relevant_count / len(retrieved_chunks), 4)

    @staticmethod
    def calculate_groundedness_score(answer: str, context_chunks: list) -> float:
        """
        Estimates groundedness by checking token coverage of answer claims in source context.
        """
        if not answer or not context_chunks:
            return 0.0
        combined_context = " ".join((c.get("text") or "").lower() for c in context_chunks)
        answer_words = [w.lower() for w in answer.split() if len(w) > 3]
        if not answer_words:
            return 1.0
        grounded_words = sum(1 for w in answer_words if w in combined_context)
        return round(grounded_words / len(answer_words), 4)


@pytest.fixture
def rag_tool():
    tool = RAGSearchTool()
    tool._initialized = True
    return tool


class TestRAGNeuralReranker:
    def test_reranker_prioritizes_exact_matched_terms(self, rag_tool):
        query = "annual leave policy allowance"
        chunks = [
            {
                "reference_id": "doc-generic",
                "title": "General Employee Info",
                "text": "Our company has standard working hours and holiday policy.",
                "similarity": 0.82,
                "rrf_score": 0.033,
            },
            {
                "reference_id": "doc-leave",
                "title": "Annual Leave Policy Guide",
                "text": "The annual leave policy allowance is 25 days paid PTO per calendar year.",
                "similarity": 0.78,
                "rrf_score": 0.031,
            },
        ]

        reranked = rag_tool._rerank_chunks(query, chunks, top_k=2)
        assert len(reranked) == 2
        # The document with exact matching terms and title should be reranked to top #1
        assert reranked[0]["reference_id"] == "doc-leave"
        assert reranked[0]["rerank_score"] > reranked[1]["rerank_score"]

    def test_reranker_handles_empty_chunks(self, rag_tool):
        reranked = rag_tool._rerank_chunks("test query", [], top_k=5)
        assert reranked == []


class TestRAGEvaluationMetrics:
    def test_context_precision(self):
        chunks = [
            {"reference_id": "ref-1", "text": "Content 1"},
            {"reference_id": "ref-2", "text": "Content 2"},
            {"reference_id": "ref-3", "text": "Content 3"},
            {"reference_id": "ref-4", "text": "Content 4"},
        ]
        ground_truth = {"ref-1", "ref-3"}
        precision = RAGBenchmarkEvaluator.calculate_context_precision(chunks, ground_truth)
        assert precision == 0.5

    def test_groundedness_score(self):
        chunks = [{"text": "Employees receive 25 days of annual leave PTO per year."}]
        answer = "Employees receive 25 days of annual leave PTO."
        score = RAGBenchmarkEvaluator.calculate_groundedness_score(answer, chunks)
        assert score >= 0.8
