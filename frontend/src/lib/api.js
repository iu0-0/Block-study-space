// The only file that talks to the backend.
const localHost = window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1'
const BASE = (localHost
  ? (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000')
  : '/api').replace(/\/$/, '')

async function request(path, options) {
  const externalSignal = options?.signal
  let res
  for (let attempt = 0; attempt < 3; attempt++) {
    if (externalSignal?.aborted) {
      throw new DOMException('Aborted', 'AbortError')
    }
    const controller = new AbortController()
    const onExternalAbort = () => controller.abort()
    externalSignal?.addEventListener('abort', onExternalAbort, { once: true })
    const timeout = setTimeout(() => controller.abort(), 30000)

    try {
      res = await fetch(BASE + path, {
        credentials: 'include',
        ...options,
        signal: controller.signal,
      })
      if (res.ok || ![502, 503, 504].includes(res.status) || attempt === 2) break
    } catch (error) {
      if (externalSignal?.aborted) throw error
      res = null
    } finally {
      clearTimeout(timeout)
      externalSignal?.removeEventListener('abort', onExternalAbort)
    }

    if (attempt < 2) {
      await new Promise((resolve) => setTimeout(resolve, 3000))
    }
  }

  if (!res) {
    throw new Error(
      window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1'
        ? `Cannot reach the local server at ${BASE}. Start the backend on port 8000 and try again.`
        : `Cannot reach the server. It may be starting. Wait a moment and try again.`
    )
  }
  if (!res.ok) {
    const body = await res.json().catch(() => null)
    throw new Error(typeof body?.detail === 'string' ? body.detail : `Request failed (${res.status})`)
  }
  return res.status === 204 ? null : res.json()
}
const postJson = (path, body, signal) =>
  request(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body), signal })

export const me = () => request('/auth/me')
export const login = (email, password) => postJson('/auth/login', { email, password })
export const register = (email, password) => postJson('/auth/register', { email, password })
export const logout = () => request('/auth/logout', { method: 'POST' })
export const changePassword = (currentPassword, newPassword) =>
  postJson('/auth/change-password', { current_password: currentPassword, new_password: newPassword })
export const forgotPassword = (email) => postJson('/auth/forgot-password', { email })
export const resetPassword = (token, newPassword) =>
  postJson('/auth/reset-password', { token, new_password: newPassword })
export const updateProfile = (name, profilePicture) =>
  request('/auth/profile', {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name, profile_picture: profilePicture }),
  })
export const getWorkspace = () => request('/workspace')
export const checkinStreak = () => postJson('/workspace/checkin', {})
export const saveWorkspace = (data, { keepalive = false } = {}) =>
  request('/workspace', {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
    keepalive,
  })
export const listDocuments = () => request('/documents')
export const getChatHistory = (documentId) => request(`/chat/${documentId}/history`)
export const recordPomodoro = (minutes) => postJson('/pomodoro', { minutes })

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
  const form = new FormData()
  form.append('file', file)
  let doc = await request('/documents', { method: 'POST', body: form })
  // The server reads the PDF in the background. Wait until it has finished.
  for (let i = 0; doc.status === 'processing' && i < 600; i++) {
    await new Promise((resolve) => setTimeout(resolve, 500))
    doc = await request(`/documents/${doc.id}`)
  }
  if (doc.status !== 'ready') throw new Error(doc.error || 'The PDF is taking too long. Try again later.')
  return doc
}

// -> { text, pages: number[], actions?: { name, value }[] }
export async function askQuestion({ documentId, question, language }) {
  return postJson(`/chat/${documentId}`, { question, language })
}

// audio Blob -> { text }
export async function transcribe(blob, language) {
  const form = new FormData()
  form.append('file', blob, 'speech.webm')
  form.append('language', language)
  return request('/voice/transcribe', { method: 'POST', body: form })
}

// audio Blob -> { text } (cleaned & punctuated via /v2/dictate)
export async function dictate(blob, language) {
  const form = new FormData()
  form.append('file', blob, 'note.webm')
  form.append('language', language)
  return request('/voice/dictate', { method: 'POST', body: form })
}

// Fetch speech audio as base64 WAV (supports AbortSignal cancellation).
export async function fetchSpeech(text, language, signal) {
  const { audio } = await postJson('/voice/speak', { text, language }, signal)
  return audio
}

// Read text aloud. Demo mode uses the browser's own voice (free).
export async function speak(text, language) {
  const audio = await fetchSpeech(text, language)
  await new Audio('data:audio/wav;base64,' + audio).play()
}

const DEFAULT_PROD_WS_BASE = 'wss://block-study-space.onrender.com'
export const getVivaStatus = () => request('/viva/status')
export const createVivaTicket = (documentId) => postJson(`/viva/${documentId}/ticket`, {})
export function vivaWebSocketUrl(documentId, language, ticket) {
  const wsBase = (
    import.meta.env.VITE_WS_URL
    || (localHost ? BASE.replace(/^http/, 'ws') : DEFAULT_PROD_WS_BASE)
  ).replace(/\/$/, '')
  const params = new URLSearchParams({ language })
  if (ticket) params.set('ticket', ticket)
  return `${wsBase}/viva/${documentId}/ws?${params.toString()}`
}

// -> [{ question, options: string[], answer: number, explanation }]
export async function makeQuiz(documentId) {
  return postJson('/quizzes', { documentId })
}

// -> [{ front, back }]
export async function makeFlashcards(documentId) {
  return postJson('/flashcards', { documentId })
}
