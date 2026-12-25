// Original pixel icons drawn as text grids. One character = one pixel.
const C = {
  k: '#3b2233', w: '#fff6ee', y: '#ffc94d', o: '#e8862e', r: '#d9573b', p: '#c79bf0',
  v: '#8a4e89', g: '#93a44c', d: '#4e5e2e', b: '#7888ce', s: '#e9b48c', h: '#6a3d2a', c: '#f4a593',
}
const ICONS = {
  logo: ['....kkkk....', '..kkppppkk..', 'kkppppppppkk', 'kvkkppppkkbk', 'kvvvkkkkbbbk', 'kvvvvkkbbbbk', 'kvvvvkkbbbbk', 'kvvvvkkbbbbk', 'kkvvvkkbbbkk', '..kkvkkbkk..', '....kkkk....'],
  todo: ['....kkkk....', '.kkkyyyykkk.', '.khwwwwwwhk.', '.khgwwkkwhk.', '.khwgwwwwhk.', '.khwwwwwwhk.', '.khgwwkkwhk.', '.khwgwwwwhk.', '.khwwwwwwhk.', '.kkkkkkkkkk.'],
  timer: ['....kkkk....', '.....kk.....', '...kkookk...', '..koowwook..', '.kowwkwwwok.', '.kowwkwwwok.', '.kowwkkkwok.', '.kowwwwwwok.', '..koowwook..', '...kkkkkk...'],
  notes: ['............', 'kkkkk..kkkkk', 'kwwwwkkwwwwk', 'kwhhwkkwhhwk', 'kwwwwkkwwwwk', 'kwhhwkkwhhwk', 'kwwwwkkwwwwk', 'kwhhwkkwhhwk', 'kooookkooook', '.kkkkkkkkkk.'],
  chat: ['.kkkkkkkkkk.', 'kppppppppppk', 'kpwwwwwwwwpk', 'kpwvvwwvvwpk', 'kpwvvwwvvwpk', 'kpwwwvvwwwpk', 'kpwwwwwwwwpk', 'kppppppppppk', '.kkkkppkkkk.', '.....kpk....', '......k.....'],
  quiz: ['.kkkkkkkkkk.', 'kbbbbbbbbbbk', 'kbbwwwwwwbbk', 'kbwwbbbbwwbk', 'kbbbbbbbwwbk', 'kbbbbbwwwbbk', 'kbbbbwwbbbbk', 'kbbbbbbbbbbk', 'kbbbbwwbbbbk', '.kkkkkkkkkk.'],
  cards: ['...kkkkkkkk.', '...kccccccck', '.kkkkkkkkcck', '.kwwwwwwwkck', '.kwvvvvvwkck', '.kwwwwwwwkck', '.kwvvvwwwkck', '.kwwwwwwwkk.', '.kwwwwwwwk..', '.kkkkkkkkk..'],
  disc: ['...kkkkkk...', '..kkkkkkkk..', '.kkvkkkkkkk.', 'kkvkkkkkkkkk', 'kkkkkppkkkkk', 'kkkkpwwpkkkk', 'kkkkpwwpkkkk', 'kkkkkppkkkkk', 'kkkkkkkkkvkk', '.kkkkkkkvkk.', '..kkkkkkkk..', '...kkkkkk...'],
  user: ['.hhhhhhhhhh.', 'hhhhhhhhhhhh', 'hhhhhhhhhhhh', 'hhsshhhhsshh', 'hssssssssssh', 'sswksssskwss', 'ssssssssssss', 'sssssccsssss', 'ssshsssshsss', 'sssshhhhssss'],
  sun: ['.....y......', '.y...y...y..', '..y.....y...', '....yyy.....', '...yoooy....', 'yy.yoooy.yy.', '...yoooy....', '....yyy.....', '..y.....y...', '.y...y...y..', '.....y......'],
  moon: ['....ppp.....', '..pppp......', '.pppp.......', '.ppp........', 'pppp........', 'pppp........', '.pppp.....p.', '.ppppp..ppp.', '..pppppppp..', '....pppp....'],
  mic: ['....kkkk....', '...kppppk...', '...kppppk...', '...kppppk...', '.k.kppppk.k.', '.k..kkkk..k.', '..k......k..', '...kkkkkk...', '.....kk.....', '...kkkkkk...'],
}

const IMAGE_ICONS = {
  todo: '/icons/banner.png',
  timer: '/icons/clock.png',
  notes: '/icons/book.png',
  chat: '/icons/nether-star.gif',
  quiz: '/icons/bulb.png',
  cards: '/icons/paper.png',
  disc: '/icons/disc.png',
}

export default function PixelIcon({ name, size = 32 }) {
  const image = IMAGE_ICONS[name]
  if (image) {
    return (
      <img
        src={image}
        width={size}
        height={size}
        alt=""
        aria-hidden="true"
        style={{ objectFit: 'contain', imageRendering: 'pixelated' }}
      />
    )
  }

  const rows = ICONS[name]
  const width = 12
  return (
    <svg width={size} height={size} viewBox={`0 ${(rows.length - 12) / 2} ${width} 12`} shapeRendering="crispEdges" aria-hidden="true">
      {rows.flatMap((row, y) =>
        [...row.slice(0, width)].map((ch, x) => C[ch] && <rect key={`${x}-${y}`} x={x} y={y} width="1.02" height="1.02" fill={C[ch]} />)
      )}
    </svg>
  )
}
