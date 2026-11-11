import os
import uuid

import pytest

from app.contract_models import AppError
from app.contract_store import Store


def payload():
    return {"workspace_id": "legal-east", "contract_id": "CTR-401", "question": "Review termination obligations"}


def test_review_session_requires_clarification_and_persists_roundtrips():
    store = Store(os.environ["DATABASE_URL"])
    store.initialize()
    key = f"mrtr-{uuid.uuid4().hex}"
    request_id, fresh = store.create_request("demo-analyst", payload(), key, "trace-created")
    assert fresh is True
    duplicate_id, duplicate_fresh = store.create_request("demo-analyst", payload(), key, "trace-retry")
    assert duplicate_id == request_id
    assert duplicate_fresh is False
    assert store.request("demo-analyst", "legal-east", request_id)["state"] == "awaiting_clarification"

    with pytest.raises(AppError) as error:
        store.answer_clarification("demo-analyst", "legal-east", request_id, "turn-incomplete",
                                   {"review_goal": "termination"}, "trace-incomplete")
    assert error.value.category == "validation"

    with pytest.raises(AppError) as error:
        store.answer_clarification("demo-analyst", "legal-east", request_id, "turn-party-bad",
                                   {"review_goal": "termination exposure", "represented_party": "Unknown LLC"},
                                   "trace-party-bad")
    assert error.value.category == "validation"
    assert store.request("demo-analyst", "legal-east", request_id)["state"] == "awaiting_clarification"

    answers = {"review_goal": "termination exposure", "represented_party": "Northwind Labs, Inc."}
    analyzing, fresh = store.answer_clarification("demo-analyst", "legal-east", request_id, "turn-valid-0001",
                                                  answers, "trace-answer")
    assert fresh is True
    assert analyzing["state"] == "analyzing"
    assert store.request("demo-analyst", "legal-east", request_id)["state"] == "analyzing"
    store.finish_review("demo-analyst", "legal-east", request_id,
                        {"review_goal": "termination exposure", "clauses": []}, "trace-finished")
    completed = store.request("demo-analyst", "legal-east", request_id)
    assert completed["state"] == "review_ready"
    assert [turn["sequence"] for turn in completed["roundtrips"]] == [1, 2, 3, 4]
    replay, fresh = store.answer_clarification("demo-analyst", "legal-east", request_id, "turn-valid-0001",
                                                answers, "trace-replay")
    assert fresh is False
    assert replay["state"] == "review_ready"
    with pytest.raises(AppError) as error:
        store.answer_clarification("demo-analyst", "legal-east", request_id, "turn-valid-0001",
                                   {"review_goal": "changed", "represented_party": "Northwind Labs, Inc."},
                                   "trace-replay-changed")
    assert error.value.category == "conflict"
    with pytest.raises(AppError) as error:
        store.answer_clarification("demo-analyst", "legal-east", request_id, "turn-late-0002",
                                   {"review_goal": "more", "represented_party": "Northwind Labs, Inc."},
                                   "trace-late")
    assert error.value.category == "conflict"


def test_cancelled_session_cannot_advance():
    store = Store(os.environ["DATABASE_URL"])
    key = f"cancel-{uuid.uuid4().hex}"
    request_id, _ = store.create_request("demo-analyst", payload(), key, "trace-created")
    cancelled = store.cancel_request("demo-analyst", "legal-east", request_id, "trace-cancel")
    assert cancelled["state"] == "cancelled"
    with pytest.raises(AppError) as error:
        store.answer_clarification("demo-analyst", "legal-east", request_id, "turn-after-cancel",
                                   {"review_goal": "termination", "represented_party": "Northwind Labs, Inc."},
                                   "trace-after-cancel")
    assert error.value.category == "conflict"
