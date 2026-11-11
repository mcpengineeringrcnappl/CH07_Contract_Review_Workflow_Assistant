# Contract Review Workflow Assistant API

The live FastAPI contract is available in the [API Explorer](http://localhost:5180/api), [Swagger UI](http://localhost:5180/docs) and [OpenAPI JSON](http://localhost:5180/openapi.json). The direct backend is at `http://localhost:8007`.

Protected endpoints require `Authorization: Bearer <demo-token>`. Tokens are `demo-analyst`, `demo-counsel`, `demo-manager` and `demo-admin`; these are local fixtures, not production authentication. Mutations also require `X-Requested-With: contract-review-assistant`. Session creation requires an `Idempotency-Key`.

## HTTP operations

| Method | Path | Purpose | Access |
|---|---|---|---|
| GET | `/api/v1/health` | PostgreSQL readiness and MCP protocol metadata | Local health |
| GET | `/api/v1/demo-identities` | List synthetic identity labels and workspaces | Public local demo |
| GET | `/api/v1/session` | Resolve bearer identity | Authenticated |
| GET | `/api/v1/workspaces` | List authorized legal workspaces | Authenticated |
| GET | `/api/v1/contracts?workspace_id=...` | List synthetic contracts in authorized workspace | Authenticated, scoped |
| GET | `/api/v1/capabilities?workspace_id=...` | Discover live tools, contract resource and prompt | Authenticated, live SDK session |
| GET | `/api/v1/resources/contracts/{contract_id}?workspace_id=...` | Read a scoped MCP contract resource | Authenticated, scoped |
| POST | `/api/v1/requests` | Create session and elicit clarification | Authenticated, scoped, idempotency key |
| POST | `/api/v1/requests/{request_id}/roundtrips?workspace_id=...` | Submit a clarification turn and run review | Request owner/workspace, unique turn ID |
| GET | `/api/v1/requests/{request_id}?workspace_id=...` | Read state, transcript, result and MCP invocation records | Request owner/workspace |
| POST | `/api/v1/requests/{request_id}/cancel?workspace_id=...` | Cancel a session awaiting clarification | Request owner/workspace |
| GET | `/api/v1/history?workspace_id=...` | Read review sessions and audit events | Authenticated, scoped |
| POST | `/api/v1/requests/{request_id}/feedback` | Record helpful, incorrect or unsafe feedback | Request owner/workspace |
| GET | `/api/v1/admin/capabilities?workspace_id=...` | Inspect workspace capability policy | Synthetic administrator |
| PATCH | `/api/v1/admin/capabilities/{capability_id}?workspace_id=...&enabled=...` | Enable/disable a registered capability | Synthetic administrator |
| GET | `/api/v1/telemetry` | Read local HTTP/MCP counters | Synthetic administrator |

## Multi-round-trip session

`POST /api/v1/requests` accepts `workspace_id`, `contract_id` and an optional question. It creates an `awaiting_clarification` session and persists both the initial user turn and the assistant’s clarification request.

`POST /api/v1/requests/{request_id}/roundtrips?workspace_id=legal-east` accepts:

```json
{
  "turn_id": "clarification-turn-0001",
  "answers": {
    "review_goal": "Review termination rights and liability exposure",
    "represented_party": "Northwind Labs, Inc."
  }
}
```

Both answers must be non-empty, and the represented party must exactly match a party in the selected contract. The database locks the session during the transition. A repeated `turn_id` with identical answers returns the persisted session without invoking MCP again; reusing that ID with changed answers returns a conflict. The accepted turn advances the session to `analyzing`, invokes read-only context tools, then stores an assistant result in `review_ready`.

`POST /api/v1/requests/{request_id}/cancel?workspace_id=...` cancels a session that is still awaiting clarification. Completed and cancelled states cannot be advanced. A workflow interrupted during processing records a safe failure state and correlation reference.

## MCP capabilities

| Name | Type | Access | Behavior |
|---|---|---|---|
| `clarification_guide` | Tool | Read-only | Return required clarification fields |
| `clause_retrieval` | Tool | Read-only | Retrieve scoped clauses with contract version and provenance |
| `obligation_extraction` | Tool | Read-only | Return synthetic obligation candidates linked to clause IDs |
| `contract://{workspace_id}/contracts/{contract_id}` | Resource | Read-only | Return a workspace-scoped contract record and clauses |
| `guided_contract_review` | Prompt | Reviewed template | Guide bounded, source-linked review organization |

Errors use `{ "error": { "category", "message", "retryable", "correlation_id" } }`. Credentials, raw stack traces, confidential document contents and hidden prompts are never returned.
