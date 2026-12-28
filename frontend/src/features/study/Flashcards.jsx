import { useState } from 'react'
import { makeFlashcards } from '../../lib/api.js'
import { DEMO_FLASHCARDS } from '../../lib/demo.js'

export default function Flashcards({ doc, demo = false }) {
  const [queue, setQueue] = useState(null)
  const [flipped, setFlipped] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function load() {
    setBusy(true)
    setError('')
    try {
      setQueue(demo ? DEMO_FLASHCARDS : await makeFlashcards(doc?.id))
      setFlipped(false)
    } catch (e) {
      setError(e.message)
    }
    setBusy(false)
  }

  function rate(known) {
    // A missed card goes to the back of the queue. Leitner scheduling belongs in the backend.
    setQueue(([first, ...rest]) => (known ? rest : [...rest, first]))
    setFlipped(false)
  }

  if (!queue?.length)
    return (
      <div className="center">
        <p className="muted">{queue ? 'All cards done.' : doc ? `Cards from ${doc.name}` : 'Upload a PDF in chat first.'}</p>
        <button className="btn" onClick={load} disabled={busy || !doc}>{busy ? 'Making cards…' : 'Make flashcards'}</button>
        {error && <p className="error">{error}</p>}
      </div>
    )

  return (
    <div className="center">
      <p className="muted">{queue.length} left</p>
      <button className="card" onClick={() => setFlipped(!flipped)}>
        {flipped ? queue[0].back : queue[0].front}
        <span className="muted">{flipped ? 'Answer' : 'Click to flip'}</span>
      </button>
      <div className="row center-row">
        <button className="btn ghost" onClick={() => rate(false)}>Review again</button>
        <button className="btn" onClick={() => rate(true)}>I knew it</button>
      </div>
    </div>
  )
}
