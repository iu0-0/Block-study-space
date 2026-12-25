import { useState } from 'react'
import { isDemo, login, register } from '../../lib/api.js'

export default function SignIn({ name, setName, onDone }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [creating, setCreating] = useState(false)
  const [error, setError] = useState('')

  async function submit(e) {
    e.preventDefault()
    if (isDemo) return onDone()
    setError('')
    try {
      await (creating ? register : login)(email, password)
      onDone()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <form className="signin" onSubmit={submit}>
      <h1>Study Space</h1>
      {isDemo ? (
        <input value={name} onChange={(e) => setName(e.target.value)} required aria-label="Your name" placeholder="Your name" />
      ) : (
        <>
          <input type="text" inputMode="email" value={email} onChange={(e) => setEmail(e.target.value)} required aria-label="Email" placeholder="Email" />
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={8} aria-label="Password" placeholder="Password (8+ characters)" />
        </>
      )}
      <button className="btn">{creating ? 'Create account' : 'Enter'}</button>
      {!isDemo && (
        <button type="button" className="btn ghost" onClick={() => setCreating(!creating)}>
          {creating ? 'I have an account' : 'New here? Create account'}
        </button>
      )}
      {error && <p className="error">{error}</p>}
    </form>
  )
}
