export interface Workspace { id: string; name: string; region: string }
export interface Identity { token?: string; id: string; name: string; role: string; workspaces: string[] }
export interface ContractFixture { contract_id: string; workspace_id: string; title: string; contract_type: string; version: string; effective_date: string; parties: string[]; governing_law: string; status: string; source: string }
export interface Capability { id: string; name: string; kind: 'tool' | 'resource' | 'prompt'; description: string; input_schema: Record<string, unknown>; uri: string | null; side_effect: boolean; owner: string; protocol_version: string }
export interface ContractReview { contract: ContractFixture; review_goal: string; represented_party: string; clauses: { clause_id: string; heading: string; text: string; topic: string; version: string; source: string }[]; obligations: { obligation_id: string; responsible_party: string; action: string; trigger: string; source_clause_id: string; review_flag: string }[]; sources: { provider: string; label: string; uri: string; updated_at: string; classification: string }[]; workflow_steps: string[]; rpc_request_id: string; protocol_version: string; limitations: string }
export interface ReviewSession { id: string; actor: string; workspace_id: string; contract_id: string; state: 'awaiting_clarification' | 'analyzing' | 'review_ready' | 'cancelled' | 'failed'; status: string; payload: { question?: string }; clarification_answers: Record<string, string>; next_questions: { field: string; prompt: string; hint: string }[]; result: ContractReview | null; error: { category: string; message: string; retryable: boolean } | null; created_at: string; updated_at: string; correlation_id: string; roundtrips: { sequence: number; sender: string; state: string; payload: Record<string, unknown>; correlation_id: string; created_at: string }[]; invocations: { rpc_id: string; method: string; outcome: string; duration_ms: number; protocol: string; correlation_id: string }[] }
export interface LegalHistory { requests: { id: string; contract_id: string; state: string; created_at: string; updated_at: string; correlation_id: string }[]; audit: { action: string; resource: string; outcome: string; correlation_id: string; created_at: string }[] }

export class ApiError extends Error {
  status: number
  category: string
  correlationId: string
  retryable: boolean
  constructor(status: number, detail: Record<string, unknown>) {
    const body = typeof detail.error === 'object' && detail.error !== null ? detail.error as Record<string, unknown> : detail
    super(typeof body.message === 'string' ? body.message : 'The API request could not be completed.')
    this.status = status
    this.category = typeof body.category === 'string' ? body.category : 'request_failed'
    this.correlationId = typeof body.correlation_id === 'string' ? body.correlation_id : ''
    this.retryable = body.retryable === true
  }
}

export async function api<T>(path: string, options: { method?: string; body?: unknown; headers?: Record<string, string>; signal?: AbortSignal } = {}): Promise<T> {
  const method = options.method ?? 'GET'
  const headers: Record<string, string> = {
    Authorization: `Bearer ${sessionStorage.getItem('contract-demo-token') ?? 'demo-analyst'}`,
    ...options.headers,
  }
  if (method !== 'GET' && method !== 'HEAD') headers['X-Requested-With'] = 'contract-review-assistant'
  if (options.body !== undefined) headers['Content-Type'] = 'application/json'
  const response = await fetch(`/api/v1${path}`, { method, headers,
    body: options.body === undefined ? undefined : JSON.stringify(options.body), signal: options.signal, cache: 'no-store' })
  const value = await response.json().catch(() => ({})) as Record<string, unknown>
  if (!response.ok) throw new ApiError(response.status, value)
  return value as T
}

export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) return `${error.category}: ${error.message}${error.correlationId ? ` (trace ${error.correlationId})` : ''}`
  return error instanceof Error ? error.message : 'Unexpected request failure.'
}
