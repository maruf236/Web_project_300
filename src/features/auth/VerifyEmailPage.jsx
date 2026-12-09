import { useEffect, useState } from 'react'
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router-dom'
import { Alert, Button, Card, TextField } from '../../shared/ui/index.js'
import { useAuth } from '../../shared/auth/AuthContext.jsx'
import { verifyEmail } from './authApi.js'
import { validateToken } from './validators.js'
import { focusFirstInvalid } from './focus.js'

export default function VerifyEmailPage() {
  const { user, refreshUser } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const [token, setToken] = useState(params.get('token') || '')
  const [error, setError] = useState('')
  const [formError, setFormError] = useState('')
  const [done, setDone] = useState(false)
  const [busy, setBusy] = useState(false)

  async function run(t, form) {
    const msg = validateToken(t)
    setError(msg); setFormError('')
    if (msg) { focusFirstInvalid(form); return }
    setBusy(true)
    try {
      await verifyEmail(t)
      setDone(true)
      if (user) { const u = await refreshUser(); navigate(u.phoneVerified ? '/dashboard' : '/verify-phone', { replace: true }) }
    } catch (e) { setFormError(e.message) } finally { setBusy(false) }
  }
  // A link such as /verify-email?token=... verifies by itself.
  useEffect(() => { if (params.get('token')) run(params.get('token')) }, []) // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <div className="mx-auto max-w-md">
      <Card title="Verify your email">
        {location.state?.registered && <Alert variant="success">Account created. We sent a verification code to {location.state.email || 'your email'}.</Alert>}
        {done && !user && <Alert variant="success">Email verified. <Link className="underline" to="/login">Log in</Link> to continue.</Alert>}
        {formError && <Alert variant="error">{formError}</Alert>}
        {!done && (
          <form onSubmit={(ev) => { ev.preventDefault(); run(token, ev.currentTarget) }} noValidate>
            <TextField label="Verification code" required value={token} onChange={(e) => setToken(e.target.value)} error={error} hint="Paste the code from the email" autoComplete="one-time-code" />
            <Button type="submit" loading={busy} className="w-full">Verify email</Button>
          </form>
        )}
      </Card>
    </div>
  )
}
