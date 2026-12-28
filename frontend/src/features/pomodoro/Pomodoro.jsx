import { useState } from 'react'

export default function Pomodoro({ timer, focusMinutes = 0, demo = false }) {
  const [customHours, setCustomHours] = useState(0)
  const [customMinutes, setCustomMinutes] = useState(30)
  const [customSeconds, setCustomSeconds] = useState(0)

  return (
    <div className="center">
      <div className="row center-row">
        {['focus', 'break'].map((m) => (
          <button key={m} className={`chip ${timer.mode === m ? 'on' : ''}`} onClick={() => timer.reset(m)}>
            {m === 'focus' ? 'Focus 25' : 'Break 5'}
          </button>
        ))}
        <button className={`chip ${timer.mode === 'custom' ? 'on' : ''}`} onClick={() => timer.setCustom({ hours: customHours, minutes: customMinutes, seconds: customSeconds })}>
          Custom
        </button>
      </div>
      {timer.mode === 'custom' && (
        <div className="row center-row custom-time">
          <label>
            Hours
            <input type="number" min="0" max="24" value={customHours} onChange={(e) => setCustomHours(e.target.value)} />
          </label>
          <label>
            Minutes
            <input type="number" min="0" max="59" value={customMinutes} onChange={(e) => setCustomMinutes(e.target.value)} />
          </label>
          <label>
            Seconds
            <input type="number" min="0" max="59" value={customSeconds} onChange={(e) => setCustomSeconds(e.target.value)} />
          </label>
          <button className="btn ghost" onClick={() => timer.setCustom({ hours: customHours, minutes: customMinutes, seconds: customSeconds })}>Set</button>
        </div>
      )}
      <p className="clock" aria-live="off">{timer.time}</p>
      <div className="row center-row">
        <button className="btn" onClick={timer.running ? timer.pause : timer.start}>{timer.running ? 'Pause' : 'Start'}</button>
        <button className="btn ghost" onClick={() => timer.reset()}>Reset</button>
      </div>
      {demo
        ? <p className="muted">Demo timer · sessions not saved</p>
        : focusMinutes > 0 && <p className="muted">Total focus saved: {focusMinutes} min</p>}
    </div>
  )
}
