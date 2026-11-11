import { useEffect, useState, type FormEvent } from 'react'
import { ArrowRight, BookOpenCheck, CheckCircle2, CircleAlert, FileCode2, History as HistoryIcon, Menu, MessageSquare, Network, ShieldAlert, ShieldCheck, X } from 'lucide-react'
import { Link, NavLink, Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { api, errorMessage, type Capability, type ContractFixture, type Identity, type LegalHistory, type ReviewSession, type Workspace } from './contractApi'
import { ContractKnowledgeBase, ContractQuiz } from './ContractKnowledgeBase'
import { topics } from './contractKnowledge'
import ContractApiExplorer from './ContractApiExplorer'

function Navigation({ identity, open, onClose }: { identity: Identity | null; open: boolean; onClose: () => void }) {
  return <>
    <aside className={`sidebar ${open ? 'sidebar-open' : ''}`}>
      <Link to="/" className="brand" onClick={onClose}><span className="brand-mark"><BookOpenCheck size={21}/></span><span><strong>Clausepath</strong><small>LEGAL OPERATIONS / 07</small></span></Link>
      <p className="nav-caption">REVIEW WORKSPACE</p>
      <nav className="primary-nav" aria-label="Main navigation">
        <NavLink to="/" end onClick={onClose}><MessageSquare size={17}/>Review session</NavLink>
        <NavLink to="/capabilities" onClick={onClose}><Network size={17}/>MCP capabilities</NavLink>
        <NavLink to="/history" onClick={onClose}><HistoryIcon size={17}/>Session history</NavLink>
        <NavLink to="/api" onClick={onClose}><FileCode2 size={17}/>API Explorer</NavLink>
        {identity?.role === 'administrator' && <NavLink to="/admin" onClick={onClose}><ShieldAlert size={17}/>Capability policy</NavLink>}
      </nav>
      <p className="nav-caption kb-caption">KNOWLEDGE BASE</p>
      <nav className="knowledge-nav" aria-label="Knowledge Base">{topics.map((topic) => <NavLink to={`/knowledge/${topic.id}`} key={topic.id} onClick={onClose}>{topic.title}</NavLink>)}</nav>
      <div className="sidebar-bottom"><div className="sidebar-status"><span className="status-lamp"/>Synthetic contract fixtures</div><a className="swagger-link" href="/docs" target="_blank" rel="noreferrer"><FileCode2 size={15}/>Swagger UI <span>↗</span></a><NavLink className="quiz-link" to="/quiz" onClick={onClose}><CheckCircle2 size={18}/>Check My Understanding</NavLink></div>
    </aside>
    {open && <button aria-label="Close navigation" className="nav-scrim" onClick={onClose}/>}
  </>
}

function ReviewDashboard({ workspaceId, contracts, onCreated }: { workspaceId: string; contracts: ContractFixture[]; onCreated: () => void }) {
  const [contractId, setContractId] = useState(contracts[0]?.contract_id ?? '')
  const [question, setQuestion] = useState('')
  const [session, setSession] = useState<ReviewSession | null>(null)
  const [reviewGoal, setReviewGoal] = useState('Review termination rights and liability exposure')
  const [representedParty, setRepresentedParty] = useState('')
  const [failure, setFailure] = useState('')
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)
  const selectedContract = contracts.find((item) => item.contract_id === contractId)
  useEffect(() => {
    if (contracts.length && !contracts.some((item) => item.contract_id === contractId)) setContractId(contracts[0].contract_id)
  }, [contracts, contractId])
  useEffect(() => {
    if (selectedContract && !selectedContract.parties.includes(representedParty)) setRepresentedParty(selectedContract.parties[0])
  }, [selectedContract, representedParty])

  async function startReview(event: FormEvent) {
    event.preventDefault(); setBusy(true); setFailure(''); setNotice(''); setSession(null)
    try {
      const value = await api<ReviewSession>('/requests', { method: 'POST', headers: { 'Idempotency-Key': crypto.randomUUID() }, body: { workspace_id: workspaceId, contract_id: contractId, question } })
      setSession(value); onCreated()
    } catch (error) { setFailure(errorMessage(error)) } finally { setBusy(false) }
  }
  async function submitClarifications(event: FormEvent) {
    event.preventDefault(); if (!session) return
    setBusy(true); setFailure('')
    try {
      const query = new URLSearchParams({ workspace_id: workspaceId })
      const value = await api<ReviewSession>(`/requests/${session.id}/roundtrips?${query}`, { method: 'POST', body: { turn_id: crypto.randomUUID(), answers: { review_goal: reviewGoal, represented_party: representedParty } } })
      setSession(value); onCreated()
    } catch (error) { setFailure(errorMessage(error)) } finally { setBusy(false) }
  }
  async function cancelSession() {
    if (!session) return
    setBusy(true); setFailure('')
    try {
      const query = new URLSearchParams({ workspace_id: workspaceId })
      const value = await api<ReviewSession>(`/requests/${session.id}/cancel?${query}`, { method: 'POST' })
      setSession(value); onCreated()
    } catch (error) { setFailure(errorMessage(error)) } finally { setBusy(false) }
  }
  const result = session?.result
  return <section className="page">
    <header className="contract-hero"><div><p className="eyebrow">CONTRACT REVIEW WORKFLOW ASSISTANT / 07</p><h1>Review in rounds.<br/><em>Keep every turn traceable.</em></h1><p>Clarify the review context, retrieve scoped clauses and organize obligation candidates for counsel review.</p><span className="synthetic-label"><span/> SYNTHETIC CONTRACTS · READ-ONLY REVIEW</span></div><div className="contract-hero-art"><div className="document-stack"><span>CLAUSE / 08</span><i/><i/><i/><b>TURN 03 / REVIEW</b></div><div className="turn-stamp">MCP<br/>MRTR</div></div></header>
    <ol className="flow-map contract-flow" aria-label="Review session stages"><li><span>01</span><strong>Request</strong><small>Persist session</small></li><li><span>02</span><strong>Clarify</strong><small>Required facts</small></li><li><span>03</span><strong>Retrieve</strong><small>Scoped clauses</small></li><li><span>04</span><strong>Organize</strong><small>Obligation candidates</small></li><li><span>05</span><strong>Review</strong><small>Counsel decides</small></li></ol>
    <div className="dashboard-columns">
      <form className="request-panel" onSubmit={(event) => void startReview(event)}><div className="section-heading"><div><p className="eyebrow">NEW REVIEW SESSION</p><h2>Start with a contract</h2></div><span className="read-only-badge"><ShieldCheck size={15}/> Read-only</span></div>
        <label>Contract<select aria-label="Contract" value={contractId} onChange={(event) => setContractId(event.target.value)}>{contracts.map((item) => <option value={item.contract_id} key={item.contract_id}>{item.contract_id} · {item.title}</option>)}</select></label>
        <label>Review question <span className="optional">optional</span><textarea rows={2} maxLength={500} value={question} onChange={(event) => setQuestion(event.target.value)} placeholder="Example: Which clauses describe notice obligations?"/></label>
        <p className="field-note">Review begins with clarification. No contract is edited, signed or sent externally.</p>
        <button className="primary-button" disabled={busy || !contractId}>{busy ? 'Creating review session…' : 'Start review session'} <ArrowRight size={16}/></button>{failure && <div className="error-banner" role="alert">{failure}</div>}
      </form>
      <aside className="principle-panel contract-principle"><div className="principle-icon"><ShieldCheck size={21}/></div><p className="eyebrow">DECISION BOUNDARY</p><h2>Evidence is not advice.</h2><p>Clause retrieval and obligation candidates organize synthetic text for counsel. The workflow does not decide enforceability, negotiate or amend documents.</p><ul><li>Every turn is persisted in order.</li><li>Workspace and party are validated server-side.</li><li>Only read-only MCP capabilities are registered.</li></ul></aside>
    </div>
    {session && <section className="result-section session-section" aria-label="Review session state"><div className="result-heading"><div><p className="eyebrow">SESSION {session.id.slice(0,12)} / {session.roundtrips.length} ROUND TRIPS</p><h2>{selectedContract?.title ?? session.contract_id}</h2><p>State <strong>{session.state.replaceAll('_',' ')}</strong> · API trace <code>{session.correlation_id}</code></p></div><span className={`status-chip ${session.state === 'review_ready' ? 'compatible' : session.state === 'failed' ? 'incompatible' : ''}`}>{session.state}</span></div>
      {session.state === 'awaiting_clarification' && <form className="clarification-form" onSubmit={(event) => void submitClarifications(event)}><p className="eyebrow">ASSISTANT TURN / CLARIFICATION REQUIRED</p><h3>Two details before review</h3><div className="clarification-grid"><label>Review goal<input value={reviewGoal} onChange={(event) => setReviewGoal(event.target.value)} required minLength={4}/><small>Be specific about the topics to inspect.</small></label><label>Represented party<select value={representedParty} onChange={(event) => setRepresentedParty(event.target.value)}>{selectedContract?.parties.map((party) => <option key={party} value={party}>{party}</option>)}</select><small>Must match a party in this contract.</small></label></div><button className="primary-button" disabled={busy}>{busy ? 'Retrieving contract context…' : 'Submit clarifications and continue'} <ArrowRight size={16}/></button><button type="button" className="quiet-button cancel-session" disabled={busy} onClick={() => void cancelSession()}>Cancel session</button></form>}
      {session.state === 'analyzing' && <p role="status">Review context is being retrieved. The session remains correlated while the MCP workflow completes.</p>}
      {session.state === 'cancelled' && <div className="callout"><CircleAlert size={18}/><p>This session was cancelled before contract analysis.</p></div>}
      {session.state === 'failed' && <div className="error-banner" role="alert">{session.error?.category}: {session.error?.message}</div>}
      {result && <><div className="review-summary"><p className="eyebrow">STRUCTURED REVIEW CONTEXT</p><h3>{result.review_goal}</h3><p>Represented party: <strong>{result.represented_party}</strong> · Contract {result.contract.contract_id} v{result.contract.version} · {result.contract.status}</p><p className="review-limit">{result.limitations}</p></div><div className="review-columns"><article className="review-card"><p className="eyebrow">RETRIEVED CLAUSES / {result.clauses.length}</p>{result.clauses.map((clause) => <section className="clause-entry" key={clause.clause_id}><div><strong>{clause.heading}</strong><code>{clause.clause_id} · v{clause.version}</code></div><blockquote>{clause.text}</blockquote><code>{clause.source}</code></section>)}</article><article className="review-card"><p className="eyebrow">OBLIGATION CANDIDATES / {result.obligations.length}</p>{result.obligations.map((obligation) => <section className="obligation-entry" key={obligation.obligation_id}><span>{obligation.obligation_id}</span><strong>{obligation.action}</strong><small>{obligation.responsible_party} · {obligation.trigger}</small><p>{obligation.review_flag}</p><code>Source clause {obligation.source_clause_id}</code></section>)}</article></div><article className="source-panel"><h3>Round-trip and MCP provenance</h3><div className="source-row"><strong>JSON-RPC request ID</strong><code>{result.rpc_request_id}</code><small>MCP {result.protocol_version}</small></div>{result.sources.map((source) => <div className="source-row" key={source.uri}><strong>{source.label}</strong><code>{source.uri}</code><small>{source.provider} · {source.updated_at} · {source.classification}</small></div>)}<details><summary>Persisted round-trip transcript</summary><pre>{JSON.stringify(session.roundtrips,null,2)}</pre></details><details><summary>MCP invocation log</summary><pre>{JSON.stringify(session.invocations,null,2)}</pre></details></article><div className="trace-line">Session <code>{session.id}</code><span>·</span> API trace <code>{session.correlation_id}</code><span>·</span> protocol {result.protocol_version}</div></>}
    </section>}
    {notice && <div className="success-banner" role="status">{notice}</div>}
  </section>
}

