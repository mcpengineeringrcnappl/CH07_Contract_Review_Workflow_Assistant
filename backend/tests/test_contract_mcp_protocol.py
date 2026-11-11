import os
import sys
from pathlib import Path

import pytest
from mcp import Client
from mcp.client.stdio import StdioServerParameters

from app.contract_domain import LIVE_PROTOCOL_VERSION
from app.contract_store import Store


def params(actor="demo-counsel", workspace="legal-east"):
    return StdioServerParameters(command=sys.executable,
                                 cwd=Path(__file__).resolve().parents[1],
                                 args=["-m", "app.contract_mcp", "--actor", actor, "--workspace", workspace,
                                       "--trace", "contract-protocol-test"],
                                 env={"DATABASE_URL": os.environ["DATABASE_URL"], "PYTHONUNBUFFERED": "1",
                                      "PYTHONDONTWRITEBYTECODE": "1"})


@pytest.mark.asyncio
async def test_official_sdk_contract_tools_resource_prompt_and_protocol():
    Store(os.environ["DATABASE_URL"]).initialize()
    async with Client(params(), read_timeout_seconds=5) as client:
        assert client.protocol_version == LIVE_PROTOCOL_VERSION
        tools = (await client.list_tools()).tools
        by_name = {item.name: item for item in tools}
        assert set(by_name) == {"clarification_guide", "clause_retrieval", "obligation_extraction"}
        assert all(item.annotations.read_only_hint is True for item in by_name.values())
        clauses = await client.call_tool("clause_retrieval", {"contract_id": "CTR-401", "review_goal": "termination"})
        assert clauses.is_error is False
        assert clauses.structured_content["clauses"][0]["clause_id"] == "401-18"
        assert any(item.name == "contract_record" for item in (await client.list_resource_templates()).resource_templates)
        assert any(item.name == "guided_contract_review" for item in (await client.list_prompts()).prompts)
        resource = await client.read_resource("contract://legal-east/contracts/CTR-401")
        assert "CTR-401" in resource.contents[0].text
        prompt = await client.get_prompt("guided_contract_review", {"contract_id": "CTR-401", "review_goal": "termination"})
        assert prompt.messages


@pytest.mark.asyncio
async def test_contract_resource_cannot_cross_workspace():
    async with Client(params(actor="demo-analyst"), read_timeout_seconds=5) as client:
        with pytest.raises(Exception):
            await client.read_resource("contract://legal-west/contracts/CTR-508")
