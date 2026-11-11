from datetime import datetime, timezone

from .contract_models import AppError

LIVE_PROTOCOL_VERSION = "2026-07-28"
FIXTURE_UPDATED_AT = "2026-11-08T10:00:00Z"
WORKSPACES = {
    "legal-east": {"id": "legal-east", "name": "Northline Legal Operations", "region": "Synthetic eastern legal workspace"},
    "legal-west": {"id": "legal-west", "name": "Westline Commercial Counsel", "region": "Synthetic western legal workspace"},
}
IDENTITIES = {
    "demo-analyst": {"id": "analyst-01", "name": "Avery Morgan", "role": "legal operations analyst", "workspaces": ["legal-east"]},
    "demo-counsel": {"id": "counsel-01", "name": "Jordan Ellis", "role": "counsel", "workspaces": ["legal-east", "legal-west"]},
    "demo-manager": {"id": "manager-01", "name": "Riley Chen", "role": "contract manager", "workspaces": ["legal-east", "legal-west"]},
    "demo-admin": {"id": "admin-01", "name": "Taylor Quinn", "role": "administrator", "workspaces": list(WORKSPACES)},
}
CONTRACTS = {
    "CTR-401": {
        "contract_id": "CTR-401", "workspace_id": "legal-east", "title": "Northwind Services Master Agreement",
        "contract_type": "master services agreement", "version": "1.4", "effective_date": "2026-02-01",
        "parties": ["Northwind Labs, Inc.", "Aster Ridge Consulting LLC"],
        "governing_law": "State of Evergreen", "status": "draft_for_review",
        "source": "contract://legal-east/contracts/CTR-401",
    },
    "CTR-508": {
        "contract_id": "CTR-508", "workspace_id": "legal-west", "title": "Harbor Analytics Data Processing Addendum",
        "contract_type": "data processing addendum", "version": "2.1", "effective_date": "2026-04-15",
        "parties": ["Harbor Analytics Ltd.", "Westline Retail Group"],
        "governing_law": "State of Cascadia", "status": "under_review",
        "source": "contract://legal-west/contracts/CTR-508",
    },
}
CLAUSES = {
    "CTR-401": [
        {"clause_id": "401-08", "heading": "Limitation of liability", "text": "Except for the exclusions listed in this section, each party's aggregate liability is capped at fees paid in the prior twelve months.", "topic": "liability", "version": "1.4", "source": "contract://legal-east/contracts/CTR-401/clauses/401-08"},
        {"clause_id": "401-12", "heading": "Indemnification", "text": "The supplier will defend claims arising from its breach of third-party intellectual property rights, subject to prompt notice and control of the defense.", "topic": "indemnity", "version": "1.4", "source": "contract://legal-east/contracts/CTR-401/clauses/401-12"},
        {"clause_id": "401-18", "heading": "Termination for convenience", "text": "Either party may terminate on sixty days' written notice. Fees for completed services remain payable.", "topic": "termination", "version": "1.4", "source": "contract://legal-east/contracts/CTR-401/clauses/401-18"},
    ],
    "CTR-508": [
        {"clause_id": "508-05", "heading": "Processing instructions", "text": "Processor will process personal data only on documented instructions from the controller and for the purposes stated in Schedule A.", "topic": "processing", "version": "2.1", "source": "contract://legal-west/contracts/CTR-508/clauses/508-05"},
        {"clause_id": "508-09", "heading": "Security incident notice", "text": "Processor will notify controller without undue delay after becoming aware of a personal data breach and provide available incident details.", "topic": "security", "version": "2.1", "source": "contract://legal-west/contracts/CTR-508/clauses/508-09"},
        {"clause_id": "508-14", "heading": "Subprocessor changes", "text": "Processor will provide advance notice of intended subprocessor changes and allow controller to raise a documented objection.", "topic": "subprocessors", "version": "2.1", "source": "contract://legal-west/contracts/CTR-508/clauses/508-14"},
    ],
}
OBLIGATIONS = {
    "CTR-401": [
        {"obligation_id": "OBL-401-A", "responsible_party": "Aster Ridge Consulting LLC", "action": "Defend covered third-party IP claims", "trigger": "Prompt notice of claim", "source_clause_id": "401-12", "review_flag": "Confirm scope and procedure with counsel"},
        {"obligation_id": "OBL-401-B", "responsible_party": "Either party", "action": "Provide written termination notice", "trigger": "At least 60 days before termination", "source_clause_id": "401-18", "review_flag": "Confirm interaction with any active statement of work"},
    ],
    "CTR-508": [
        {"obligation_id": "OBL-508-A", "responsible_party": "Westline Retail Group", "action": "Provide documented processing instructions", "trigger": "Before processing begins", "source_clause_id": "508-05", "review_flag": "Confirm Schedule A is complete"},
        {"obligation_id": "OBL-508-B", "responsible_party": "Harbor Analytics Ltd.", "action": "Notify controller of a personal data breach", "trigger": "Without undue delay after awareness", "source_clause_id": "508-09", "review_flag": "Counsel should confirm the applicable notice deadline"},
    ],
}
CLARIFICATION_QUESTIONS = [
    {"field": "review_goal", "prompt": "What should this review focus on?", "hint": "For example: termination exposure, liability allocation or processing obligations."},
    {"field": "represented_party", "prompt": "Which contract party do you represent?", "hint": "Choose the exact party name listed in the contract fixture."},
]
CAPABILITY_NAMES = {
    "clarification_guide": "tool", "clause_retrieval": "tool", "obligation_extraction": "tool",
    "contract_record": "resource", "guided_contract_review": "prompt",
}
SIDE_EFFECT_CAPABILITIES: set[str] = set()


