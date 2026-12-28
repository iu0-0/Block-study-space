import { useCallback, useEffect, useRef, useState } from 'react'
import PixelIcon from '../../components/PixelIcon.jsx'
import { askQuestion, fetchSpeech, getChatHistory, LANGUAGES, uploadDocument } from '../../lib/api.js'
import { demoAnswer } from '../../lib/demo.js'
import { useRecorder } from '../../lib/useRecorder.js'
import { createVivaSession, MAX_VIVA_SECONDS } from '../../lib/viva.js'

const SUGGESTIONS = ['Explain this simply', 'Summarise the key points', 'Give an example', 'What might be asked in a viva?', 'Make a quiz']
const formatClock = (s) => `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`

export default function Chat({ doc, setDoc, language, setLanguage, actions, demo = false, open = true }) {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [speakingId, setSpeakingId] = useState(null)
  const [vivaState, setVivaState] = useState('idle') // idle | connecting | active
  const [vivaLeft, setVivaLeft] = useState(MAX_VIVA_SECONDS)
  const end = useRef(null)
  const audioRef = useRef(null)
  const speechAbortRef = useRef(null)
  const speechRunRef = useRef(0)
  const vivaRef = useRef(null)
  const voice = useRecorder(language, setInput)
  const canSpeak = LANGUAGES.find((l) => l.code === language)?.voice

  const stopViva = useCallback(() => {
    if (vivaRef.current) {
      const session = vivaRef.current
      vivaRef.current = null
      session.stop()
    }
    setVivaState('idle')
    setVivaLeft(MAX_VIVA_SECONDS)
  }, [])

  const stopSpeech = useCallback(() => {
    speechRunRef.current += 1
    if (speechAbortRef.current) {
      speechAbortRef.current.abort()
      speechAbortRef.current = null
    }
    if (audioRef.current) {
      const audio = audioRef.current
      audioRef.current = null
      audio.onended = null
      audio.onerror = null
      audio.pause()
      audio.currentTime = 0
      audio.src = ''
    }
    setSpeakingId(null)
  }, [])

  useEffect(() => {
    if (!open) {
      stopSpeech()
      stopViva()
    }
  }, [open, stopSpeech, stopViva])

  useEffect(() => {
    stopSpeech()
    stopViva()
  }, [doc?.id, stopSpeech, stopViva])

  useEffect(() => () => {
    stopSpeech()
    stopViva()
  }, [stopSpeech, stopViva])

  useEffect(() => {
    if (demo || !doc?.id || doc.demo) {
      setMessages([])
      return
    }
    let cancelled = false
    getChatHistory(doc.id).then((items) => {
      if (!cancelled) setMessages(items)
    }, () => {})
    return () => { cancelled = true }
  }, [doc?.id, doc?.demo, demo])

  useEffect(() => {
    end.current?.scrollIntoView({ block: 'nearest' }) // braces matter: an effect must not return this value
  }, [messages, busy])

  const push = (role, text, extra) => setMessages((m) => [...m, { id: crypto.randomUUID?.() ?? Math.random(), role, text, ...extra }])

  function runActions(list) {
    list?.forEach(({ name, value }) => {
      if (name === 'add_todo') actions.addTodo(value)
      if (name === 'save_note') actions.addNote(value)
      if (name === 'start_timer') actions.startTimer()
      if (name === 'make_quiz') actions.open('quiz')
      if (name === 'make_flashcards') actions.open('cards')
    })
  }

  async function send(question) {
    const q = question.trim()
    if (!q || busy) return
    setInput('')
    setError('')
    const current = messages
    push('user', q)
    if (!doc) return setError('Upload a PDF first.')
    if (demo) {
      const res = demoAnswer(q, current)
      push('bot', res.text, { pages: res.pages, language })
      runActions(res.actions)
      return
    }
    setBusy(true)
    try {
      const res = await askQuestion({ documentId: doc?.id, question: q, language })
      push('bot', res.text, { pages: res.pages, language })
      runActions(res.actions)
    } catch (e) {
      setError(e.message)
    }
    setBusy(false)
  }

  async function upload(e) {
    const file = e.target.files[0]
    e.target.value = ''
    if (!file) return
    if (demo) return setError('Sign in to upload and analyze your own PDFs.')
    if (!/\.pdf$/i.test(file.name)) return setError('Choose a PDF file.')
    setError('')
    setBusy(true)
    try {
      setDoc(await uploadDocument(file))
    } catch (err) {
      setError(err.message)
    }
    setBusy(false)
  }

  async function handleSpeak(message, lang) {
    if (speakingId === message.id) {
      stopSpeech()
      return
    }
    if (demo) {
      setError('Sign in to use voice playback.')
      return
    }
    stopSpeech()
    setError('')
    const runId = speechRunRef.current
    const controller = new AbortController()
    speechAbortRef.current = controller
    setSpeakingId(message.id)

    try {
      const audioData = await fetchSpeech(message.text, lang, controller.signal)
      if (runId !== speechRunRef.current || controller.signal.aborted) return
      speechAbortRef.current = null
      const audio = new Audio('data:audio/wav;base64,' + audioData)
      audioRef.current = audio
      audio.onended = () => {
        if (runId === speechRunRef.current) stopSpeech()
      }
      audio.onerror = () => {
        if (runId === speechRunRef.current) {
          stopSpeech()
          setError('Could not play audio.')
        }
      }
      await audio.play()
    } catch (e) {
      if (runId !== speechRunRef.current || controller.signal.aborted || e?.name === 'AbortError') return
      stopSpeech()
      setError(e.message)
    }
  }

  function handleVoice() {
    if (demo) return setError('Sign in to use voice input.')
    setError('')
    voice.toggle()
  }

  function toggleViva() {
    if (vivaState !== 'idle') {
      stopViva()
      return
    }
    if (demo) return setError('Sign in to start live Viva practice.')
    if (!doc) return setError('Upload a PDF first.')
    stopSpeech()
    setError('')
    const session = createVivaSession({
      documentId: doc.id,
      language,
      onState: (state) => {
        setVivaState(state)
        if (state === 'idle') vivaRef.current = null
      },
      onTick: setVivaLeft,
      onTranscript: ({ role, text }) => {
        push(role === 'user' ? 'user' : 'bot', text, { language })
      },
      onError: (msg) => setError(msg),
    })
    vivaRef.current = session
    session.start()
  }

  return (
    <div className="chat">
      <div className="row">
        <label className="btn ghost file">
          {doc ? 'Change PDF' : 'Upload PDF'}
          <input type="file" accept="application/pdf" onChange={upload} />
        </label>
        <span className="muted ellipsis">{doc ? doc.name : 'No PDF yet'}</span>
        <select className="push" value={language} onChange={(e) => setLanguage(e.target.value)} aria-label="Answer language">
          {LANGUAGES.map((l) => <option key={l.code} value={l.code}>{l.name}</option>)}
        </select>
      </div>

      <div className="messages" aria-live="polite">
        {messages.length === 0 && (
          <p className="muted">
            {demo
              ? 'Demo Space: try a suggestion chip or type “add task revise graphs” or “start timer”.'
              : 'Ask about your PDF, or try “add task revise graphs” or “start timer”.'}
          </p>
        )}
        {messages.map((m) => (
          <div key={m.id} className={`msg ${m.role}`}>
            {m.text}
            {m.role === 'bot' && (
              <div className="msg-tools">
                {m.pages?.length > 0 && <span>Page {m.pages.join(', ')}</span>}
                <button
                  onClick={() => handleSpeak(m, m.language || language)}
                  disabled={speakingId !== m.id && !demo && !LANGUAGES.find((l) => l.code === (m.language || language))?.voice}
                >
                  {speakingId === m.id ? 'Stop' : 'Read aloud'}
                </button>
                <button onClick={() => actions.addNote(m.text)}>Add to notes</button>
              </div>
            )}
          </div>
        ))}
        {busy && <p className="muted">Working…</p>}
        <div ref={end} />
      </div>

      {!canSpeak && <p className="muted">Voice output is not available in this language.</p>}
      {(error || voice.error) && <p className="error">{error || voice.error}</p>}

      <div className="suggestions">
        <button
          type="button"
          className={`chip ${vivaState !== 'idle' ? 'on' : ''}`}
          onClick={toggleViva}
          disabled={!doc && vivaState === 'idle'}
        >
          {vivaState === 'connecting'
            ? 'Stop viva'
            : vivaState === 'active'
              ? `Stop viva (${formatClock(vivaLeft)})`
              : 'Viva practice'}
        </button>
        {SUGGESTIONS.map((s) => <button key={s} className="chip" onClick={() => send(s)}>{s}</button>)}
      </div>
      <form className="row" onSubmit={(e) => { e.preventDefault(); send(input) }}>
        <input value={input} onChange={(e) => setInput(e.target.value)} placeholder="Ask a question" aria-label="Question" />
        <button type="button" className={`btn ghost square ${voice.status === 'recording' ? 'rec' : ''}`} onClick={handleVoice}
          disabled={!demo && voice.status === 'working'} aria-label={voice.status === 'recording' ? 'Stop recording' : 'Ask by voice'}
          data-tooltip={voice.status === 'recording' ? 'Stop recording' : 'Ask by voice'} data-tooltip-pos="top-end">
          <PixelIcon name="mic" size={18} />
        </button>
        <button className="btn" disabled={busy || !input.trim()}>Send</button>
      </form>
    </div>
  )
}
