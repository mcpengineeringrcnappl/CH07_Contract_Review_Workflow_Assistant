import asyncio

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