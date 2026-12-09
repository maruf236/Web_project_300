import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { Alert, Button, Card, TextField } from '../../shared/ui/index.js'
import { useAuth } from '../../shared/auth/AuthContext.jsx'
import { loginUser } from './authApi.js'
import { validateLogin } from './validators.js'
import { focusFirstInvalid } from './focus.js'

export default function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [v, setV] = useState({ email: '', password: '' })
  const [errors, setErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(ev) {
    ev.preventDefault()
    const form = ev.currentTarget
    setFormError('')
    const errs = validateLogin(v)
    setErrors(errs)
    if (Object.keys(errs).length) { focusFirstInvalid(form); return }
    setBusy(true)
    try {
      const { token, user } = await loginUser(v.email, v.password)
      login(token, user)
      // FR-002: email and phone must be verified before protected features
      if (!user.emailVerified) navigate('/verify-email', { replace: true })
      else if (!user.phoneVerified) navigate('/verify-phone', { replace: true })
      else navigate(location.state?.from?.pathname || '/', { replace: true })
    } catch (e) {
      setFormError(e.status === 403 ? e.message : e.status === 401 ? 'Invalid email or password.' : e.message)
    } finally { setBusy(false) }
  }

  return (
    <div className="mx-auto max-w-md">
      <Card title="Log in">
        {formError && <Alert variant="error">{formError}</Alert>}
        <form onSubmit={submit} noValidate>
          <TextField label="Email" required type="email" value={v.email} onChange={(e) => setV({ ...v, email: e.target.value })} error={errors.email} autoComplete="email" />
          <TextField label="Password" required type="password" value={v.password} onChange={(e) => setV({ ...v, password: e.target.value })} error={errors.password} autoComplete="current-password" />
          <Button type="submit" loading={busy} className="w-full">Log in</Button>
        </form>
        <p className="mt-4 text-sm"><Link className="text-brand underline" to="/recover">Forgot your password?</Link></p>
        <p className="mt-1 text-sm">New here? <Link className="text-brand underline" to="/register">Create an account</Link></p>
      </Card>
    </div>
  )
}
