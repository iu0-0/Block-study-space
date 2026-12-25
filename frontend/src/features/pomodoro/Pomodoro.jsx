export default function Pomodoro({ timer }) {
  return (
    <div className="center">
      <div className="row center-row">
        {['focus', 'break'].map((m) => (
          <button key={m} className={`chip ${timer.mode === m ? 'on' : ''}`} onClick={() => timer.reset(m)}>
            {m === 'focus' ? 'Focus 25' : 'Break 5'}
          </button>
        ))}
      </div>
      <p className="clock" aria-live="off">{timer.time}</p>
      <div className="row center-row">
        <button className="btn" onClick={timer.running ? timer.pause : timer.start}>{timer.running ? 'Pause' : 'Start'}</button>
        <button className="btn ghost" onClick={() => timer.reset()}>Reset</button>
      </div>
    </div>
  )
}
