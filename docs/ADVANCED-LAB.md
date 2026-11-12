##### Client-capability protocol lab {#advanced-lab-7}

Read `backend/protocol_lab.py` and its tests. The official SDK runs the client and server in separate processes. The lab exercises elicitation, roots, sampling, and completion through the book's MCP 2026-07-28 baseline.

```sh
docker compose -f compose.lab.yaml run --build --rm lab
docker compose -f compose.lab.yaml run --rm lab python -m pytest -q -p no:cacheprovider test_protocol_lab.py
```

Follow `review_training_contract`: the first `InputRequiredResult` requests consent; the client returns `inputResponses` with `requestState`; only acceptance permits the second round requesting roots and sampling. The final response completes the original operation. The decline test must observe no roots or sampling request. Also inspect the `completion/complete` request and returned candidates.

On this self-contained request path, a conventional server-initiated back-channel request fails. Explicit multi-round request/response continuation is the intended teaching path, not an exception workaround. The local continuation handles are short-lived and single-use. They are not durable, production identity-bound approvals.

Verification recorded five passing tests, including expiry, consumed-handle replay, decline and a real 12-envelope stdio trace. Sampling uses a deterministic client callback, not a live model. A root is a declared boundary, not arbitrary filesystem access.

**Independent host check:** Inspector 2.14.0 on Node 22.23.4 successfully performed modern-mode tool discovery and prompt retrieval against Python SDK 2.3.0. Build the lab image first because Inspector extends it. The explicit `--` separates server flags from Inspector flags. These commands record synthetic data only:

```sh
docker compose -f compose.lab.yaml build lab
docker compose -f compose.lab.yaml run --build --rm inspector --cli --protocol-era modern --method tools/list --format json --output /evidence/inspector-tools.json -- python protocol_lab.py --server
docker compose -f compose.lab.yaml run --rm inspector --cli --protocol-era modern --method prompts/get --prompt-name review_contract --prompt-args jurisdiction=training-eu --format json --output /evidence/inspector-prompt.json -- python protocol_lab.py --server
docker compose -f compose.lab.yaml run --rm lab python protocol_lab.py --trace /evidence/protocol-wire.jsonl
```

Inspect `docs/inspector-tools.json`, `docs/inspector-prompt.json` and `docs/protocol-wire.jsonl`. The transcript records the Python-client journey, not Inspector consent or sampling. Direct Inspector/Node versions are pinned; transitive dependencies can change on rebuild. Do not infer Claude Desktop, VS Code, Tasks or Apps support. Appendix I provides extension design exercises and acceptance boundaries.