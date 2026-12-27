import { useRef, useState } from 'react'

// A movable window. It stays mounted while closed, so its content is never lost.
export default function Panel({ title, open, onClose, onFocus, z, x, y, width = 360, children }) {
  const [pos, setPos] = useState({ x, y })
  const drag = useRef(null)

  function down(e) {
    if (e.target.closest('button')) return
    drag.current = { dx: e.clientX - pos.x, dy: e.clientY - pos.y }
    e.currentTarget.setPointerCapture(e.pointerId)
  }
  function move(e) {
    if (!drag.current) return
    setPos({
      x: Math.min(Math.max(0, e.clientX - drag.current.dx), window.innerWidth - 80),
      y: Math.min(Math.max(60, e.clientY - drag.current.dy), window.innerHeight - 60),
    })
  }

  return (
    <section className="panel" role="dialog" aria-label={title} hidden={!open} onPointerDownCapture={onFocus}
      style={{ left: `min(${pos.x}px, calc(100vw - ${width}px - 8px))`, top: pos.y, width, zIndex: z }}>
      <header className="panel-head" onPointerDown={down} onPointerMove={move} onPointerUp={() => (drag.current = null)}>
        <h2>{title}</h2>
        <button className="icon-btn" onClick={onClose} aria-label={`Close ${title}`} data-tooltip={`Close ${title}`} data-tooltip-pos="left">✕</button>
      </header>
      <div className="panel-body">{children}</div>
    </section>
  )
}
