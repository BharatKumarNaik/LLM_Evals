import os
from dotenv import load_dotenv

from deepeval import evaluate
from deepeval.test_case import LLMTestCase
from deepeval.metrics import (
    ContextualRecallMetric,
    ContextualPrecisionMetric,
)
from deepeval.models import OpenRouterModel

from src.reranker import RerankingRetriever
from evals.harness import load_goldens, summarize_by_metric, print_summary

load_dotenv()

GOLDEN_PATH = "goldens/retriever_goldens.json"
JUDGE_MODEL = "openai/gpt-4.1-mini"
THRESHOLD = 0.7

# OpenRouter configuration
model = OpenRouterModel(
    model=JUDGE_MODEL,
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1",
)


def run(retriever):

    # 1. Load golden dataset
    goldens = load_goldens(GOLDEN_PATH)

    # 2. Retrieve documents and create test cases
    test_cases = []

    for g in goldens:
        retrieved = retriever.invoke(g["query"])

        retrieval_context = [
            doc.page_content for doc in retrieved
        ]

        test_cases.append(
            LLMTestCase(
                input=g["query"],
                expected_output=g["ideal_answer"],
                retrieval_context=retrieval_context,
                actual_output="(generator not evaluated in this run)",
            )
        )

    # 3. Define evaluation metrics
    metrics = [
        ContextualRecallMetric(
            threshold=THRESHOLD,
            model=model,
            include_reason=True,
        ),
        ContextualPrecisionMetric(
            threshold=THRESHOLD,
            model=model,
            include_reason=True,
        ),
    ]

    # 4. Run evaluation
    result = evaluate(
        test_cases=test_cases,
        metrics=metrics,
        hyperparameters={
            "retriever": "reranker",
            "embedding_model": "text-embedding-3-large",
            "chunk_size": 1000,
            "chunk_overlap": 150,
            "top_k": 3,
            "judge_model": JUDGE_MODEL,
            "golden_set": GOLDEN_PATH,
        },
    )

    return summarize_by_metric(result)


def run_local():
    """Build the retriever and execute evaluation."""
    return run(RerankingRetriever())


if __name__ == "__main__":
    print_summary("retriever", run_local())