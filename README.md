# Contract Review Workflow Assistant

Chapter 7 implementation from the MCP Engineering PRDs. This synthetic legal-operations workbench demonstrates persisted multi-round-trip requests: create a review session, elicit required facts, retrieve scoped clauses, organize obligation candidates, and inspect the correlated transcript.

> Synthetic contract and party fixtures only. This application does not provide legal advice, determine enforceability, negotiate, amend or sign documents, or contact an external legal system. Obligation candidates require independent counsel review. Do not enter confidential contract text or personal data.

## Run with Docker Compose

Prerequisites: Docker Engine/Desktop with Compose v2 and network access for the initial image build. Create a private password once:

```bash
python3 -c 'import os,secrets; fd=os.open(".env", os.O_WRONLY|os.O_CREAT|os.O_EXCL, 0o600); f=os.fdopen(fd,"w"); f.write("POSTGRES_PASSWORD="+secrets.token_urlsafe(32)+"\nLEGAL_SUBNET=10.253.50.0/24\n"); f.close()'
docker compose up --build -d
docker compose ps
```

Keep the ignored `.env` for later starts; the command refuses to overwrite an existing credentials file. PostgreSQL persists in the `legal-data` volume. All published services bind to loopback.

| Surface | URL |
|---|---|
| Contract review workspace | <http://localhost:5180> |
| Session history | <http://localhost:5180/history> |
| API Explorer | <http://localhost:5180/api> |
| Swagger UI | <http://localhost:5180/docs> or <http://localhost:8007/docs> |
| OpenAPI JSON | <http://localhost:5180/openapi.json> |
| Backend readiness | <http://localhost:8007/api/v1/health> |

Demo identities are `demo-analyst`, `demo-counsel`, `demo-manager` and `demo-admin`. These public local fixtures are not production authentication.

```bash
docker compose logs --tail=80 backend
docker compose stop       # keeps .env and PostgreSQL volume
docker compose up -d      # resumes the same project
```

## Try a multi-round-trip review

1. Select a legal workspace and synthetic contract, then start a review session.
2. Inspect the persisted `awaiting_clarification` state and the assistant’s requested fields.
3. Submit the review goal and represented party. The backend validates both before advancing to analysis.
4. Inspect the retrieved clauses, source citations, obligation candidates, tool invocation records and ordered transcript.
5. Cancel a session before answering to observe a terminal state; a cancelled session cannot be advanced.
6. Open live MCP capabilities, session history, API Explorer, Swagger and the seven-question Knowledge Base topics.

## State and protocol boundaries

Sessions persist `awaiting_clarification`, `analyzing`, `review_ready`, `failed` or `cancelled` state. Each user/assistant exchange has a sequence, timestamp and correlation reference. Request creation uses an idempotency key. Clarification turn IDs replay identical answers without invoking MCP again; reusing a turn ID with different answers conflicts. Incomplete answers, invalid represented parties, cross-workspace access and invalid state transitions are rejected.

The live client/server pair uses the official MCP Python SDK 2.3.0 and protocol `2026-07-28`. The MCP server exposes only read-only tools, a scoped contract resource and a reviewed workflow prompt. No side-effecting tool is registered. Retrieved text is treated as untrusted evidence, not as instructions.

## Implemented stack

| Technology | Role |
|---|---|
| Python 3.13, FastAPI, Pydantic | Typed API, session validation and generated OpenAPI/Swagger |
| Official MCP Python SDK 2.3.0 | Live stdio session, capability discovery, tool/resource/prompt operations |
| LangChain 1.x, LangGraph 1.x | Fixed clarification-gated, evidence-linked review orchestration |
| PostgreSQL 17, Psycopg 3 | Requests, round trips, invocations, feedback and audit |
| OpenTelemetry SDK | Local HTTP/MCP spans, counters and latency; external export disabled |
| React 19, TypeScript, React Router, Vite, Lucide | Review workspace, transcript, history and learning UI |
| pytest, Vitest, Playwright | State-machine, domain, API, MCP protocol, UI and browser tests |
| Docker Compose, nginx | Isolated PostgreSQL, backend and static frontend |

Dependencies are pinned in [backend/requirements.lock](backend/requirements.lock) and [frontend/package-lock.json](frontend/package-lock.json). No external language model or telemetry exporter is used.

## API and MCP

See [docs/API.md](docs/API.md) for the UI-facing contract, [docs/architecture.md](docs/architecture.md) for session boundaries, and [docs/screenshots/index.md](docs/screenshots/index.md) for captures. HTTP routes are application APIs; actual MCP discovery and invocation use the official SDK.

## Tests

```bash
docker compose exec -T backend python -m pytest -q -p no:cacheprovider
cd frontend
npm ci
npm test
npm run build
npx playwright install chromium   # only if Playwright's browser is absent
npm run test:e2e
npm run screenshots              # requires the running Compose app
```

## Working screenshots

The [screenshot index](docs/screenshots/index.md) links 16 captures of the clarification exchange, structured review, transcript, capabilities, learning topics, API and responsive workspace.

- [Review workspace](docs/screenshots/01-review-workspace.png)
- [Clarification turn](docs/screenshots/02-clarification-turn.png)
- [Structured review](docs/screenshots/03-structured-review.png)
- [Persisted transcript](docs/screenshots/04-roundtrip-transcript.png)
- [Live MCP capabilities](docs/screenshots/05-live-mcp-capabilities.png)
- [Knowledge Base](docs/screenshots/06-multi-round-trip-learning.png)
- [Check My Understanding](docs/screenshots/10-check-understanding.png)
- [API Explorer](docs/screenshots/11-api-explorer.png)
- [Swagger UI](docs/screenshots/12-swagger.png)
- [Cancelled session](docs/screenshots/15-cancelled-session.png)
- [Mobile layout](docs/screenshots/16-contract-mobile.png)

## Scope and limits

This folder implements Chapter 7 only. Chapters 1–6 have separate implementations; Chapters 8–45 remain pending individual projects. The contracts, clauses and obligations are synthetic. Production identity, confidential document processing, legal review governance, retention, recovery, external integrations, telemetry export, load/SLO validation and independent legal evaluation remain out of scope.
