import { useState } from 'react'
import { makeQuiz } from '../../lib/api.js'
import { DEMO_QUIZ } from '../../lib/demo.js'

export default function Quiz({ doc, demo = false }) {
  const [questions, setQuestions] = useState([])
  const [index, setIndex] = useState(0)
  const [choice, setChoice] = useState(null)
  const [score, setScore] = useState(0)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function start() {
    setBusy(true)
    setError('')
    try {
      setQuestions(demo ? DEMO_QUIZ : await makeQuiz(doc?.id))
      setIndex(0)
      setScore(0)
      setChoice(null)
    } catch (e) {
      setError(e.message)
    }
    setBusy(false)
  }

  const q = questions[index]
  if (!q)
    return (
      <div className="center">
        {questions.length > 0 && <p className="clock small">{score} / {questions.length}</p>}
        <p className="muted">{doc ? `Questions from ${doc.name}` : 'Upload a PDF in chat first.'}</p>
        <button className="btn" onClick={start} disabled={busy || !doc}>
          {busy ? 'Making quiz…' : questions.length ? 'New quiz' : 'Start quiz'}
        </button>
        {error && <p className="error">{error}</p>}
      </div>
    )

  function answer(i) {
    setChoice(i)
    if (i === q.answer) setScore((s) => s + 1)
  }

  return (
    <>
      <p className="muted">Question {index + 1} of {questions.length}</p>
      <p><strong>{q.question}</strong></p>
      {q.options.map((o, i) => (
        <button key={o} className={`option ${choice !== null && i === q.answer ? 'right' : ''} ${choice === i && i !== q.answer ? 'wrong' : ''}`}
          disabled={choice !== null} onClick={() => answer(i)}>
          {o}{choice !== null && i === q.answer ? ' ✓' : ''}{choice === i && i !== q.answer ? ' ✕' : ''}
        </button>
      ))}
      {choice !== null && (
        <>
          <p>{q.explanation}</p>
          <button className="btn" onClick={() => { setIndex(index + 1); setChoice(null) }}>
            {index + 1 === questions.length ? 'See score' : 'Next'}
          </button>
        </>
      )}
    </>
  )
}