function CapabilitiesPage({ items }: { items: Capability[] }) {
  return <section className="page"><header className="page-heading"><p className="eyebrow">OFFICIAL MCP SDK / LIVE DISCOVERY</p><h1>Review capabilities</h1><p>Tools, contract resource and reviewed prompt discovered from the initialized MCP server.</p></header><div className="capability-stats"><strong>{items.length}</strong><span>read-only capabilities</span><code>{items[0]?.protocol_version}</code></div><div className="capability-grid">{items.map((item) => <article className="capability-card" key={item.id}><span className={`kind-chip ${item.kind}`}>{item.kind} / read-only</span><h2>{item.name.replaceAll('_',' ')}</h2><p>{item.description}</p>{item.uri && <code>{item.uri}</code>}<small>Owner: {item.owner}</small><details><summary>Input schema</summary><pre>{JSON.stringify(item.input_schema,null,2)}</pre></details></article>)}</div></section>
}

function HistoryPage({ workspaceId, refreshKey }: { workspaceId: string; refreshKey: number }) {
  const [history, setHistory] = useState<LegalHistory | null>(null)
  const [failure, setFailure] = useState('')
  useEffect(() => { let active = true; api<LegalHistory>(`/history?workspace_id=${encodeURIComponent(workspaceId)}`).then((value) => { if (active) setHistory(value) }).catch((error: unknown) => { if (active) setFailure(errorMessage(error)) }); return () => { active = false } }, [workspaceId, refreshKey])
  return <section className="page"><header className="page-heading"><p className="eyebrow">POSTGRESQL / ROUND-TRIP AUDIT</p><h1>Review session history</h1><p>Persisted workflow states, timestamps and correlation references within the selected legal workspace.</p></header>{failure && <div className="error-banner" role="alert">{failure}</div>}<article className="history-table-wrap"><h2>Sessions</h2>{history?.requests.map((item) => <div className="source-row" key={item.id}><strong>{item.contract_id} / {item.state.replaceAll('_',' ')}</strong><code>{item.id} · {item.correlation_id}</code><small>{new Date(item.updated_at).toLocaleString()}</small></div>)}{!history?.requests.length && <p className="empty-state">No review sessions in this workspace.</p>}</article><article className="history-table-wrap"><h2>Audit events</h2>{history?.audit.map((item,index) => <div className="source-row" key={`${item.resource}-${index}`}><strong>{item.action} / {item.outcome}</strong><code>{item.resource} · {item.correlation_id}</code><small>{new Date(item.created_at).toLocaleString()}</small></div>)}</article></section>
}

