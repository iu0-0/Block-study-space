import { useEffect, useState } from 'react'

export const MODES = { focus: 25 * 60, break: 5 * 60 }

// Counts down against a target timestamp, so it stays accurate in a background tab.
export function usePomodoro() {
  const [mode, setMode] = useState('focus')
  const [left, setLeft] = useState(MODES.focus)
  const [endsAt, setEndsAt] = useState(null)

  useEffect(() => {
    if (!endsAt) return
    const id = setInterval(() => {
      const s = Math.max(0, Math.ceil((endsAt - Date.now()) / 1000))
      setLeft(s)
      if (s === 0) {
        const next = mode === 'focus' ? 'break' : 'focus'
        setEndsAt(null)
        setMode(next)
        setLeft(MODES[next])
      }
    }, 250)
    return () => clearInterval(id)
  }, [endsAt, mode])

  return {
    mode,
    running: endsAt !== null,
    time: `${String(Math.floor(left / 60)).padStart(2, '0')}:${String(left % 60).padStart(2, '0')}`,
    start: () => setEndsAt((e) => e ?? Date.now() + left * 1000),
    pause: () => setEndsAt(null),
    reset: (m = mode) => {
      setEndsAt(null)
      setMode(m)
      setLeft(MODES[m])
    },
  }
}
