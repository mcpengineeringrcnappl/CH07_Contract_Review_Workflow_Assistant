import asyncio
import logging
import os
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .contract_adapter import MCPAdapter
from .contract_agent import ContractReviewAgent
from .contract_domain import CONTRACTS, IDENTITIES, LIVE_PROTOCOL_VERSION, WORKSPACES, authorize
from .contract_models import AppError, ClarificationTurnInput, FeedbackInput, ReviewRequestInput
from .contract_store import Store
from .contract_telemetry import Telemetry

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
LOGGER = logging.getLogger("contract.api")
BEARER = HTTPBearer(auto_error=False)


def create_app(store=None, adapter=None, agent=None):
    store = store or Store(os.environ.get("DATABASE_URL", "postgresql://legal:legal@localhost/legal"))
    telemetry = Telemetry()
    adapter = adapter or MCPAdapter(store, telemetry)
    agent = agent or ContractReviewAgent(adapter)

    @asynccontextmanager
    async def lifespan(_app):
        store.initialize()
        yield
        telemetry.shutdown()

    app = FastAPI(title="Contract Review Workflow Assistant API", version="1.0.0",
                  description="Chapter 7 synthetic legal operations sandbox with persisted multi-round-trip clarification, scoped clause retrieval and counsel-reviewed obligation candidates.",
                  lifespan=lifespan)
    app.state.store, app.state.adapter, app.state.agent = store, adapter, agent

    def safe_error(error: AppError, request: Request):
        trace = getattr(request.state, "trace", uuid.uuid4().hex)
        LOGGER.warning("request_error category=%s status=%s trace=%s", error.category, error.status, trace)
        return JSONResponse({"error": {"category": error.category, "message": error.message,
                                        "retryable": error.retryable, "correlation_id": trace}},
                            status_code=error.status,
                            headers={"X-Correlation-ID": trace, "Cache-Control": "no-store"})

    @app.middleware("http")
    async def trace_and_write_policy(request: Request, call_next):
        request.state.trace = uuid.uuid4().hex
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            allowed = {"http://localhost:5180", "http://127.0.0.1:5180", "http://localhost:8007", "http://127.0.0.1:8007"}
            origin = request.headers.get("origin")
            if origin and origin not in allowed:
                return safe_error(AppError("permission_denied", "Unapproved browser origin.", 403), request)
            if request.headers.get("x-requested-with") != "contract-review-assistant":
                return safe_error(AppError("permission_denied", "The contract-review mutation marker is required.", 403), request)
        started = time.monotonic()
        with telemetry.tracer.start_as_current_span("http.request") as span:
            context = span.get_span_context()
            if context.is_valid:
                request.state.trace = f"{context.trace_id:032x}"
            try:
                response = await call_next(request)
            except AppError as error:
                return safe_error(error, request)
            elapsed = round((time.monotonic() - started) * 1000)
            route = getattr(request.scope.get("route"), "path", "unmatched")
            span.set_attributes({"http.request.method": request.method, "http.route": route,
                                 "http.response.status_code": response.status_code})
            telemetry.record_request(route, request.method, response.status_code, elapsed)
            LOGGER.info("http_request method=%s route=%s status=%s duration_ms=%s trace=%s",
                        request.method, route, response.status_code, elapsed, request.state.trace)
            response.headers["X-Correlation-ID"] = request.state.trace
            response.headers["Cache-Control"] = "no-store"
            return response

    @app.exception_handler(AppError)
    async def app_error(request: Request, error: AppError):
        return safe_error(error, request)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, _error: RequestValidationError):
        return safe_error(AppError("validation", "Check the workspace, contract and clarification turn.", 422), request)

    def principal(credentials: HTTPAuthorizationCredentials | None = Depends(BEARER)) -> str:
        token = credentials.credentials if credentials and credentials.scheme.lower() == "bearer" else None
        if token not in IDENTITIES:
            raise AppError("authentication_required", "Select a synthetic legal-services identity to continue.", 401)
        return token

    def identity(actor: str = Depends(principal)) -> str:
        return actor

    def write_header(value: str = Header(..., alias="X-Requested-With", description="Required mutation marker. Literal value contract-review-assistant.")):
        return value

    @app.get("/api/v1/demo-identities", tags=["Identity"], summary="List synthetic legal-services identities")
    async def demo_identities():
        return {"identities": [{"token": token, **details} for token, details in IDENTITIES.items()],
                "mode": "Local synthetic picker only; not production authentication."}

    @app.get("/api/v1/session", tags=["Identity"], summary="Read the authenticated synthetic identity")
    async def session(actor: str = Depends(identity)):
        return IDENTITIES[actor]

    @app.get("/api/v1/workspaces", tags=["Legal context"], summary="List authorized legal workspaces")
    async def workspaces(actor: str = Depends(identity)):
        return {"workspaces": [WORKSPACES[key] for key in IDENTITIES[actor]["workspaces"]]}

    @app.get("/api/v1/contracts", tags=["Legal context"], summary="List synthetic contracts in an authorized workspace")
    async def contracts(workspace_id: str, actor: str = Depends(identity)):
        authorize(actor, workspace_id)
        return {"contracts": [contract for contract in CONTRACTS.values() if contract["workspace_id"] == workspace_id]}

    @app.get("/api/v1/capabilities", tags=["MCP"], summary="Discover tools, resource and prompt from the initialized contract MCP server")
    async def capabilities(workspace_id: str, request: Request, actor: str = Depends(identity)):
        authorize(actor, workspace_id)
        return {"capabilities": await adapter.catalogue(actor, workspace_id, request.state.trace)}

    @app.get("/api/v1/resources/contracts/{contract_id}", tags=["MCP"], summary="Read an authorized contract MCP resource")
    async def contract_resource(contract_id: str, workspace_id: str, request: Request, actor: str = Depends(identity)):
        authorize(actor, workspace_id)
        return await adapter.read_resource(actor, workspace_id, contract_id, request.state.trace)

    @app.post("/api/v1/requests", tags=["Review sessions"], summary="Create a persisted contract review session and elicit clarification")
    async def create_request(body: ReviewRequestInput, request: Request,
                             idempotency_key: str = Header(min_length=8, max_length=100, alias="Idempotency-Key"),
                             actor: str = Depends(identity), _write_header: str = Depends(write_header)):
        authorize(actor, body.workspace_id)
        request_id, _fresh = store.create_request(actor, body.model_dump(mode="json"), idempotency_key, request.state.trace)
        return store.request(actor, body.workspace_id, request_id)

    @app.post("/api/v1/requests/{request_id}/roundtrips", tags=["Review sessions"], summary="Submit clarification answers and advance the persisted workflow")
    async def advance_request(request_id: str, body: ClarificationTurnInput, request: Request,
                              workspace_id: str, actor: str = Depends(identity),
                              _write_header: str = Depends(write_header)):
        record, fresh = store.answer_clarification(actor, workspace_id, request_id, body.turn_id,
                                                   body.answers, request.state.trace)
        if not fresh:
            return record
        try:
            result = await agent.run(actor, workspace_id, record["contract_id"], request_id,
                                     record["clarification_answers"], request.state.trace)
            store.finish_review(actor, workspace_id, request_id, result, request.state.trace)
        except asyncio.CancelledError:
            store.fail_review(actor, workspace_id, request_id,
                              {"category": "request_cancelled", "message": "Review processing was cancelled.", "retryable": True},
                              request.state.trace)
            raise
        except AppError as error:
            store.fail_review(actor, workspace_id, request_id,
                              {"category": error.category, "message": error.message, "retryable": error.retryable},
                              request.state.trace)
            raise
        return store.request(actor, workspace_id, request_id)

    @app.get("/api/v1/requests/{request_id}", tags=["Review sessions"], summary="Read review state, round trips, result and tool invocations")
    async def request_detail(request_id: str, workspace_id: str, actor: str = Depends(identity)):
        return store.request(actor, workspace_id, request_id)

    @app.post("/api/v1/requests/{request_id}/cancel", tags=["Review sessions"], summary="Cancel a session awaiting clarification")
    async def cancel_request(request_id: str, workspace_id: str, request: Request,
                             actor: str = Depends(identity), _write_header: str = Depends(write_header)):
        return store.cancel_request(actor, workspace_id, request_id, request.state.trace)

    @app.get("/api/v1/history", tags=["History"], summary="Read actor-scoped review sessions and audit events")
    async def history(workspace_id: str, actor: str = Depends(identity)):
        return store.history(actor, workspace_id)

    @app.post("/api/v1/requests/{request_id}/feedback", tags=["Feedback"], summary="Rate a review or flag an incorrect or unsafe result")
    async def feedback(request_id: str, body: FeedbackInput, actor: str = Depends(identity),
                       _write_header: str = Depends(write_header)):
        if body.rating != "helpful" and not body.reason.strip():
            raise AppError("validation", "A reason is required for incorrect or unsafe feedback.", 422)
        store.feedback(request_id, actor, body.workspace_id, body.rating, body.reason)
        return {"status": "recorded"}

    @app.get("/api/v1/admin/capabilities", tags=["Administration"], summary="Read workspace capability policy")
    async def admin_capabilities(workspace_id: str, actor: str = Depends(identity)):
        if actor != "demo-admin":
            raise AppError("permission_denied", "Capability administration requires the synthetic administrator.", 403)
        authorize(actor, workspace_id)
        return {"capabilities": [{"name": name, "enabled": enabled}
                                  for name, enabled in store.capabilities(workspace_id, True).items()]}

    @app.patch("/api/v1/admin/capabilities/{capability_id}", tags=["Administration"], summary="Enable or disable a registered MCP capability")
    async def set_capability(capability_id: str, workspace_id: str, enabled: bool, request: Request,
                             actor: str = Depends(identity), _write_header: str = Depends(write_header)):
        authorize(actor, workspace_id)
        store.set_capability(workspace_id, capability_id, enabled, actor, request.state.trace)
        return {"status": "updated"}

    @app.get("/api/v1/health", tags=["Operations"], summary="Check PostgreSQL readiness and MCP protocol metadata")
    async def health():
        store.ready()
        return {"status": "ready", "database_engine": "PostgreSQL", "protocol_version": LIVE_PROTOCOL_VERSION,
                "mcp_sdk": "2.3.0", "orchestration": "LangChain + LangGraph", "mode": "synthetic-local-demo"}

    @app.get("/api/v1/telemetry", tags=["Operations"], summary="Read local OpenTelemetry counters as an administrator")
    async def metrics(actor: str = Depends(identity)):
        if actor != "demo-admin":
            raise AppError("permission_denied", "Telemetry inspection requires the synthetic administrator.", 403)
        return telemetry.snapshot()

    return app


app = create_app()
