import { useState } from 'react'
import { BookOpen, Link as LinkIcon, MessageSquare, ShieldCheck } from 'lucide-react'
import { Link, useParams } from 'react-router-dom'
import { topics, type Topic } from './contractKnowledge'

function Facts({ topic }: { topic: Topic }) {
  return <div className="fact-grid">{topic.facts.map((fact, index) => <article className="fact-item" key={fact.heading}><span className="fact-index">{String(index + 1).padStart(2, '0')}</span><div><h2>{fact.heading}</h2><p>{fact.body}</p></div></article>)}</div>
}

export function ContractKnowledgeBase() {
  const { topicId = 'roundtrips' } = useParams()
  const topic = topics.find((item) => item.id === topicId)
  if (!topic) return <section className="page"><h1>Topic not found</h1><Link to="/knowledge/roundtrips">Multi-round-trip requests</Link></section>
  return <section className="page knowledge-page"><header className="page-heading"><p className="eyebrow">KNOWLEDGE BASE / CHAPTER 07</p><h1>{topic.title}</h1><p>{topic.subtitle}</p></header>
    <nav className="knowledge-tabs" aria-label="Knowledge Base topics">{topics.map((item) => <Link className={item.id === topic.id ? 'selected' : ''} key={item.id} to={`/knowledge/${item.id}`}>{item.title}</Link>)}</nav>
    {topic.id === 'roundtrips' && <div className="about-banner contract-about"><div><p className="eyebrow">CONTRACT REVIEW / PERSISTED EXCHANGE</p><h2>Ask what is missing.<br/><em>Resume with evidence.</em></h2><p>Clarification, scoped retrieval and obligation candidates are separate, auditable turns.</p></div><div className="turn-diagram"><span>REQUEST</span><MessageSquare size={22}/><span>CLARIFY</span><MessageSquare size={22}/><span>REVIEW</span></div></div>}
    {topic.id === 'state-machine' && <div className="callout"><ShieldCheck size={20}/><p><strong>Server-owned states:</strong> awaiting clarification → analyzing → review ready; cancelled and failed are explicit terminal outcomes.</p></div>}
    {topic.id === 'obligations' && <div className="glossary-banner"><BookOpen size={23}/><div><strong>Review aid, not legal advice</strong><p>Obligation candidates cite synthetic clauses. Counsel must independently inspect the source and confirm any interpretation.</p></div></div>}
    <Facts topic={topic}/><article className="source-boundary"><h2>Implementation ownership</h2><p><code>contract_store.py</code> persists ordered turns and validates transitions; <code>contract_agent.py</code> orchestrates read-only context; <code>contract_mcp.py</code> owns domain capabilities.</p><Link to="/">Open review workflow</Link><Link to="/history"><LinkIcon size={15}/>Open review history</Link></article>
    <Link className="quiz-cta" to="/quiz">Check My Understanding <span>7 questions for this topic</span></Link>
  </section>
}

export function ContractQuiz() {
  const [topicId, setTopicId] = useState(topics[0].id)
  const [answers, setAnswers] = useState<Record<string, number>>({})
  const [graded, setGraded] = useState(false)
  const topic = topics.find((item) => item.id === topicId) ?? topics[0]
  const score = topic.quiz.filter((item) => answers[item.id] === item.answer).length
  return <section className="page quiz-page"><header className="page-heading"><p className="eyebrow">7 TOPICS / 49 QUESTIONS</p><h1>Check My Understanding</h1><p>Seven authored questions per topic. Review each explanation after grading.</p></header>
    <div className="topic-picker" role="group" aria-label="Quiz topic">{topics.map((item) => <button type="button" className={topicId === item.id ? 'selected' : ''} aria-pressed={topicId === item.id} key={item.id} onClick={() => { setTopicId(item.id); setAnswers({}); setGraded(false) }}>{item.title}<small>7 questions</small></button>)}</div>
    <form onSubmit={(event) => { event.preventDefault(); setGraded(true) }}>{graded && <div className="score-banner" role="status">Score: {score} / {topic.quiz.length}. Review each explanation.</div>}{topic.quiz.map((item, index) => <fieldset className="quiz-question" key={item.id}><legend><span>Q{index + 1}</span>{item.prompt}</legend>{item.options.map((option, optionIndex) => <label className={`quiz-option ${graded && optionIndex === item.answer ? 'correct' : ''}`} key={`${item.id}-${optionIndex}`}><input type="radio" name={item.id} required disabled={graded} checked={answers[item.id] === optionIndex} onChange={() => setAnswers((current) => ({ ...current, [item.id]: optionIndex }))}/>{option}</label>)}{graded && <p className="quiz-explanation">{item.explanation}</p>}</fieldset>)}{!graded ? <button className="primary-button" disabled={Object.keys(answers).length !== topic.quiz.length}>Check answers</button> : <button type="button" className="quiet-button" onClick={() => { setAnswers({}); setGraded(false) }}>Reset questions</button>}</form>
  </section>
}
