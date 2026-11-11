import pytest

from app.contract_domain import authorize, clause_retrieval, get_contract, obligation_extraction
from app.contract_models import AppError


def test_contract_and_party_scopes_are_enforced():
    assert authorize("demo-counsel", "legal-east")["role"] == "counsel"
    with pytest.raises(AppError) as error:
        authorize("demo-analyst", "legal-west")
    assert error.value.category == "permission_denied"
    with pytest.raises(AppError) as error:
        get_contract("CTR-508", "legal-east")
    assert error.value.status == 404


def test_clause_retrieval_carries_version_and_source():
    result = clause_retrieval("CTR-401", "legal-east", "termination rights")
    assert result["contract"]["version"] == "1.4"
    assert result["clauses"][0]["clause_id"] == "401-18"
    assert result["source"]["classification"] == "synthetic"


def test_obligations_require_a_party_from_the_contract():
    result = obligation_extraction("CTR-401", "legal-east", "Northwind Labs, Inc.")
    assert result["obligations"][0]["source_clause_id"] == "401-12"
    with pytest.raises(AppError) as error:
        obligation_extraction("CTR-401", "legal-east", "An unrelated party")
    assert error.value.category == "validation"
