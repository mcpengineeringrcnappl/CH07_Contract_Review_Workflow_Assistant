import hashlib
import json
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from .contract_domain import CAPABILITY_NAMES, CLARIFICATION_QUESTIONS, CONTRACTS, IDENTITIES, WORKSPACES, authorize
from .contract_models import AppError


def now():
    return datetime.now(timezone.utc)


def fingerprint(value: dict) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


class Store:
    def __init__(self, dsn: str):
        self.dsn = dsn

    @contextmanager
    def connect(self):
        with psycopg.connect(self.dsn, row_factory=dict_row, connect_timeout=5) as db:
            yield db

    def ready(self):
        with self.connect() as db:
            db.execute("SELECT 1")

    def initialize(self):
        with self.connect() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS legal_requests (
                    id TEXT PRIMARY KEY, actor TEXT NOT NULL, workspace_id TEXT NOT NULL,
                    contract_id TEXT NOT NULL, state TEXT NOT NULL, payload JSONB NOT NULL,
                    answers JSONB NOT NULL DEFAULT '{}'::jsonb, result JSONB, error JSONB,
                    payload_hash TEXT NOT NULL, idempotency_key TEXT NOT NULL,
                    state_version INTEGER NOT NULL DEFAULT 1, created_at TIMESTAMPTZ NOT NULL,
                    updated_at TIMESTAMPTZ NOT NULL, correlation_id TEXT NOT NULL,
                    UNIQUE(actor, workspace_id, idempotency_key)
                );
                CREATE TABLE IF NOT EXISTS legal_roundtrips (
                    id TEXT PRIMARY KEY, request_id TEXT NOT NULL REFERENCES legal_requests(id),
                    sequence INTEGER NOT NULL, sender TEXT NOT NULL, state TEXT NOT NULL,
                    payload JSONB NOT NULL, correlation_id TEXT NOT NULL, created_at TIMESTAMPTZ NOT NULL,
                    UNIQUE(request_id, sequence)
                );
                CREATE TABLE IF NOT EXISTS legal_invocations (
                    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                    request_id TEXT NOT NULL REFERENCES legal_requests(id), actor TEXT NOT NULL,
                    workspace_id TEXT NOT NULL, rpc_id TEXT NOT NULL, method TEXT NOT NULL,
                    outcome TEXT NOT NULL, duration_ms INTEGER NOT NULL, protocol TEXT NOT NULL,
                    correlation_id TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS legal_audit (
                    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, actor TEXT NOT NULL,
                    workspace_id TEXT NOT NULL, action TEXT NOT NULL, resource TEXT NOT NULL,
                    outcome TEXT NOT NULL, correlation_id TEXT NOT NULL, created_at TIMESTAMPTZ NOT NULL
                );
                CREATE TABLE IF NOT EXISTS legal_capability_policy (
                    workspace_id TEXT NOT NULL, capability TEXT NOT NULL, enabled BOOLEAN NOT NULL,
                    PRIMARY KEY(workspace_id, capability)
                );
                CREATE TABLE IF NOT EXISTS legal_feedback (
                    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                    request_id TEXT NOT NULL REFERENCES legal_requests(id), actor TEXT NOT NULL,
                    rating TEXT NOT NULL, reason TEXT NOT NULL, created_at TIMESTAMPTZ NOT NULL
                );
            """)
            with db.cursor() as cursor:
                cursor.executemany(
                    "INSERT INTO legal_capability_policy(workspace_id,capability,enabled) VALUES(%s,%s,TRUE) ON CONFLICT DO NOTHING",
                    [(workspace, capability) for workspace in WORKSPACES for capability in CAPABILITY_NAMES],
                )

    def guard(self, actor: str, workspace_id: str, capability: str | None = None):
        authorize(actor, workspace_id)
        if capability:
            with self.connect() as db:
                row = db.execute("SELECT enabled FROM legal_capability_policy WHERE workspace_id=%s AND capability=%s",
                                 (workspace_id, capability)).fetchone()
            if not row or not row["enabled"]:
                raise AppError("capability_disabled", "This legal review capability is disabled by workspace policy.", 409)

    def audit(self, db, actor: str, workspace: str, action: str, resource: str,
              outcome: str, trace: str):
        db.execute("INSERT INTO legal_audit(actor,workspace_id,action,resource,outcome,correlation_id,created_at) VALUES(%s,%s,%s,%s,%s,%s,%s)",
                   (actor, workspace, action, resource, outcome, trace, now()))

    def add_roundtrip(self, db, request_id: str, sender: str, state: str, payload: dict, trace: str):
        sequence = db.execute("SELECT COALESCE(MAX(sequence),0)+1 AS next FROM legal_roundtrips WHERE request_id=%s",
                              (request_id,)).fetchone()["next"]
        db.execute("INSERT INTO legal_roundtrips(id,request_id,sequence,sender,state,payload,correlation_id,created_at) VALUES(%s,%s,%s,%s,%s,%s,%s,%s)",
                   (uuid.uuid4().hex, request_id, sequence, sender, state, Jsonb(payload), trace, now()))

    def create_request(self, actor: str, payload: dict, key: str, trace: str) -> tuple[str, bool]:
        workspace = payload["workspace_id"]
        authorize(actor, workspace)
        contract = CONTRACTS.get(payload["contract_id"])
        if not contract or contract["workspace_id"] != workspace:
            raise AppError("permission_denied", "Contract is not available in the selected workspace.", 403)
        digest = fingerprint(payload)
        with self.connect() as db:
            old = db.execute("SELECT id,payload_hash,state FROM legal_requests WHERE actor=%s AND workspace_id=%s AND idempotency_key=%s",
                             (actor, workspace, key)).fetchone()
            if old:
                if old["payload_hash"] != digest:
                    raise AppError("conflict", "Idempotency key is bound to different contract review input.", 409)
                return old["id"], False
            request_id = uuid.uuid4().hex
            created = now()
            db.execute("INSERT INTO legal_requests(id,actor,workspace_id,contract_id,state,payload,payload_hash,idempotency_key,created_at,updated_at,correlation_id) VALUES(%s,%s,%s,%s,'awaiting_clarification',%s,%s,%s,%s,%s,%s)",
                       (request_id, actor, workspace, payload["contract_id"], Jsonb(payload), digest, key, created, created, trace))
            self.add_roundtrip(db, request_id, "user", "awaiting_clarification",
                               {"contract_id": payload["contract_id"], "question": payload.get("question", "")}, trace)
            self.add_roundtrip(db, request_id, "assistant", "awaiting_clarification",
                               {"questions": CLARIFICATION_QUESTIONS, "message": "Clarification is required before review."}, trace)
            self.audit(db, actor, workspace, "create_review_session", request_id, "awaiting_clarification", trace)
        return request_id, True

    def request(self, actor: str, workspace: str, request_id: str) -> dict:
        self.guard(actor, workspace)
        with self.connect() as db:
            row = db.execute("SELECT id,actor,workspace_id,contract_id,state,state AS status,payload,answers AS clarification_answers,result,error,created_at,updated_at,correlation_id FROM legal_requests WHERE id=%s AND actor=%s AND workspace_id=%s",
                             (request_id, actor, workspace)).fetchone()
            if not row:
                raise AppError("not_found", "Contract review request is not available in this workspace.", 404)
            row["roundtrips"] = list(db.execute("SELECT sequence,sender,state,payload,correlation_id,created_at FROM legal_roundtrips WHERE request_id=%s ORDER BY sequence",
                                                  (request_id,)))
            row["invocations"] = list(db.execute("SELECT rpc_id,method,outcome,duration_ms,protocol,correlation_id FROM legal_invocations WHERE request_id=%s AND actor=%s AND workspace_id=%s ORDER BY id",
                                                   (request_id, actor, workspace)))
            row["next_questions"] = CLARIFICATION_QUESTIONS if row["state"] == "awaiting_clarification" else []
            return row

    def answer_clarification(self, actor: str, workspace: str, request_id: str,
                             turn_id: str, answers: dict[str, str], trace: str) -> tuple[dict, bool]:
        self.guard(actor, workspace)
        required = {item["field"] for item in CLARIFICATION_QUESTIONS}
        if set(answers) != required or any(not value.strip() for value in answers.values()):
            raise AppError("validation", "Answer each requested clarification with a non-empty value.", 422)
        replay = False
        with self.connect() as db:
            row = db.execute("SELECT * FROM legal_requests WHERE id=%s AND actor=%s AND workspace_id=%s FOR UPDATE",
                             (request_id, actor, workspace)).fetchone()
            if not row:
                raise AppError("not_found", "Contract review request is not available in this workspace.", 404)
            old_turn = db.execute("SELECT payload FROM legal_roundtrips WHERE request_id=%s AND payload->>'turn_id'=%s",
                                  (request_id, turn_id)).fetchone()
            if old_turn:
                if old_turn["payload"].get("answers") != answers:
                    raise AppError("conflict", "This clarification turn ID is bound to different answers.", 409)
                replay = True
            else:
                if row["state"] != "awaiting_clarification":
                    raise AppError("conflict", f"Clarification cannot advance a session in state {row['state']}.", 409)
                contract = CONTRACTS[row["contract_id"]]
                if answers["represented_party"] not in contract["parties"]:
                    raise AppError("validation", "Represented party must exactly match a party in the selected contract.", 422)
                db.execute("UPDATE legal_requests SET state='analyzing',answers=%s,state_version=state_version+1,updated_at=%s WHERE id=%s",
                           (Jsonb(answers), now(), request_id))
                self.add_roundtrip(db, request_id, "user", "analyzing", {"turn_id": turn_id, "answers": answers}, trace)
                self.audit(db, actor, workspace, "submit_clarification", request_id, "analyzing", trace)
        return self.request(actor, workspace, request_id), not replay

    def finish_review(self, actor: str, workspace: str, request_id: str,
                      result: dict, trace: str):
        with self.connect() as db:
            row = db.execute("SELECT state FROM legal_requests WHERE id=%s AND actor=%s AND workspace_id=%s FOR UPDATE",
                             (request_id, actor, workspace)).fetchone()
            if not row:
                raise AppError("not_found", "Contract review request is not available in this workspace.", 404)
            if row["state"] != "analyzing":
                raise AppError("conflict", "Only an analyzing session can complete review.", 409)
            db.execute("UPDATE legal_requests SET state='review_ready',result=%s,state_version=state_version+1,updated_at=%s WHERE id=%s",
                       (Jsonb(result), now(), request_id))
            self.add_roundtrip(db, request_id, "assistant", "review_ready", result, trace)
            self.audit(db, actor, workspace, "complete_contract_review", request_id, "review_ready", trace)

    def fail_review(self, actor: str, workspace: str, request_id: str,
                    error: dict, trace: str):
        with self.connect() as db:
            row = db.execute("SELECT state FROM legal_requests WHERE id=%s AND actor=%s AND workspace_id=%s FOR UPDATE",
                             (request_id, actor, workspace)).fetchone()
            if not row or row["state"] != "analyzing":
                return
            db.execute("UPDATE legal_requests SET state='failed',error=%s,state_version=state_version+1,updated_at=%s WHERE id=%s",
                       (Jsonb(error), now(), request_id))
            self.add_roundtrip(db, request_id, "assistant", "failed", error, trace)
            self.audit(db, actor, workspace, "contract_review_failure", request_id, error.get("category", "failed"), trace)

    def cancel_request(self, actor: str, workspace: str, request_id: str, trace: str):
        self.guard(actor, workspace)
        with self.connect() as db:
            row = db.execute("SELECT state FROM legal_requests WHERE id=%s AND actor=%s AND workspace_id=%s FOR UPDATE",
                             (request_id, actor, workspace)).fetchone()
            if not row:
                raise AppError("not_found", "Contract review request is not available in this workspace.", 404)
            if row["state"] not in {"awaiting_clarification", "analyzing"}:
                raise AppError("conflict", f"A session in state {row['state']} cannot be cancelled.", 409)
            db.execute("UPDATE legal_requests SET state='cancelled',state_version=state_version+1,updated_at=%s WHERE id=%s",
                       (now(), request_id))
            self.add_roundtrip(db, request_id, "user", "cancelled", {"action": "cancel"}, trace)
            self.audit(db, actor, workspace, "cancel_contract_review", request_id, "cancelled", trace)
        return self.request(actor, workspace, request_id)

    def record_invocation(self, request_id: str, actor: str, workspace: str, rpc_id: str,
                          method: str, outcome: str, duration: int, protocol: str, trace: str):
        with self.connect() as db:
            db.execute("INSERT INTO legal_invocations(request_id,actor,workspace_id,rpc_id,method,outcome,duration_ms,protocol,correlation_id) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                       (request_id, actor, workspace, rpc_id, method, outcome, duration, protocol, trace))

    def history(self, actor: str, workspace: str) -> dict:
        self.guard(actor, workspace)
        with self.connect() as db:
            requests = list(db.execute("SELECT id,contract_id,state,created_at,updated_at,correlation_id FROM legal_requests WHERE actor=%s AND workspace_id=%s ORDER BY created_at DESC LIMIT 50",
                                       (actor, workspace)))
            audit = list(db.execute("SELECT action,resource,outcome,correlation_id,created_at FROM legal_audit WHERE actor=%s AND workspace_id=%s ORDER BY id DESC LIMIT 50",
                                    (actor, workspace)))
        return {"requests": requests, "audit": audit}

    def feedback(self, request_id: str, actor: str, workspace: str, rating: str, reason: str):
        self.request(actor, workspace, request_id)
        with self.connect() as db:
            db.execute("INSERT INTO legal_feedback(request_id,actor,rating,reason,created_at) VALUES(%s,%s,%s,%s,%s)",
                       (request_id, actor, rating, reason, now()))

    def capabilities(self, workspace: str, include_disabled: bool = False) -> dict[str, bool]:
        with self.connect() as db:
            rows = db.execute("SELECT capability,enabled FROM legal_capability_policy WHERE workspace_id=%s", (workspace,))
            result = {row["capability"]: row["enabled"] for row in rows}
        return result if include_disabled else {key: value for key, value in result.items() if value}

    def set_capability(self, workspace: str, capability: str, enabled: bool, actor: str, trace: str):
        if actor != "demo-admin":
            raise AppError("permission_denied", "Capability administration requires the synthetic administrator.", 403)
        if capability not in CAPABILITY_NAMES:
            raise AppError("not_found", "Contract capability is not registered.", 404)
        with self.connect() as db:
            db.execute("UPDATE legal_capability_policy SET enabled=%s WHERE workspace_id=%s AND capability=%s",
                       (enabled, workspace, capability))
            self.audit(db, actor, workspace, "capability_policy", capability,
                       "enabled" if enabled else "disabled", trace)
