import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Alert, Button, Card, TextField } from '../../shared/ui/index.js'
import { useAuth } from '../../shared/auth/AuthContext.jsx'
import { sendOtp, verifyOtp } from './authApi.js'
import { validateOtp } from './validators.js'
import { focusFirstInvalid } from './focus.js'

export default function VerifyPhonePage() {
  const { user, refreshUser } = useAuth()
  const navigate = useNavigate()
  const [code, setCode] = useState('')
  const [error, setError] = useState('')
  const [formError, setFormError] = useState('')
  const [info, setInfo] = useState('')
  const [busy, setBusy] = useState(false)
  const [sending, setSending] = useState(false)

  async function send() {
    setSending(true); setFormError(''); setInfo('')
    try { await sendOtp(); setInfo('A 6-digit code was sent to your phone. It expires in 5 minutes.') }
    catch (e) { setFormError(e.status === 429 ? 'Too many codes requested. Wait a few minutes and try again.' : e.message) }
    finally { setSending(false) }
  }
  async function submit(ev) {
    ev.preventDefault()
    const form = ev.currentTarget
    const msg = validateOtp(code)
    setError(msg); setFormError('')
    if (msg) { focusFirstInvalid(form); return }
    setBusy(true)
    try { await verifyOtp(code); await refreshUser(); navigate('/dashboard', { replace: true }) }
    catch (e) { setFormError(e.message) } finally { setBusy(false) }
  }

  if (user && !user.emailVerified) return <Alert variant="warning">Verify your email first, then come back here.</Alert>
  return (
    <div className="mx-auto max-w-md">
      <Card title="Verify your phone">
        <p className="mb-3 text-sm">We will text a code to <strong>{user?.phone}</strong>.</p>
        {info && <Alert variant="success">{info}</Alert>}
        {formError && <Alert variant="error">{formError}</Alert>}
        <Button variant="secondary" loading={sending} onClick={send} className="mb-4 w-full">Send code</Button>
        <form onSubmit={submit} noValidate>
          <TextField label="6-digit code" required inputMode="numeric" maxLength={6} value={code} onChange={(e) => setCode(e.target.value)} error={error} autoComplete="one-time-code" />
          <Button type="submit" loading={busy} className="w-full">Verify phone</Button>
        </form>
      </Card>
    </div>
  )
}
