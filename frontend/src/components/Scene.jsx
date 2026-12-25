import { useEffect, useRef } from 'react'

// Original voxel-style landscape drawn on a low-resolution canvas and scaled up.
const W = 480
const H = 270

const SKY = {
  light: ['#6d6bb8', '#8e74bd', '#b57fbb', '#dd8fae', '#f4a593', '#ffc58a', '#ffdf9e'],
  dark: ['#141236', '#1c1846', '#261f57', '#332766', '#433073', '#553a7c', '#6b4683'],
}

function seeded(seed) {
  return () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646
}

function draw(ctx, theme) {
  const dark = theme === 'dark'
  const rnd = seeded(7)
  const box = (x, y, w, h, c) => {
    ctx.fillStyle = c
    ctx.fillRect(Math.round(x), Math.round(y), Math.round(w), Math.round(h))
  }
  const pick = (list) => list[Math.floor(rnd() * list.length)]

  SKY[theme].forEach((c, i) => box(0, i * 25, W, 26, c))

  if (dark) {
    for (let i = 0; i < 90; i++) box(rnd() * W, rnd() * 130, 1, 1, pick(['#ffffff', '#c9c4ff', '#8f8ad0']))
    box(354, 34, 20, 20, '#dfeaff')
    box(358, 38, 5, 5, '#b9cbf0')
    box(366, 46, 4, 4, '#b9cbf0')
  } else {
    box(352, 138, 26, 26, '#fff3b8')
    box(349, 141, 32, 20, '#ffe89a')
    box(354, 140, 22, 22, '#fffbe0')
    for (const [x, y] of [[300, 36], [404, 74], [196, 20]]) {
      box(x, y, 36, 6, '#e9a0c4')
      box(x + 10, y - 5, 22, 5, '#f2b6cf')
      box(x - 12, y + 6, 30, 4, '#cf88bb')
    }
  }

  // two mountain ridges
  const ridge = (base, color, peaks, step) => {
    for (let x = 0; x < W; x += step) {
      let h = 8
      for (const [px, ph] of peaks) h = Math.max(h, ph - Math.abs(x - px) * 0.55)
      h = Math.round(h / step) * step
      box(x, base - h, step, h, color)
    }
  }
  ridge(176, dark ? '#2c2560' : '#a578a8', [[150, 40], [300, 58], [450, 46]], 6)
  ridge(180, dark ? '#211d4c' : '#7d5a86', [[230, 28], [392, 34]], 4)

  // field
  box(0, 176, W, H - 176, dark ? '#1f2a2c' : '#5d6b34')
  box(0, 176, W, 3, dark ? '#33424a' : '#93a44c')

  const tree = (x, y, s) => {
    box(x - s / 2, y - s * 3, s, s * 3, dark ? '#2a1c2c' : '#5a3a30')
    const leaf = dark ? ['#1d3a30', '#244236'] : ['#4e5e2e', '#63752f']
    for (let i = -3; i <= 2; i++)
      for (let j = 0; j < 3; j++) {
        if (j === 0 && (i === -3 || i === 2)) continue
        box(x + i * s, y - s * 6 + j * s, s, s, pick(leaf))
      }
  }
  tree(190, 180, 4)
  tree(222, 178, 4)
  tree(330, 179, 3)
  tree(408, 182, 4)
  tree(462, 180, 5)

  // lavender, small far away and larger up close
  const bloom = dark ? ['#6a52a8', '#7c5fb8', '#9772c4', '#54669c'] : ['#b47ad0', '#c79bf0', '#d886c8', '#9a70c8']
  for (let y = 182; y < H + 8; y += 3) {
    const s = 1 + Math.floor((y - 180) / 26)
    for (let x = 0; x < W; x += s * 5) {
      if (rnd() < 0.2) continue
      const jx = x + rnd() * s * 2
      box(jx, y, 1, s * 3, dark ? '#2f4a3a' : '#6f8438')
      box(jx - s / 2, y - s, s + 1, s + 1, pick(bloom))
      if (s > 1) {
        const c = pick(bloom)
        box(jx - s / 2, y - s * 2, s + 1, s, c)
        box(jx, y - s * 3, s, s, c)
      }
    }
  }

  // study nook: deck, post, shelves
  box(0, 236, 170, 34, dark ? '#4a2c2c' : '#8a5536')
  for (let x = 0; x < 170; x += 17) box(x, 236, 1, 34, '#3b2233')
  box(0, 236, 170, 3, dark ? '#6b4038' : '#b9764a')
  box(0, 70, 62, 166, dark ? '#33202c' : '#6a3d2a')
  for (const y of [128, 160, 192]) {
    for (let x = 4; x < 56; x += 6) {
      const h = 14 + Math.floor(rnd() * 8)
      box(x, y - h, 5, h, pick(['#a3463c', '#54669c', '#7a4a69', '#4e5e2e', '#c98b45']))
      box(x + 1, y - h + 3, 3, 1, '#f3d9b0')
    }
    box(0, y, 66, 4, dark ? '#5a3830' : '#a96a3e')
  }
  box(64, 76, 7, 160, dark ? '#472c2a' : '#8a5536')

  // lantern with warm glow
  const glow = ctx.createRadialGradient(68, 112, 4, 68, 112, 56)
  glow.addColorStop(0, 'rgba(255,184,80,.55)')
  glow.addColorStop(1, 'rgba(255,184,80,0)')
  ctx.fillStyle = glow
  ctx.fillRect(12, 56, 112, 112)
  box(55, 96, 26, 4, '#3b2233')
  box(65, 88, 6, 8, '#3b2233')
  box(58, 100, 20, 24, '#4a2c2c')
  box(61, 103, 6, 18, '#ffc94d')
  box(69, 103, 6, 18, '#ffe08a')
  box(55, 124, 26, 4, '#3b2233')

  // overhanging leaves and blossoms
  const leaves = dark ? ['#1d3a30', '#244236', '#2d4a38'] : ['#4e5e2e', '#63752f', '#93a44c']
  for (let i = 0; i < 520; i++) {
    const x = rnd() * 165
    const limit = x < 40 ? 100 : 62 - (x - 40) * 0.38
    box(Math.floor(x / 5) * 5, Math.floor((rnd() * Math.max(limit, 6)) / 5) * 5, 5, 6, pick(leaves))
  }
  for (let i = 0; i < 28; i++) box(rnd() * 130, rnd() * 46, 4, 4, pick(dark ? ['#8a4e89', '#a768a0'] : ['#f29ac0', '#ffc2d8']))

  // cushion bench
  box(82, 212, 6, 26, '#5a3a30')
  box(142, 212, 6, 26, '#5a3a30')
  box(76, 208, 78, 7, '#8a5536')
  box(78, 194, 74, 14, dark ? '#8d79ad' : '#e6d3ef')
  box(78, 194, 74, 3, dark ? '#a794c4' : '#fff1fa')

  // sleeping cat
  const fur = dark ? '#9a93a8' : '#cfc6cc'
  const stripe = dark ? '#6f687e' : '#958a96'
  box(88, 178, 40, 17, fur)
  box(84, 188, 10, 7, stripe)
  for (const x of [96, 106, 116]) box(x, 178, 4, 7, stripe)
  box(118, 172, 24, 21, fur)
  box(119, 167, 6, 6, fur)
  box(135, 167, 6, 6, fur)
  box(121, 169, 2, 3, '#e99aa8')
  box(137, 169, 2, 3, '#e99aa8')
  box(122, 180, 5, 1.6, '#3b2233')
  box(133, 180, 5, 1.6, '#3b2233')
  box(128, 184, 4, 2, '#d9707f')
  box(120, 193, 9, 3, '#fff6ee')
  box(132, 193, 9, 3, '#fff6ee')

  // candles
  for (const [x, y] of [[30, 222], [44, 228]]) {
    box(x, y, 6, 236 - y, '#f6e6d0')
    box(x + 2, y - 5, 2, 4, '#ffc94d')
  }
}

export default function Scene({ theme }) {
  const ref = useRef(null)
  useEffect(() => {
    const ctx = ref.current.getContext('2d')
    ctx.imageSmoothingEnabled = false
    draw(ctx, theme)
  }, [theme])
  return <canvas ref={ref} width={W} height={H} className="scene" aria-hidden="true" />
}
