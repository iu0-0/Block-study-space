import { useState } from 'react'
import { login, register } from '../../lib/api.js'

export default function SignIn({ onDone, onDemo }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [creating, setCreating] = useState(false)
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  async function submit(e) {
    e.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      const user = await (creating ? register : login)(email, password)
      onDone(user)
    } catch (err) {
      setError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <form className="signin" onSubmit={submit}>
      <div className="signin-heading">
        <span className="signin-kicker">{creating ? 'Join the workspace' : 'Welcome back'}</span>
        <h1>Study Space</h1>
      </div>
      <div className="signin-fields">
        <label className="signin-field">
          <span>Email address</span>
          <input
            type="email"
            inputMode="email"
            autoComplete="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
            aria-label="Email address"
            placeholder="you@example.com"
          />
        </label>
        <label className="signin-field">
          <span>Password</span>
          <input
            type="password"
            autoComplete={creating ? 'new-password' : 'current-password'}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            minLength={8}
            aria-label="Password"
            placeholder="At least 8 characters"
          />
        </label>
      </div>
      <button className="btn signin-submit" disabled={submitting}>
        {submitting ? 'Please wait...' : creating ? 'Create account' : 'Enter'}
      </button>
      <button type="button" className="btn ghost" disabled={submitting} onClick={() => { setCreating(!creating); setError('') }}>
        {creating ? 'I have an account' : 'New here? Create account'}
      </button>
      {onDemo && (
        <div className="signin-demo">
          <button type="button" className="btn demo-entry" disabled={submitting} onClick={onDemo}>
            Try Demo Space
          </button>
          <span className="signin-note">No login required · Activity is not saved</span>
        </div>
      )}
      {error && <p className="error">{error}</p>}
    </form>
  )
}