function AdminPage({ workspaceId, capabilities }: { workspaceId: string; capabilities: Capability[] }) {
  const [policy,setPolicy] = useState<Record<string,boolean>>({})
  const [failure,setFailure] = useState('')
  useEffect(() => { let active=true; api<{capabilities:{name:string;enabled:boolean}[]}>(`/admin/capabilities?workspace_id=${encodeURIComponent(workspaceId)}`).then((value)=>{if(active)setPolicy(Object.fromEntries(value.capabilities.map((item)=>[item.name,item.enabled])))}).catch((error:unknown)=>{if(active)setFailure(errorMessage(error))}); return ()=>{active=false} },[workspaceId])
  return <section className="page"><header className="page-heading"><p className="eyebrow">ADMIN / WORKSPACE POLICY</p><h1>Capability controls</h1><p>Manage the locally registered read-only server capability allow-list.</p></header>{failure&&<div className="error-banner" role="alert">{failure}</div>}<div className="capability-grid">{capabilities.map((item)=><article className="capability-card" key={item.id}><h2>{item.name}</h2><p>{item.description}</p><label className="toggle-row"><input type="checkbox" checked={policy[item.name]??true} onChange={(event)=>{const enabled=event.target.checked; void api(`/admin/capabilities/${item.name}?workspace_id=${encodeURIComponent(workspaceId)}&enabled=${enabled}`,{method:'PATCH'}).then(()=>setPolicy((current)=>({...current,[item.name]:enabled}))).catch((error:unknown)=>setFailure(errorMessage(error)))}}/>Enabled</label></article>)}</div></section>
}

