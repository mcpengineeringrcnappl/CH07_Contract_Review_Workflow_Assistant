"""Exercise client capabilities through the official SDK's MRTR handling."""

import argparse
import asyncio
import json
import sys
import secrets
import time
from pathlib import Path

from mcp import Client, types
from mcp.client.stdio import StdioServerParameters
from mcp.server.mcpserver import Context, MCPServer
from pydantic import BaseModel

server = MCPServer("protocol-capability-lab", version="1.0.0")
continuations = {}


class Approval(BaseModel):
    approved: bool


class Review(BaseModel):
    approved: bool
    roots: list[str] = []
    summary: str = ""
    side_effect: bool = False


def pending(stage, requests):
    expired = [handle for handle, value in continuations.items() if value[1] <= time.time()]
    for handle in expired:
        continuations.pop(handle, None)
    if len(continuations) >= 100:
        raise ValueError("Training continuation capacity exceeded")
    handle = secrets.token_urlsafe(32)
    continuations[handle] = (stage, time.time() + 30)
    return types.InputRequiredResult(result_type="input_required", request_state=handle, input_requests=requests)


def complete(review):
    return types.CallToolResult(content=[types.TextContent(type="text", text=review.model_dump_json())], structured_content=review.model_dump())


@server.tool()
async def review_training_contract(ctx: Context) -> types.CallToolResult | types.InputRequiredResult:
    """Request host-owned consent and context without reading files or making changes."""
    if ctx.request_state is None:
        return pending("approval", {"confirm": types.ElicitRequest(method="elicitation/create", params={
            "mode": "form", "message": "Review the synthetic contract?", "requestedSchema": Approval.model_json_schema()})})
    stage, expires = continuations.pop(ctx.request_state, (None, 0))
    if expires <= time.time() or not ctx.input_responses:
        raise ValueError("Unknown, expired or consumed continuation")
    if stage == "approval":
        decision = ctx.input_responses["confirm"]
        if decision.action != "accept" or not Approval.model_validate(decision.content).approved:
            return complete(Review(approved=False))
        return pending("context", {
            "roots": types.ListRootsRequest(method="roots/list"),
            "summary": types.CreateMessageRequest(method="sampling/createMessage", params={"messages": [
                {"role": "user", "content": {"type": "text", "text": "Summarize the synthetic training contract."}}],
                "maxTokens": 64, "includeContext": "none"})})
    roots = ctx.input_responses["roots"]
    response = ctx.input_responses["summary"]
    return complete(Review(approved=True, roots=[str(root.uri) for root in roots.roots], summary=response.content.text))


@server.prompt()
def review_contract(jurisdiction: str) -> str:
    return f"Review a synthetic contract in {jurisdiction}; do not provide legal advice."


@server.completion()
async def complete_jurisdiction(reference, argument, context):
    values = [value for value in ("training-eu", "training-us") if value.startswith(argument.value)]
    return types.Completion(values=values, total=len(values), has_more=False)


async def exercise(approve=True, max_rounds=10, trace_path=None):
    observed = []

    async def elicit(context, parameters):
        observed.append("elicitation/create")
        return types.ElicitResult(action="accept" if approve else "decline", content={"approved": True} if approve else None)

    async def roots(context):
        observed.append("roots/list")
        return types.ListRootsResult(roots=[types.Root(uri="file:///training")])

    async def sample(context, parameters):
        observed.append("sampling/createMessage")
        assert parameters.max_tokens == 64
        assert parameters.include_context == "none"
        return types.CreateMessageResult(role="assistant", model="deterministic-training-callback",
            content=types.TextContent(type="text", text="Synthetic contract: review required; no action authorized."), stop_reason="endTurn")

    arguments = [str(Path(__file__).resolve()), "--server"]
    if trace_path is not None:
        arguments = [str(Path(__file__).with_name("protocol_trace.py")), str(trace_path)]
    parameters = StdioServerParameters(command=sys.executable, args=arguments)
    async with Client(parameters, elicitation_callback=elicit, list_roots_callback=roots,
                      sampling_callback=sample, input_required_max_rounds=max_rounds) as client:
        result = await client.call_tool("review_training_contract", {})
        completion = await client.complete(types.PromptReference(type="ref/prompt", name="review_contract"),
                                           {"name": "jurisdiction", "value": "training-e"})
        return {"observed_client_methods": observed, "result": result.structured_content, "is_error": result.is_error,
                "completions": completion.completion.values, "real_model_used": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--server", action="store_true")
    parser.add_argument("--decline", action="store_true")
    parser.add_argument("--trace", type=Path)
    arguments = parser.parse_args()
    if arguments.server:
        server.run(transport="stdio")
    else:
        print(json.dumps(asyncio.run(exercise(not arguments.decline, trace_path=arguments.trace)), indent=2))