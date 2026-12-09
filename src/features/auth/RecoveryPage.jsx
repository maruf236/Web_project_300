import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Alert, Button, Card, TextField } from '../../shared/ui/index.js'
import { requestRecovery } from './authApi.js'
import { focusFirstInvalid } from './focus.js'

export default function RecoveryPage() {
  const [email, setEmail] = useState('')
  const [error, setError] = useState('')
  const [formError, setFormError] = useState('')
  const [sent, setSent] = useState(false)
  const [busy, setBusy] = useState(false)

  async function submit(ev) {
    ev.preventDefault()
    const form = ev.currentTarget
    setFormError('')
    const bad = !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())
    setError(bad ? 'Enter a valid email address.' : '')
    if (bad) { focusFirstInvalid(form); return }
    setBusy(true)
    try { await requestRecovery(email); setSent(true) }
    catch (e) {
      // The backend route /api/auth/recover is not built yet, so be honest instead of pretending.
      setFormError(e.status === 404 || e.status === 405 ? 'Password recovery is not available yet. Please contact RIDEVAI support.' : e.message)
    } finally { setBusy(false) }
  }

  return (
    <div className="mx-auto max-w-md">
      <Card title="Recover your password">
        {sent ? <Alert variant="success">If an account exists for that email, a recovery message has been sent.</Alert> : (
          <>
            {formError && <Alert variant="error">{formError}</Alert>}
            <form onSubmit={submit} noValidate>
              <TextField label="Email" required type="email" value={email} onChange={(e) => setEmail(e.target.value)} error={error} autoComplete="email" />
              <Button type="submit" loading={busy} className="w-full">Send recovery email</Button>
            </form>
          </>
        )}
        <p className="mt-4 text-sm"><Link className="text-brand underline" to="/login">Back to log in</Link></p>
      </Card>
    </div>
  )
}
