from fastapi.testclient import TestClient

from app.contract_api import create_app


class FakeStore:
    def initialize(self):
        pass

    def ready(self):
        pass

    def create_request(self, actor, payload, key, trace):
        return "request-test-0001", True

    def request(self, actor, workspace, request_id):
        return {"id": request_id, "actor": actor, "workspace_id": workspace,
                "contract_id": "CTR-401", "state": "awaiting_clarification",
                "next_questions": [{"field": "review_goal"}], "roundtrips": []}


class FakeAdapter:
    async def catalogue(self, actor, workspace, trace):
        return [{"id": "clause_retrieval", "name": "clause_retrieval", "kind": "tool"}]


class FakeAgent:
    pass


def headers(token="demo-analyst"):
    return {"Authorization": f"Bearer {token}", "X-Requested-With": "contract-review-assistant"}


def test_create_request_returns_persisted_clarification_state():
    with TestClient(create_app(store=FakeStore(), adapter=FakeAdapter(), agent=FakeAgent())) as client:
        response = client.post("/api/v1/requests", headers={**headers(), "Idempotency-Key": "review-test-0001"},
                               json={"workspace_id": "legal-east", "contract_id": "CTR-401", "question": "Review termination"})
        assert response.status_code == 200
        assert response.json()["state"] == "awaiting_clarification"
        assert response.json()["next_questions"][0]["field"] == "review_goal"


def test_contract_listing_enforces_workspace_scope():
    with TestClient(create_app(store=FakeStore(), adapter=FakeAdapter(), agent=FakeAgent())) as client:
        response = client.get("/api/v1/contracts?workspace_id=legal-west", headers=headers("demo-analyst"))
        assert response.status_code == 403
        assert response.json()["error"]["category"] == "permission_denied"
