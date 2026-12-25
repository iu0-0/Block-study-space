import { useEffect, useState } from 'react'

// useState that survives a page refresh. Falls back to memory if storage is blocked.
export function useStored(key, initial) {
  const [value, setValue] = useState(() => {
    try {
      const saved = localStorage.getItem('bss:' + key)
      return saved === null ? initial : JSON.parse(saved)
    } catch {
      return initial
    }
  })
  useEffect(() => {
    try {
      localStorage.setItem('bss:' + key, JSON.stringify(value))
    } catch {
      /* storage unavailable: keep in memory */
    }
  }, [key, value])
  return [value, setValue]
}
