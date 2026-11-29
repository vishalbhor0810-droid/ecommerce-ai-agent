import pytest
from deepeval.metrics import ContextualPrecisionMetric, ContextualRecallMetric
from deepeval.test_case import LLMTestCase
from app.rag.retriever import RAGRetriever
from eval.groq_judge import GroqJudge

pytestmark = pytest.mark.llm
CASES = [
    ("What is the return policy?",
     "Customers can return eligible products within 7 days of delivery."),
    ("How long does a refund take?",
     "Refunds for card and net banking payments reflect within 5 to 7 business days after processing."),
    ("Can I cancel my order?",
     "An order can be cancelled only if it has not yet been processed for shipment."),
]
@pytest.fixture(scope="module")
def judge():
    return GroqJudge()


@pytest.fixture(scope="module")
def retriever():
    return RAGRetriever()

@pytest.mark.parametrize("question, expected", CASES)
def test_retriever_fetches_and_ranks_right_chunks(judge, retriever, question, expected):
    chunks = retriever.search(question, top_k=3)

    test_case = LLMTestCase(
        input=question,
        actual_output=expected,          # we're testing retrieval only, not the LLM's answer
        expected_output=expected,
        retrieval_context=[c["text"] for c in chunks],
    )

    recall = ContextualRecallMetric(threshold=0.7, model=judge)        # did we fetch the needed facts?
    precision = ContextualPrecisionMetric(threshold=0.7, model=judge)  # are relevant chunks ranked on top?
    recall.measure(test_case)
    precision.measure(test_case)

    assert recall.is_successful(), f"Recall failed: {recall.reason}"
    assert precision.is_successful(), f"Precision failed: {precision.reason}"