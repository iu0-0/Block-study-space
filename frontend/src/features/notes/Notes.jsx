import PixelIcon from '../../components/PixelIcon.jsx'
import { useRecorder } from '../../lib/useRecorder.js'

export default function Notes({ notes, setNotes, language }) {
  const voice = useRecorder(language, (text) => setNotes((n) => (n ? n + '\n' : '') + text))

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
        <button className="btn" onClick={voice.toggle} disabled={voice.status === 'working'}>
          <PixelIcon name="mic" size={18} />
          {voice.status === 'recording' ? 'Stop' : voice.status === 'working' ? 'Writing…' : 'Voice note'}
        </button>
        <button className="btn ghost" onClick={download} disabled={!notes}>Download</button>
        <span className="muted push">Saved automatically</span>
      </div>
      {voice.error && <p className="error">{voice.error}</p>}
    </>
  )
}
