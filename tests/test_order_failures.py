
import json

import pytest

from app.agent import nodes
from app.tools import mcp_client

MADE_UP_ANSWER="Your order has been shipped and will arrive on 3rd december"


def final_answer(llm_answer, order_id="ORD1002"):
    """
    Run the real check_order tool, then the real finalize node,
    and return the answer the customer would actually receive.
    """
    _, order_result = nodes.check_order(order_id)

    state = {
        "messages": [{"role": "assistant", "content": llm_answer}],
        "tools_used": ["check_order"],
        "retrieved_context": [],
        "order_results": [order_result],
    }

    return json.loads(nodes.finalize_node(state)["answer"])["answer"]


def fake_mcp(behaviour):
    """
    Replace the real MCP call. `behaviour` is either an exception
    to raise or a dict to return as the server's response.
    """
    def _fake(order_id):
        if isinstance(behaviour, Exception):
            raise behaviour
        return behaviour
    return _fake


def test_mcp_timeout_sends_unavailable_message(monkeypatch):
    monkeypatch.setattr(mcp_client, "_check_order_with_retry", fake_mcp(TimeoutError()))

    answer = final_answer(MADE_UP_ANSWER)

    assert "temporarily unavailable" in answer
    assert "December" not in answer


def test_mcp_server_crash_sends_unavailable_message(monkeypatch):
    monkeypatch.setattr(mcp_client, "_check_order_with_retry", fake_mcp(RuntimeError("MCP tool error")))

    answer = final_answer(MADE_UP_ANSWER)

    assert "temporarily unavailable" in answer
    assert "December" not in answer


def test_order_not_found_sends_not_found_message(monkeypatch):
    not_found = {"found": False, "order_id": "ORD9999", "message": "Order not found."}
    monkeypatch.setattr(mcp_client, "_check_order_with_retry", fake_mcp(not_found))

    answer = final_answer(MADE_UP_ANSWER, order_id="ORD9999")

    assert "not found" in answer.lower()
    assert "December" not in answer


def test_invalid_order_id_never_calls_server(monkeypatch):
    monkeypatch.setattr(mcp_client, "_check_order_with_retry", fake_mcp(AssertionError("server was called")))

    answer = final_answer(MADE_UP_ANSWER, order_id="12345")

    assert "Invalid order ID format" in answer


SHIPPED_ORDER = {"found": True, "order_id": "ORD1002", "status": "Shipped",
                 "amount": 3270.0, "escalation_score": 0.2}


def test_found_order_with_made_up_date_is_blocked(monkeypatch):
    monkeypatch.setattr(mcp_client, "_check_order_with_retry", fake_mcp(SHIPPED_ORDER))

    answer = final_answer("Your order ORD1002 is Shipped and will arrive on 3 December.")

    assert answer == nodes.UNVERIFIED_ANSWER


def test_found_order_with_correct_answer_is_allowed(monkeypatch):
    monkeypatch.setattr(mcp_client, "_check_order_with_retry", fake_mcp(SHIPPED_ORDER))

    good_answer = "Your order ORD1002 is Shipped. The order amount is ₹3,270."
    answer = final_answer(good_answer)

    assert answer.startswith(good_answer)