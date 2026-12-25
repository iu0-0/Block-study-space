// The only file that talks to a server. Components never call fetch directly.
// With VITE_API_URL unset, every function returns a clearly labelled sample reply.
const BASE = import.meta.env.VITE_API_URL || ''
export const isDemo = !BASE

const wait = (ms = 500) => new Promise((r) => setTimeout(r, ms))

async function request(path, options) {
  const res = await fetch(BASE + path, { credentials: 'include', ...options })
  if (!res.ok) {
    const body = await res.json().catch(() => null)
    throw new Error(typeof body?.detail === 'string' ? body.detail : `Request failed (${res.status})`)
  }
  return res.status === 204 ? null : res.json()
}
const postJson = (path, body) =>
  request(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })

export const me = () => request('/auth/me')
export const login = (email, password) => postJson('/auth/login', { email, password })
export const register = (email, password) => postJson('/auth/register', { email, password })
export const logout = () => (isDemo ? Promise.resolve() : request('/auth/logout', { method: 'POST' }))

export const LANGUAGES = [
  { code: 'en-IN', name: 'English', voice: true },
  { code: 'hi-IN', name: 'Hindi', voice: true },
  { code: 'bn-IN', name: 'Bengali', voice: true },
  { code: 'ta-IN', name: 'Tamil', voice: true },
  { code: 'te-IN', name: 'Telugu', voice: true },
  { code: 'mr-IN', name: 'Marathi', voice: true },
  { code: 'gu-IN', name: 'Gujarati', voice: true },
  { code: 'kn-IN', name: 'Kannada', voice: true },
  { code: 'ml-IN', name: 'Malayalam', voice: true },
  { code: 'pa-IN', name: 'Punjabi', voice: true },
  { code: 'od-IN', name: 'Odia', voice: true },
  { code: 'as-IN', name: 'Assamese', voice: false },
  { code: 'ur-IN', name: 'Urdu', voice: false },
]

// -> { id, name }
export async function uploadDocument(file) {
  if (isDemo) {
    await wait(900)
    return { id: 'demo', name: file.name }
  }
  const form = new FormData()
  form.append('file', file)
  let doc = await request('/documents', { method: 'POST', body: form })
  // The server reads the PDF in the background. Wait until it has finished.
  for (let i = 0; doc.status === 'processing' && i < 200; i++) {
    await wait(2000)
    doc = await request(`/documents/${doc.id}`)
  }
  if (doc.status !== 'ready') throw new Error(doc.error || 'The PDF is taking too long. Try again later.')
  return doc
}

// -> { text, pages: number[], actions?: { name, value }[] }
export async function askQuestion({ documentId, question, language }) {
  if (isDemo) {
    await wait()
    const lang = LANGUAGES.find((l) => l.code === language)?.name
    return {
      text: `Sample reply (no AI connected yet). Your question was "${question}". The real answer will come from your PDF, in ${lang}.`,
      pages: documentId ? [1] : [],
    }
  }
  return postJson(`/chat/${documentId}`, { question, language })
}

// audio Blob -> { text }
export async function transcribe(blob, language) {
  if (isDemo) {
    await wait()
    return { text: 'Sample transcript: your spoken words will appear here.' }
  }
  const form = new FormData()
  form.append('file', blob, 'speech.webm')
  form.append('language', language)
  return request('/voice/transcribe', { method: 'POST', body: form })
}

// Read text aloud. Demo mode uses the browser's own voice (free).
export async function speak(text, language) {
  if (isDemo) {
    if (!window.speechSynthesis) throw new Error('This browser cannot read aloud.')
    window.speechSynthesis.cancel()
    const u = new SpeechSynthesisUtterance(text)
    u.lang = language
    window.speechSynthesis.speak(u)
    return
  }
  const { audio } = await postJson('/voice/speak', { text, language })
  await new Audio('data:audio/wav;base64,' + audio).play()
}

// -> [{ question, options: string[], answer: number, explanation }]
export async function makeQuiz(documentId) {
  if (isDemo) {
    await wait()
    return [
      { question: 'What is the worst-case time of merge sort?', options: ['O(n)', 'O(n log n)', 'O(n²)', 'O(log n)'], answer: 1, explanation: 'It halves the list log n times and merges n items at each level.' },
      { question: 'Which structure does breadth-first search use?', options: ['Stack', 'Heap', 'Queue', 'Tree'], answer: 2, explanation: 'A queue visits nodes level by level.' },
      { question: 'What does an HTTP 404 status mean?', options: ['Not found', 'Server error', 'Unauthorised', 'Success'], answer: 0, explanation: 'The server could not find the requested resource.' },
    ]
  }
  return postJson('/quizzes', { documentId })
}

// -> [{ front, back }]
export async function makeFlashcards(documentId) {
  if (isDemo) {
    await wait()
    return [
      { front: 'Greedy algorithm', back: 'Takes the best local choice at each step.' },
      { front: 'Dynamic programming', back: 'Solves overlapping subproblems once and reuses the results.' },
      { front: 'REST', back: 'A style of web API built around resources and HTTP methods.' },
    ]
  }
  return postJson('/flashcards', { documentId })
}
