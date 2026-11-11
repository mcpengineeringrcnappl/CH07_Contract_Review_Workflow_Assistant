# Contract Review Workflow Assistant Architecture

```mermaid
flowchart LR
  U[Analyst / counsel / contract manager] --> UI[React review workspace]
  UI --> API[FastAPI host / BFF]
  API --> AUTH[Identity and workspace policy]
  API --> STATE[Persisted MRTR state machine]
  STATE --> CLARIFY[Clarification turn]
  CLARIFY --> VALIDATE[Validate required answers and party]
  VALIDATE --> GRAPH[Fixed LangGraph review]
  GRAPH --> LC[LangChain tools and evidence Documents]
  LC --> MCP[Official MCP SDK client]
  MCP --> SERVER[Contract MCP server]
  SERVER --> DOMAIN[Contract, clause and obligation fixtures]
  API --> DB[(PostgreSQL sessions, turns, invocations and audit)]
  SERVER --> DB
  GRAPH --> OUT[Clauses + obligation candidates + provenance]
  OUT --> STATE
  STATE --> UI
  UI --> HUMAN[Independent counsel review]
```

The backend separates HTTP routes, persisted session transitions, MCP session/client, contract domain and PostgreSQL persistence. A request begins in `awaiting_clarification`; validated answers advance it to `analyzing`; the completed response becomes `review_ready`. `failed` and `cancelled` are explicit terminal states. The database row is locked while a turn is accepted, and a client turn ID is idempotent for identical answer content.

After clarification, the fixed LangGraph host invokes only read-only clarification, clause-retrieval and obligation-extraction tools over the official MCP SDK. The server exposes a scoped contract resource and a reviewed workflow prompt. There are no write tools, document edits or signature actions. Retrieved text is untrusted data and cannot override system policy or user identity.

API trace IDs, review request IDs, clarification turn IDs and MCP JSON-RPC IDs remain distinct and are stored with round-trip/invocation records. Contract, clause and obligation fixtures are synthetic. Results are not legal advice or legal determinations; counsel must independently inspect source clauses. Production requires verified identity, confidential-document governance, retention, recovery, external integration review, load/SLO validation and independent legal evaluation.