export default function ContractApp() {
  const [identity,setIdentity] = useState<Identity|null>(null)
  const [identities,setIdentities] = useState<Identity[]>([])
  const [workspaces,setWorkspaces] = useState<Workspace[]>([])
  const [workspace,setWorkspace] = useState('legal-east')
  const [contracts,setContracts] = useState<ContractFixture[]>([])
  const [capabilities,setCapabilities] = useState<Capability[]>([])
  const [failure,setFailure] = useState('')
  const [refreshKey,setRefreshKey] = useState(0)
  const [menuOpen,setMenuOpen] = useState(false)
  const location=useLocation()
  async function loadIdentity(token:string) {
    sessionStorage.setItem('contract-demo-token',token)
    const person=await api<Identity>('/session'); setIdentity({...person,token})
    const choices=await api<{workspaces:Workspace[]}>('/workspaces'); setWorkspaces(choices.workspaces)
    const next=choices.workspaces.some((item)=>item.id===workspace)?workspace:choices.workspaces[0]?.id??''
    setWorkspace(next)
    const [contractList,catalogue]=await Promise.all([api<{contracts:ContractFixture[]}>(`/contracts?workspace_id=${encodeURIComponent(next)}`),api<{capabilities:Capability[]}>(`/capabilities?workspace_id=${encodeURIComponent(next)}`)])
    setContracts(contractList.contracts); setCapabilities(catalogue.capabilities)
  }
  useEffect(()=>{void(async()=>{try{const result=await api<{identities:Identity[]}>('/demo-identities');setIdentities(result.identities);await loadIdentity(sessionStorage.getItem('contract-demo-token')??'demo-analyst')}catch(error){setFailure(errorMessage(error))}})()},[])
  async function changeWorkspace(next:string){setWorkspace(next);setFailure('');try{const [contractList,catalogue]=await Promise.all([api<{contracts:ContractFixture[]}>(`/contracts?workspace_id=${encodeURIComponent(next)}`),api<{capabilities:Capability[]}>(`/capabilities?workspace_id=${encodeURIComponent(next)}`)]);setContracts(contractList.contracts);setCapabilities(catalogue.capabilities)}catch(error){setFailure(errorMessage(error))}}
  useEffect(()=>{setMenuOpen(false);window.scrollTo({top:0})},[location.pathname])
  const selected=workspaces.find((item)=>item.id===workspace)
  return <div className="app-shell contract-app"><Navigation identity={identity} open={menuOpen} onClose={()=>setMenuOpen(false)}/><main className="main-shell"><header className="topbar"><button className="menu-toggle" aria-label={menuOpen?'Close navigation':'Open navigation'} onClick={()=>setMenuOpen((value)=>!value)}>{menuOpen?<X size={20}/>:<Menu size={20}/>}</button><div className="current-context"><span className="eyebrow">CURRENT LEGAL WORKSPACE</span><strong>{selected?.name??'Loading legal workspace'}</strong></div><div className="context-selectors"><label>Demo identity<select aria-label="Demo identity" value={identity?identities.find((person)=>person.id===identity.id)?.token??'':''} onChange={(event)=>void loadIdentity(event.target.value)}>{identities.map((person)=><option key={person.token} value={person.token}>{person.name} - {person.role}</option>)}</select></label><label>Workspace<select aria-label="Legal workspace" value={workspace} onChange={(event)=>void changeWorkspace(event.target.value)}>{workspaces.map((item)=><option value={item.id} key={item.id}>{item.name}</option>)}</select></label></div></header>
    <div className="environment-ribbon"><ShieldCheck size={16}/><span>Synthetic contract data · read-only retrieval · counsel review required</span><Link to="/knowledge/roundtrips">About this project</Link></div>{failure&&<div className="global-error" role="alert"><CircleAlert size={18}/>{failure}<button onClick={()=>setFailure('')} aria-label="Dismiss error"><X size={15}/></button></div>}
    <div className="main-content"><Routes><Route path="/" element={<ReviewDashboard workspaceId={workspace} contracts={contracts} onCreated={()=>setRefreshKey((value)=>value+1)}/>}/><Route path="/capabilities" element={<CapabilitiesPage items={capabilities}/>}/><Route path="/history" element={<HistoryPage workspaceId={workspace} refreshKey={refreshKey}/>}/><Route path="/api" element={<ContractApiExplorer workspaceId={workspace}/>}/><Route path="/knowledge/:topicId" element={<ContractKnowledgeBase/>}/><Route path="/knowledge" element={<Navigate to="/knowledge/roundtrips" replace/>}/><Route path="/quiz" element={<ContractQuiz/>}/><Route path="/admin" element={identity?.role==='administrator'?<AdminPage workspaceId={workspace} capabilities={capabilities}/>:<section className="page"><h1>Administrator access required</h1></section>}/><Route path="*" element={<section className="page"><h1>Page not found</h1><Link to="/">Return to review session</Link></section>}/></Routes></div>
    <footer><span>CONTRACT REVIEW WORKFLOW ASSISTANT / CHAPTER 07</span><span>No legal determination · no document edits</span><Link to="/api"><FileCode2 size={15}/>API docs</Link></footer></main></div>
}
