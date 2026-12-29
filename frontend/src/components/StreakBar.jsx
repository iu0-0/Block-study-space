const FALLBACK_DAYS = ['M', 'T', 'W', 'T', 'F', 'S', 'S'].map((label, i) => ({
  date: String(i),
  label,
  active: false,
  today: i === 6,
}))

function PixelFlame({ active }) {
  return (
    <svg
      className={`streak-flame ${active ? 'lit' : ''}`}
      width="24"
      height="24"
      viewBox="0 0 12 12"
      shapeRendering="crispEdges"
      aria-hidden="true"
    >
      <rect x="5" y="1" width="2" height="2" fill={active ? '#ffe96a' : '#8e7c94'} />
      <rect x="4" y="3" width="4" height="2" fill={active ? '#ff9d2e' : '#7b6882'} />
      <rect x="3" y="5" width="6" height="4" fill={active ? '#ff6a2b' : '#65546c'} />
      <rect x="4" y="6" width="4" height="3" fill={active ? '#ffc94d' : '#8e7c94'} />
      <rect x="5" y="7" width="2" height="2" fill={active ? '#fff5c2' : '#a896af'} />
      <rect x="4" y="9" width="4" height="2" fill={active ? '#e04a2b' : '#4b3e52'} />
    </svg>
  )
}

export default function StreakBar({ streak, demo = false }) {
  const count = streak?.streakCount ?? 0
  const best = streak?.bestStreak ?? 0
  const activeToday = Boolean(streak?.activeToday)
  const days = streak?.days?.length === 7 ? streak.days : FALLBACK_DAYS
  const tooltip = demo
    ? 'Demo streak is not saved. Sign in to track daily streaks!'
    : activeToday
      ? `Active today · Best: ${best} ${best === 1 ? 'day' : 'days'}`
      : `Study today to grow your streak · Best: ${best} ${best === 1 ? 'day' : 'days'}`

  return (
    <div
      className={`streak-bar ${activeToday ? 'lit' : ''} ${demo ? 'demo' : ''}`}
      role="status"
      aria-label={demo ? 'Demo streak preview' : `${count} day study streak, best ${best}`}
      data-tooltip={tooltip}
    >
      <PixelFlame active={activeToday && !demo} />
      <div className="streak-meta">
        <strong className="streak-count">
          {demo ? 'Demo' : `${count} ${count === 1 ? 'day' : 'days'}`}
        </strong>
        <span className="streak-sub">
          {demo ? 'Not saved' : `Best ${best}`}
        </span>
      </div>
      <div className="streak-blocks" aria-hidden="true">
        {days.map((day) => (
          <span
            key={day.date}
            className={`streak-block ${day.active ? 'on' : ''} ${day.today ? 'today' : ''}`}
          >
            {day.label}
          </span>
        ))}
      </div>
    </div>
  )
}
