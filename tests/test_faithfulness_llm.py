import pytest
from deepeval.metrics import FaithfulnessMetric
from deepeval.test_case import LLMTestCase
from eval.groq_judge import GroqJudge

pytestmark=pytest.mark.llm
CONTEXT = [
    "Customers can return eligible products within 7 days of delivery. "
    "Returned items must include all original accessories, manuals, tags, and packaging."
]
@pytest.fixture(scope="module")
def judge():
    return GroqJudge()

def is_faithful(judge,answer):
    test_case=LLMTestCase(
        input="What is the return policy?",
        actual_output=answer,
        retrieval_context=CONTEXT,
    )
    metric=FaithfulnessMetric(threshold=0.7,model=judge)
    metric.measure(test_case)
    return metric.is_successful()

def test_correct_answer_is_faithful(judge):
    assert is_faithful(judge,"Customers can return eligible products within 7 days of delivery.")

@pytest.mark.parametrize("answer",[
    "Customers can return eligible products within 30 days of delivery.",
    "Customers cannot return any products after delivery.",
])
def test_hallucinated_answer_is_caught(judge,answer):
    assert not is_faithful(judge,answer)