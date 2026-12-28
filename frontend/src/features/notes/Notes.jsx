import { useState } from 'react'
import PixelIcon from '../../components/PixelIcon.jsx'
import { dictate } from '../../lib/api.js'
import { useRecorder } from '../../lib/useRecorder.js'

const SAVE_LABELS = {
  demo: 'Demo · Not saved',
  loading: 'Loading backup…',
  saving: 'Saving…',
  saved: 'Backed up to account',
  error: 'Backup failed',
}

export default function Notes({ notes, setNotes, language, demo = false, saveState = 'saved' }) {
  const [notice, setNotice] = useState('')
  const voice = useRecorder(language, (text) => text && setNotes((n) => (n ? n + '\n' : '') + text), dictate)

  function toggleVoice() {
    if (demo) {
      setNotice('Sign in to use voice notes.')
      return
    }
    setNotice('')
    voice.toggle()
  }

  function download() {
    const a = document.createElement('a')
    a.href = URL.createObjectURL(new Blob([notes], { type: 'text/plain' }))
    a.download = 'study-notes.txt'
    a.click()
    URL.revokeObjectURL(a.href)
  }

  return (
    <>
      <textarea rows="10" value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Type your notes, or record them." aria-label="Notes" />
      <div className="row">
        <button className="btn" onClick={toggleVoice} disabled={!demo && voice.status === 'working'}>
          <PixelIcon name="mic" size={18} />
          {voice.status === 'recording' ? 'Stop' : voice.status === 'working' ? 'Writing…' : 'Voice note'}
        </button>
        <button className="btn ghost" onClick={download} disabled={!notes}>Download</button>
        <span className="muted push">{SAVE_LABELS[demo ? 'demo' : saveState] || SAVE_LABELS.saved}</span>
      </div>
      {(notice || voice.error) && <p className="error">{notice || voice.error}</p>}
    </>
  )
}
