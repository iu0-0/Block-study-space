import { useEffect, useState } from 'react'
import { forgotPassword, login, register, resetPassword } from '../../lib/api.js'

export default function SignIn({ onDone, onDemo }) {
  const [view, setView] = useState('login') // login | register | forgot | reset
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [resetToken, setResetToken] = useState('')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    const params = new URLSearchParams(window.location.search)
    const token = params.get('reset_token')
    if (token) {
      setResetToken(token)
      setView('reset')
      params.delete('reset_token')
      const nextSearch = params.toString()
      window.history.replaceState({}, '', `${window.location.pathname}${nextSearch ? `?${nextSearch}` : ''}${window.location.hash}`)
    }
  }, [])

  function switchView(next) {
    setView(next)
    setError('')
    setNotice('')
  }

  async function submit(e) {
    e.preventDefault()
    setError('')
    setNotice('')

    if (view === 'reset' && password !== confirmPassword) {
      setError('Passwords do not match.')
      return
    }

    setSubmitting(true)
    try {
      if (view === 'forgot') {
        const res = await forgotPassword(email)
        setNotice(res.message || 'If an account exists for that email, a reset link has been sent.')
      } else if (view === 'reset') {
        const res = await resetPassword(resetToken, password)
        setPassword('')
        setConfirmPassword('')
        setResetToken('')
        setView('login')
        setNotice(res.message || 'Password reset. You can now sign in.')
      } else {
        const user = await (view === 'register' ? register : login)(email, password)
        onDone(user)
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  const kicker = {
    login: 'Welcome back',
    register: 'Join the workspace',
    forgot: 'Recover access',
    reset: 'Set new password',
  }[view]

  return (
    <form className="signin" onSubmit={submit}>
      <div className="signin-heading">
        <span className="signin-kicker">{kicker}</span>
        <h1>Study Space</h1>
      </div>
      <div className="signin-fields">
        {(view === 'login' || view === 'register' || view === 'forgot') && (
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
        )}
        {view === 'reset' && (
          <label className="signin-field">
            <span>Reset token</span>
            <input
              type="text"
              value={resetToken}
              onChange={(e) => setResetToken(e.target.value)}
              required
              aria-label="Reset token"
              placeholder="Paste token from email"
            />
          </label>
        )}
        {(view === 'login' || view === 'register' || view === 'reset') && (
          <label className="signin-field">
            <span>{view === 'reset' ? 'New password' : 'Password'}</span>
            <input
              type="password"
              autoComplete={view === 'login' ? 'current-password' : 'new-password'}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              minLength={8}
              aria-label={view === 'reset' ? 'New password' : 'Password'}
              placeholder="At least 8 characters"
            />
          </label>
        )}
        {view === 'reset' && (
          <label className="signin-field">
            <span>Confirm new password</span>
            <input
              type="password"
              autoComplete="new-password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              required
              minLength={8}
              aria-label="Confirm new password"
              placeholder="Repeat new password"
            />
          </label>
        )}
      </div>

      {view === 'login' && (
        <button type="button" className="signin-link" disabled={submitting} onClick={() => switchView('forgot')}>
          Forgot password?
        </button>
      )}

      <button className="btn signin-submit" disabled={submitting}>
        {submitting
          ? 'Please wait...'
          : view === 'register'
            ? 'Create account'
            : view === 'forgot'
              ? 'Send reset link'
              : view === 'reset'
                ? 'Reset password'
                : 'Enter'}
      </button>

      {view === 'login' && (
        <button type="button" className="btn ghost" disabled={submitting} onClick={() => switchView('register')}>
          New here? Create account
        </button>
      )}
      {view === 'register' && (
        <button type="button" className="btn ghost" disabled={submitting} onClick={() => switchView('login')}>
          I have an account
        </button>
      )}
      {view === 'forgot' && (
        <div className="signin-links">
          <button type="button" className="signin-link" disabled={submitting} onClick={() => switchView('reset')}>
            I have a reset token
          </button>
          <button type="button" className="btn ghost" disabled={submitting} onClick={() => switchView('login')}>
            Back to sign in
          </button>
        </div>
      )}
      {view === 'reset' && (
        <button type="button" className="btn ghost" disabled={submitting} onClick={() => switchView('login')}>
          Back to sign in
        </button>
      )}

      {onDemo && (view === 'login' || view === 'register') && (
        <div className="signin-demo">
          <button type="button" className="btn demo-entry" disabled={submitting} onClick={onDemo}>
            Try Demo Space
          </button>
          <span className="signin-note">No login required · Activity is not saved</span>
        </div>
      )}
      {notice && <p className="success-msg" role="status">{notice}</p>}
      {error && <p className="error" role="alert">{error}</p>}
    </form>
  )
}
