import asyncio
import json
from types import SimpleNamespace

import pytest
from mcp import types

import protocol_lab
from protocol_lab import exercise


def test_client_capabilities_and_completion():
    result = asyncio.run(exercise())
    assert result["is_error"] is False
    assert result["observed_client_methods"] == ["elicitation/create", "roots/list", "sampling/createMessage"]
    assert result["result"]["roots"] == ["file:///training"]
    assert result["result"]["side_effect"] is False
    assert result["completions"] == ["training-eu"]
    assert result["real_model_used"] is False


def test_decline_does_not_request_roots_or_sampling():
    result = asyncio.run(exercise(False))
    assert result["observed_client_methods"] == ["elicitation/create"]
    assert result["result"] == {"approved": False, "roots": [], "summary": "", "side_effect": False}


def test_expired_continuation_is_rejected(monkeypatch):
    protocol_lab.continuations.clear()
    monkeypatch.setattr(protocol_lab.time, "time", lambda: 100)
    initial = asyncio.run(protocol_lab.review_training_contract(SimpleNamespace(request_state=None)))
    monkeypatch.setattr(protocol_lab.time, "time", lambda: 131)
    context = SimpleNamespace(request_state=initial.request_state, input_responses={"confirm": types.ElicitResult(action="decline")})
    with pytest.raises(ValueError, match="expired or consumed"):
        asyncio.run(protocol_lab.review_training_contract(context))
    assert initial.request_state not in protocol_lab.continuations


def test_consumed_continuation_cannot_be_replayed():
    protocol_lab.continuations.clear()
    initial = asyncio.run(protocol_lab.review_training_contract(SimpleNamespace(request_state=None)))
    context = SimpleNamespace(request_state=initial.request_state, input_responses={"confirm": types.ElicitResult(action="decline")})
    result = asyncio.run(protocol_lab.review_training_contract(context))
    assert result.structured_content["approved"] is False
    with pytest.raises(ValueError, match="expired or consumed"):
        asyncio.run(protocol_lab.review_training_contract(context))


def test_actual_wire_trace_contains_two_continuations(tmp_path):
    trace = tmp_path / "wire.jsonl"
    assert asyncio.run(exercise(trace_path=trace))["is_error"] is False
    messages = [json.loads(line)["message"] for line in trace.read_text().splitlines()]
    pending = [message["result"] for message in messages if message.get("result", {}).get("resultType") == "input_required"]
    assert len(pending) == 2
    retries = [message for message in messages if message.get("method") == "tools/call" and "requestState" in message.get("params", {})]
    assert len(retries) == 2
    assert {message["params"]["requestState"] for message in retries} == {result["requestState"] for result in pending}