def authorize(actor: str, workspace_id: str) -> dict:
    identity = IDENTITIES.get(actor)
    if not identity or workspace_id not in identity["workspaces"]:
        raise AppError("permission_denied", "This identity is not authorized for the selected legal workspace.", 403)
    return identity


def source(label: str, uri: str) -> dict:
    return {"provider": "synthetic-contract-library", "label": label, "uri": uri,
            "updated_at": FIXTURE_UPDATED_AT, "classification": "synthetic"}


def get_contract(contract_id: str, workspace_id: str) -> dict:
    contract = CONTRACTS.get(contract_id)
    if not contract or contract["workspace_id"] != workspace_id:
        raise AppError("not_found", "Contract is not available in this legal workspace.", 404)
    return {**contract, "source_metadata": source("Synthetic contract record", contract["source"])}


def clarification_guide(contract_id: str, workspace_id: str) -> dict:
    get_contract(contract_id, workspace_id)
    return {"contract_id": contract_id, "questions": CLARIFICATION_QUESTIONS,
            "required_fields": [item["field"] for item in CLARIFICATION_QUESTIONS],
            "source": source("Reviewed contract review workflow", "workflow://legal/contract-review/v1")}


def clause_retrieval(contract_id: str, workspace_id: str, review_goal: str) -> dict:
    contract = get_contract(contract_id, workspace_id)
    clauses = CLAUSES[contract_id]
    query = review_goal.casefold()
    matched = [item for item in clauses if any(word in item["topic"] or word in item["heading"].casefold()
                                                for word in query.split())]
    selected = matched or clauses
    return {"contract_id": contract_id, "contract_version": contract["version"], "contract": contract,
            "clauses": selected,
            "source": source("Synthetic contract clause index", contract["source"]),
            "freshness": FIXTURE_UPDATED_AT}


def obligation_extraction(contract_id: str, workspace_id: str, represented_party: str) -> dict:
    contract = get_contract(contract_id, workspace_id)
    if represented_party not in contract["parties"]:
        raise AppError("validation", "Represented party must match a party in the selected contract.", 422)
    obligations = OBLIGATIONS[contract_id]
    return {"contract_id": contract_id, "represented_party": represented_party,
            "obligations": obligations,
            "source": source("Synthetic obligation register", f"{contract['source']}/obligations"),
            "notice": "Obligation candidates require independent counsel review; they are not legal advice."}


def contract_record(contract_id: str, workspace_id: str) -> dict:
    contract = get_contract(contract_id, workspace_id)
    return {"contract": contract, "clauses": CLAUSES[contract_id],
            "source": source("Synthetic contract record", contract["source"]),
            "captured_at": datetime.now(timezone.utc).isoformat()}


class ContractDomain:
    def __init__(self, store, actor: str, workspace_id: str, trace: str):
        authorize(actor, workspace_id)
        self.store = store
        self.actor = actor
        self.workspace_id = workspace_id
        self.trace = trace

    def guide(self, contract_id: str):
        self.store.guard(self.actor, self.workspace_id, "clarification_guide")
        return clarification_guide(contract_id, self.workspace_id)

    def clauses(self, contract_id: str, review_goal: str):
        self.store.guard(self.actor, self.workspace_id, "clause_retrieval")
        return clause_retrieval(contract_id, self.workspace_id, review_goal)

    def obligations(self, contract_id: str, represented_party: str):
        self.store.guard(self.actor, self.workspace_id, "obligation_extraction")
        return obligation_extraction(contract_id, self.workspace_id, represented_party)

    def resource(self, contract_id: str):
        self.store.guard(self.actor, self.workspace_id, "contract_record")
        return contract_record(contract_id, self.workspace_id)
