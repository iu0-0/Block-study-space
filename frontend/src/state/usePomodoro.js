import { useEffect, useState } from 'react'

export const MODES = { focus: 25 * 60, break: 5 * 60 }

// Counts down against a target timestamp, so it stays accurate in a background tab.
export function usePomodoro() {
  const [mode, setMode] = useState('focus')
  const [left, setLeft] = useState(MODES.focus)
  const [endsAt, setEndsAt] = useState(null)
  const [customSeconds, setCustomSeconds] = useState(25 * 60)

  useEffect(() => {
    if (!endsAt) return
    const id = setInterval(() => {
      const s = Math.max(0, Math.ceil((endsAt - Date.now()) / 1000))
      setLeft(s)
      if (s === 0) {
        const next = mode === 'break' ? 'focus' : 'break'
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
      setLeft(m === 'custom' ? customSeconds : MODES[m])
    },
    setCustom: ({ hours = 0, minutes = 0, seconds = 0 } = {}) => {
      const safeHours = Math.min(24, Math.max(0, Math.floor(Number(hours) || 0)))
      const safeMinutes = Math.min(59, Math.max(0, Math.floor(Number(minutes) || 0)))
      const safeSeconds = Math.min(59, Math.max(0, Math.floor(Number(seconds) || 0)))
      const totalSeconds = Math.max(1, safeHours * 3600 + safeMinutes * 60 + safeSeconds)
      setEndsAt(null)
      setCustomSeconds(totalSeconds)
      setMode('custom')
      setLeft(totalSeconds)
    },
  }
}
