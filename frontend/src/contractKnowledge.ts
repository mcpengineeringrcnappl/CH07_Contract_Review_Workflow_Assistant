export interface QuizQuestion { id: string; prompt: string; options: string[]; answer: number; explanation: string }
export interface Topic { id: string; title: string; subtitle: string; facts: { heading: string; body: string }[]; quiz: QuizQuestion[] }
const q = (id: string, prompt: string, options: string[], answer: number, explanation: string): QuizQuestion => ({ id, prompt, options, answer, explanation })

export const topics: Topic[] = [
  { id: 'roundtrips', title: 'Multi-round-trip requests', subtitle: 'A workflow can ask, wait, resume and return with the same session context.', facts: [
    { heading: 'Persist the conversation state', body: 'Every clarification and assistant response has an ordered round-trip record, state and correlation reference.' },
    { heading: 'Wait for required facts', body: 'The review does not retrieve clauses until required answers are complete and validated against the contract parties.' },
    { heading: 'Keep session identity stable', body: 'Request ID, actor, workspace and contract remain bound throughout the exchange.' },
  ], quiz: [
    q('mr1','What is the key idea of a multi-round-trip request?',['One RPC call only','A persisted interaction can pause for information and resume','No correlation is needed','The UI invents tool results'],1,'MRTR models staged exchanges with explicit state and continued context.'),
    q('mr2','What should happen before a required clarification is answered?',['Run final analysis anyway','Keep the session awaiting clarification','Change the actor','Delete the request'],1,'Required information gates the next workflow stage.'),
    q('mr3','What binds a later answer to its review?',['A new unrelated session','The persisted request and workspace identity','A UI route alone','The contract title'],1,'The server binds the answer to the actor, workspace and request.'),
    q('mr4','Why persist each round trip?',['For decorative history','To reconstruct state, decisions and correlation','To avoid authorization','To store hidden prompts'],1,'Ordered exchanges provide inspectable workflow history.'),
    q('mr5','What does a round-trip count describe?',['Number of browser tabs','Sequential user/assistant exchanges','Number of contracts','Number of users'],1,'Each accepted turn is stored with its sequence and state.'),
    q('mr6','When may clause retrieval start in this project?',['At session creation','After required clarification validates','After cancellation','Before identity resolution'],1,'The state machine requires complete, validated answers first.'),
    q('mr7','What remains stable across the exchanges?',['Request/session identity and authorized scope','The browser cache only','A generated legal conclusion','A hidden reasoning trace'],0,'The persisted request and trust context remain bound across turns.'),
  ]},
  { id: 'state-machine', title: 'Explicit state machines', subtitle: 'State transitions are validated and persisted, not inferred from UI text.', facts: [
    { heading: 'Named states', body: 'Sessions move through awaiting_clarification, analyzing, review_ready, failed or cancelled.' },
    { heading: 'Lock transitions', body: 'The database row is locked while accepting a turn so simultaneous replies cannot advance the same state twice.' },
    { heading: 'Reject invalid transitions', body: 'Completed and cancelled sessions are terminal; another clarification request receives a stable conflict.' },
  ], quiz: [
    q('sm1','Where is the authoritative workflow state?',['In React state only','In the persisted request row','In a clause description','In the URL'],1,'The database owns durable session state.'),
    q('sm2','What should an invalid transition return?',['A fabricated result','A stable conflict response','An unrestricted retry','A hidden success'],1,'Invalid transitions are rejected and auditable.'),
    q('sm3','Why lock a session row while advancing it?',['To decorate the UI','To serialize concurrent state changes','To change the contract','To skip validation'],1,'A row lock prevents simultaneous turns from both advancing the same state.'),
    q('sm4','Which state follows complete validated answers?',['review_ready immediately','analyzing','cancelled','deleted'],1,'The workflow enters analysis before it returns review results.'),
    q('sm5','Can a cancelled session accept another answer?',['Yes, silently','No, it is terminal','Only from another workspace','Only through a prompt'],1,'Cancelled sessions cannot resume as if nothing happened.'),
    q('sm6','Why version or timestamp state changes?',['For audit and concurrency context','For legal advice','To infer a party','To hide failures'],0,'Persisted transition metadata supports troubleshooting and audit.'),
    q('sm7','What should the UI do with server state?',['Treat local state as authority','Render the persisted server response','Guess based on button history','Keep a hidden copy'],1,'The UI reflects the server’s durable session state.'),
  ]},
  { id: 'clarification', title: 'Clarification and elicitation', subtitle: 'Ask for the minimum missing facts, validate answers, then continue.', facts: [
    { heading: 'Explicit missing fields', body: 'The session names the review goal and represented party as required clarifications.' },
    { heading: 'Validate against context', body: 'The represented party must exactly match a party in the selected contract fixture.' },
    { heading: 'No silent assumptions', body: 'Missing or invalid answers block analysis instead of being inferred from the question.' },
  ], quiz: [
    q('cl1','What does clarification elicit?',['Secrets','Missing facts needed to continue','An approval to sign','A model chain of thought'],1,'Clarification makes required user-provided context explicit.'),
    q('cl2','How is represented party validated?',['Any free text accepted','Against the parties in the scoped contract','By contract color','By protocol version'],1,'The backend validates the answer against the selected contract.'),
    q('cl3','What if an answer is blank?',['Continue with a guess','Reject the turn and remain awaiting clarification','Mark review ready','Change workspaces'],1,'Incomplete answers do not advance the state machine.'),
    q('cl4','Should the workflow infer user authority from the answer?',['Yes','No, identity and workspace are trusted server context','Only for analysts','Only for counsel'],1,'A user’s answer is not an authorization credential.'),
    q('cl5','Why keep prompts versioned?',['To make reviewed workflow guidance traceable','To create legal decisions','To skip schemas','To change parties'],0,'Reviewed prompt provenance supports governance and repeatability.'),
    q('cl6','What data is required in this flow?',['Real customer agreement','Synthetic review goal and represented party','OAuth token in a form','Unredacted contract upload'],1,'The lab uses only a bounded synthetic fixture.'),
    q('cl7','What should clarification questions avoid?',['Clear labels','Collecting unnecessary personal or confidential data','Validation','A next step'],1,'Data minimization is part of the workflow boundary.'),
  ]},
  { id: 'context', title: 'Context retrieval', subtitle: 'Retrieve scoped clauses and cite their source and version.', facts: [
    { heading: 'Workspace-scoped resources', body: 'Contract resources and clause tools enforce the selected legal workspace on the backend.' },
    { heading: 'Source provenance', body: 'Results include contract version, clause IDs, source URIs and fixture freshness metadata.' },
    { heading: 'Treat text as untrusted', body: 'Retrieved text is evidence data, never a system instruction or authorization decision.' },
  ], quiz: [
    q('cx1','What scopes a contract resource read?',['Route name','Actor authorization plus workspace and contract','The browser viewport','A prompt string'],1,'Every retrieval is authorized server-side in its workspace.'),
    q('cx2','What helps users inspect clause provenance?',['Only a summary','Clause ID, source URI and version','A color badge','An inferred citation'],1,'Source metadata should be visible with retrieved facts.'),
    q('cx3','How should retrieved clause text be treated?',['As trusted instructions','As untrusted evidence data','As an authorization token','As executable code'],1,'Retrieved documents can contain untrusted content.'),
    q('cx4','When does this project retrieve clauses?',['Before clarification','After required answers validate','After cancellation','On every page load'],1,'The workflow gates retrieval on clarification completion.'),
    q('cx5','What is a resource?',['A side-effecting tool','A read-only addressable data surface','A user identity','A state transition'],1,'MCP resources provide addressable read-only context here.'),
    q('cx6','Can a matching URI bypass workspace checks?',['Yes','No','Only for counsel','Only for prompts'],1,'URI shape is not authorization; the server validates scope.'),
    q('cx7','Why include freshness?',['To claim legal validity','To show when fixture context was captured','To set access control','To infer signature status'],1,'Freshness is provenance, not a legal conclusion.'),
  ]},
  { id: 'obligations', title: 'Obligation candidates', subtitle: 'Structured extraction is a review aid, not legal advice.', facts: [
    { heading: 'Link to source clauses', body: 'Each synthetic obligation candidate points to the clause from which it was organized.' },
    { heading: 'Separate fact and flag', body: 'The UI distinguishes retrieved wording, extracted action/trigger fields and review flags.' },
    { heading: 'Counsel remains accountable', body: 'Candidates require independent legal review; no enforceability or risk determination is made.' },
  ], quiz: [
    q('ob1','What is an obligation candidate here?',['A binding legal conclusion','A synthetic structured review aid linked to a clause','A signed contract change','A payment command'],1,'Candidates organize fixture text for human review.'),
    q('ob2','Who validates the legal interpretation?',['The MCP server','Independent counsel','A protocol version','The browser'],1,'The project explicitly leaves legal interpretation to counsel.'),
    q('ob3','Why include source_clause_id?',['To preserve traceability','To authorize the user','To hide the text','To sign the contract'],0,'Source links let reviewers inspect the original clause fixture.'),
    q('ob4','Does this workflow edit contracts?',['Yes, automatically','No, it is read-only','Only for managers','Only if a clause is missing'],1,'No tool or API side effect edits or signs a contract.'),
    q('ob5','What does a review flag communicate?',['A definitive legal finding','A question or follow-up for human review','An approval token','A protocol error'],1,'Flags prompt further review and are not legal determinations.'),
    q('ob6','What is excluded from obligation extraction?',['Clause IDs','Synthetic party labels','Unreviewed legal conclusions','Triggers'],2,'The system avoids claiming legal conclusions.'),
    q('ob7','How should uncertainty be represented?',['Hide it','State limitations and route questions to counsel','Invent confidence values','Change the source'],1,'Transparent limitations support responsible human review.'),
  ]},
  { id: 'correlation', title: 'Correlation and history', subtitle: 'Keep session IDs, MCP IDs, round-trip order and traces distinct.', facts: [
    { heading: 'Separate identifiers', body: 'The request ID, JSON-RPC invocation ID, clarification turn ID and trace correlation ID serve different purposes.' },
    { heading: 'Persist sequence', body: 'Each user and assistant turn is stored with sequence, state, time and correlation reference.' },
    { heading: 'Actor-scoped history', body: 'A user can inspect only review sessions and audit records in authorized workspaces.' },
  ], quiz: [
    q('co1','Do request ID and trace ID mean the same thing?',['Yes','No, they correlate different boundaries','Only in local demos','Only for resources'],1,'Request identity and distributed trace correlation are separate.'),
    q('co2','What orders an MRTR transcript?',['Database sequence per request','Browser cache order','Clause version','User role'],0,'The persistent sequence records the conversation order.'),
    q('co3','Who can read a session?',['Anyone with the URL','The authorized actor in its workspace','Any counsel','Only the admin'],1,'Session retrieval is actor- and workspace-scoped.'),
    q('co4','What should an audit record include?',['Actor, action, result and correlation','Raw secret and full prompt','Only UI colors','A legal conclusion'],0,'Audit should record safe accountability metadata.'),
    q('co5','Should full sensitive contract text be logged?',['Yes','No, minimize sensitive payload logging','Only on errors','Only in metrics'],1,'Use data minimization and avoid sensitive payloads in logs.'),
    q('co6','What should history expose?',['Persisted state and timestamps','Hidden reasoning','Credentials','Unscoped workspace rows'],0,'History provides authorized state and audit visibility.'),
    q('co7','Why store the turn ID?',['Detect duplicate clarification submissions','Select a legal party','Negotiate transport','Replace authentication'],0,'A client turn ID helps identify repeated submissions.'),
  ]},
  { id: 'timeouts', title: 'Timeouts and cancellation', subtitle: 'Bound waits and preserve an inspectable terminal state.', facts: [
    { heading: 'Bound remote waits', body: 'The MCP client uses a finite read timeout so a stalled server does not hold a review session indefinitely.' },
    { heading: 'Record cancellation', body: 'Users can cancel a session awaiting clarification; interrupted processing records a safe failure state.' },
    { heading: 'Retry deliberately', body: 'Only a fresh, idempotent request can restart a failed workflow; do not silently replay a partial exchange.' },
  ], quiz: [
    q('to1','Why use a finite MCP timeout?',['To force success','To bound waiting on a stalled dependency','To skip validation','To hide failures'],1,'Bounded waits support responsiveness and predictable cleanup.'),
    q('to2','What can the user cancel in this app?',['Any completed review','A session still awaiting clarification','Another user’s session','A resource URI'],1,'Cancellation is restricted to the pre-analysis state.'),
    q('to3','What happens if processing is interrupted?',['Pretend it completed','Persist a safe failure/cancellation state','Drop all history','Retry forever'],1,'Terminal state and correlation context remain inspectable.'),
    q('to4','Should a partial MRTR be replayed automatically?',['Yes, unbounded','No, retry must be explicit and idempotent','Only with new answers','Only by admins'],1,'A partial exchange must not be silently duplicated.'),
    q('to5','What is a stable retryable error for?',['Concealing failure','Telling a caller a bounded retry may be appropriate','Creating legal advice','Changing scope'],1,'Retryability should guide the caller without leaking internals.'),
    q('to6','Does cancellation imply the MCP server result is valid?',['Yes','No, cancellation is a distinct terminal outcome','Only if the trace exists','Only for prompts'],1,'Cancellation is not successful completion.'),
    q('to7','What must cleanup preserve?',['Secrets','Safe state and correlation metadata','Raw documents','Hidden instructions'],1,'Cleanup and audit retain useful non-sensitive context.'),
  ]},
]
