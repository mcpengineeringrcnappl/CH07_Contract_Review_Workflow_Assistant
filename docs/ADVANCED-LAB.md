##### Client-capability protocol lab {#advanced-lab-7}

Read `backend/protocol_lab.py` and its tests. The official SDK runs the client and server in separate processes. The lab exercises elicitation, roots, sampling, and completion through the book's MCP 2026-07-28 baseline.

```sh
docker compose -f compose.lab.yaml run --build --rm lab
docker compose -f compose.lab.yaml run --rm lab python -m pytest -q -p no:cacheprovider test_protocol_lab.py
```

Follow `review_training_contract`: the first `InputRequiredResult` requests consent; the client returns `inputResponses` with `requestState`; only acceptance permits the second round requesting roots and sampling. The final response completes the original operation. The decline test must observe no roots or sampling request. Also inspect the `completion/complete` request and returned candidates.

On this self-contained request path, a conventional server-initiated back-channel request fails. Explicit multi-round request/response continuation is the intended teaching path, not an exception workaround. The local continuation handles are short-lived and single-use. They are not durable, production identity-bound approvals.

Verification recorded two passing tests. Sampling uses a deterministic client callback, not a live external model. A root is a declared client boundary, not a grant of arbitrary filesystem access. Tasks and MCP Apps are optional extension topics outside this executable lab; it does not establish support for either extension or compatibility with every desktop host.