import { useEffect, useRef, useState } from 'react'
import { transcribe } from './api.js'

const MAX_MS = 29000 // the Sarvam REST speech API takes clips up to 30 s

export function useRecorder(language, onText, transcribeFn = transcribe) {
  const [status, setStatus] = useState('idle') // idle | recording | working
  const [error, setError] = useState('')
  const rec = useRef(null)
  const timer = useRef(null)

  const stop = () => rec.current?.state === 'recording' && rec.current.stop()

  async function start() {
    setError('')
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      const chunks = []
      const r = new MediaRecorder(stream)
      r.ondataavailable = (e) => chunks.push(e.data)
      r.onstop = async () => {
        clearTimeout(timer.current)
        stream.getTracks().forEach((t) => t.stop())
        setStatus('working')
        try {
          const { text } = await transcribeFn(new Blob(chunks, { type: r.mimeType }), language)
          onText(text)
        } catch (e) {
          setError(e.message)
        }
        setStatus('idle')
      }
      rec.current = r
      r.start()
      setStatus('recording')
      timer.current = setTimeout(stop, MAX_MS)
    } catch {
      setError('Microphone is not available. Allow access and try again.')
    }
  }

  useEffect(() => stop, [])
  return { status, error, toggle: () => (status === 'recording' ? stop() : start()) }
}
