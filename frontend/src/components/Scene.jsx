import { useEffect, useRef } from 'react'

export default function Scene({ theme }) {
  const ref = useRef(null)

  useEffect(() => {
    const video = ref.current
    if (!video) return
    video.load()
    video.play().catch(() => {})
  }, [theme])

  return (
    <video
      ref={ref}
      className="scene"
      src={theme === 'dark' ? '/backgrounds/night.mp4' : '/backgrounds/day.mp4'}
      muted
      loop
      autoPlay
      playsInline
      aria-hidden="true"
    />
  )
}
