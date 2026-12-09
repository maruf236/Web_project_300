import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Alert, Button, Card, Checkbox, RadioGroup, TextField } from '../../shared/ui/index.js'
import { registerUser } from './authApi.js'
import { fieldErrorsFromApi, validateRegister } from './validators.js'
import { focusFirstInvalid } from './focus.js'

const empty = { category: 'student', fullName: '', email: '', phone: '', password: '', confirm: '', consent: false, institution: '', studentIdNo: '', employer: '' }

export default function RegisterPage() {
  const [v, setV] = useState(empty)
  const [errors, setErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [busy, setBusy] = useState(false)
  const navigate = useNavigate()
  const set = (k) => (e) => setV((s) => ({ ...s, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value }))
  const isStudent = v.category === 'student'

  async function submit(ev) {
    ev.preventDefault()
    const form = ev.currentTarget
    setFormError('')
    const errs = validateRegister(v)
    setErrors(errs)
    if (Object.keys(errs).length) { focusFirstInvalid(form); return }
    setBusy(true)
    try {
      await registerUser(v)
      navigate('/verify-email', { state: { registered: true, email: v.email.trim() } })
    } catch (e) {
      const fe = fieldErrorsFromApi(e)
      if (Object.keys(fe).length) setErrors(fe)
      setFormError(e.status === 409 ? 'An account with this email or phone already exists.' : e.message)
    } finally { setBusy(false) }
  }

  return (
    <div className="mx-auto max-w-xl">
      <Card title="Create your account">
        {formError && <Alert variant="error">{formError}</Alert>}
        <form onSubmit={submit} noValidate>
          <RadioGroup legend="I am a" name="category" value={v.category} onChange={(c) => setV((s) => ({ ...s, category: c }))}
            options={[{ value: 'student', label: 'Student' }, { value: 'professional', label: 'Professional / official (ride provider only)' }]} />
          <TextField label="Full name" required value={v.fullName} onChange={set('fullName')} error={errors.fullName} autoComplete="name" />
          <TextField label={isStudent ? 'Institutional email' : 'Official email'} required type="email" value={v.email} onChange={set('email')} error={errors.email}
            hint={isStudent ? 'Must end in .ac.bd or .edu.bd' : 'Your work email'} autoComplete="email" />
          <TextField label="Mobile number" required type="tel" value={v.phone} onChange={set('phone')} error={errors.phone} hint="Example: 01712345678" autoComplete="tel" />
          {isStudent ? (
            <>
              <TextField label="Institution" value={v.institution} onChange={set('institution')} error={errors.institution} />
              <TextField label="Student ID number" value={v.studentIdNo} onChange={set('studentIdNo')} error={errors.studentIdNo} />
            </>
          ) : (
            <TextField label="Employer / organisation" value={v.employer} onChange={set('employer')} error={errors.employer} />
          )}
          <TextField label="Password" required type="password" value={v.password} onChange={set('password')} error={errors.password} hint="At least 10 characters" autoComplete="new-password" />
          <TextField label="Confirm password" required type="password" value={v.confirm} onChange={set('confirm')} error={errors.confirm} autoComplete="new-password" />
          <Checkbox checked={v.consent} onChange={set('consent')} error={errors.consent}
            label="I agree to the terms and privacy notice, and I understand my identity documents will be reviewed before I can use all features." />
          <Button type="submit" loading={busy} className="w-full">Register</Button>
        </form>
        <p className="mt-4 text-sm">Already registered? <Link className="text-brand underline" to="/login">Log in</Link></p>
      </Card>
    </div>
  )
}
