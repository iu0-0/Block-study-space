const PARTICLES = [
  { left: '6%', delay: '0s', duration: '11s', size: 8 },
  { left: '16%', delay: '-3s', duration: '14s', size: 6 },
  { left: '28%', delay: '-7s', duration: '12s', size: 9 },
  { left: '41%', delay: '-2s', duration: '15s', size: 7 },
  { left: '54%', delay: '-5s', duration: '11.5s', size: 8 },
  { left: '67%', delay: '-9s', duration: '13.5s', size: 6 },
  { left: '79%', delay: '-4s', duration: '12.5s', size: 9 },
  { left: '91%', delay: '-6s', duration: '14.5s', size: 7 },
]

export default function Ambience() {
  return (
    <div className="ambience" aria-hidden="true">
      {PARTICLES.map((p, index) => (
        <i
          key={index}
          style={{
            left: p.left,
            width: `${p.size}px`,
            height: `${p.size}px`,
            animationDelay: p.delay,
            animationDuration: p.duration,
          }}
        />
      ))}
    </div>
  )
}
