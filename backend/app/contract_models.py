from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ContractModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AppError(Exception):
    def __init__(self, category: str, message: str, status: int = 400, retryable: bool = False):
        super().__init__(message)
        self.category = category
        self.message = message
        self.status = status
        self.retryable = retryable


class ReviewRequestInput(ContractModel):
    workspace_id: Literal["legal-east", "legal-west"]
    contract_id: Literal["CTR-401", "CTR-508"]
    question: str = Field(default="", max_length=500)


class ClarificationTurnInput(ContractModel):
    turn_id: str = Field(min_length=8, max_length=100)
    answers: dict[str, str] = Field(min_length=2, max_length=4)


class FeedbackInput(ContractModel):
    workspace_id: Literal["legal-east", "legal-west"]
    rating: Literal["helpful", "incorrect", "unsafe"]
    reason: str = Field(default="", max_length=500)


class ContractReviewResult(ContractModel):
    contract: dict[str, object]
    review_goal: str
    represented_party: str
    clauses: list[dict[str, object]]
    obligations: list[dict[str, object]]
    sources: list[dict[str, object]]
    workflow_steps: list[str]
    rpc_request_id: str
    protocol_version: str
    limitations: str


class ReviewRequestOut(ContractModel):
    id: str
    actor: str
    workspace_id: str
    contract_id: str
    state: Literal["awaiting_clarification", "analyzing", "review_ready", "cancelled", "failed"]
    status: str
    payload: dict[str, object]
    clarification_answers: dict[str, str]
    next_questions: list[dict[str, str]]
    result: dict[str, object] | None = None
    error: dict[str, object] | None = None
    created_at: datetime
    correlation_id: str
    roundtrips: list[dict[str, object]] = Field(default_factory=list)
    invocations: list[dict[str, object]] = Field(default_factory=list)
