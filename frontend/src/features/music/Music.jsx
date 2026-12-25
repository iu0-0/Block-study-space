import { useEffect, useRef, useState } from 'react'
import PixelIcon from '../../components/PixelIcon.jsx'

// Placeholder lo-fi loop generated in the browser. Replace with the admin's
// royalty-free tracks (GET /tracks) once the backend exists.
const CHORDS = [[220, 261.6, 329.6, 392], [174.6, 220, 261.6, 329.6], [261.6, 329.6, 392, 493.9], [196, 246.9, 293.7, 349.2]]

export default function Music() {
  const [playing, setPlaying] = useState(false)
  const audio = useRef(null)

  function stop() {
    if (!audio.current) return
    clearInterval(audio.current.loop)
    audio.current.ctx.close()
    audio.current = null
  }

  function toggle() {
    if (playing) {
      stop()
      return setPlaying(false)
    }
    const Ctx = window.AudioContext || window.webkitAudioContext
    const ctx = new Ctx()
    const filter = ctx.createBiquadFilter()
    filter.frequency.value = 900
    filter.connect(ctx.destination)
    let n = 0
    const chord = () => {
      const t = ctx.currentTime
      CHORDS[n++ % CHORDS.length].forEach((f, i) => {
        const o = ctx.createOscillator()
        const g = ctx.createGain()
        o.type = 'triangle'
        o.frequency.value = f
        g.gain.setValueAtTime(0, t + i * 0.09)
        g.gain.linearRampToValueAtTime(0.05, t + i * 0.09 + 0.3)
        g.gain.exponentialRampToValueAtTime(0.001, t + 3.4)
        o.connect(g).connect(filter)
        o.start(t + i * 0.09)
        o.stop(t + 3.5)
      })
    }
    chord()
    audio.current = { ctx, loop: setInterval(chord, 3200) }
    setPlaying(true)
  }

  useEffect(() => stop, [])

  return (
    <button className="now-playing" onClick={toggle} aria-pressed={playing}>
      <span className={playing ? 'spin' : ''}><PixelIcon name="disc" size={40} /></span>
      <span className={`wave ${playing ? 'live' : ''}`} aria-hidden="true">{Array.from({ length: 11 }, (_, i) => <i key={i} style={{ '--i': i, height: 6 + ((i * 7) % 5) * 5 }} />)}</span>
      <span className="track">
        <small>{playing ? 'Now playing' : 'Click to play'}</small>
        <strong>Lo-Fi Study Beats</strong>
      </span>
    </button>
  )
}
