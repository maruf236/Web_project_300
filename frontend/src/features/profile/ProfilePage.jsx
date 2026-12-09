import { useState } from 'react'
import { Alert, Button, Card, TextField } from '../../shared/ui/index.js'
import { useAuth } from '../../shared/auth/AuthContext.jsx'
import { titleCase } from '../../shared/format.js'
import { friendlyError } from '../../shared/errors.js'
import { updateProfile } from './profileApi.js'

const Row = ({ k, v }) => <div className="flex justify-between border-b border-slate-100 py-2 text-sm"><dt className="text-slate-600">{k}</dt><dd className="font-medium">{v}</dd></div>

export default function ProfilePage() {
  const { user, refreshUser } = useAuth()
  const [name, setName] = useState(user.fullName)
  const [msg, setMsg] = useState(null)
  const [busy, setBusy] = useState(false)

  async function save(ev) {
    ev.preventDefault()
    setMsg(null)
    if (name.trim().length < 2) { setMsg({ v: 'error', t: 'Enter your full name (at least 2 characters).' }); return }
    setBusy(true)
    try { await updateProfile({ full_name: name.trim() }); await refreshUser(); setMsg({ v: 'success', t: 'Profile updated.' }) }
    catch (e) { setMsg(e.status === 404 || e.status === 405 ? { v: 'info', t: 'Editing the profile is not available yet.' } : { v: 'error', t: friendlyError(e) }) }
    finally { setBusy(false) }
  }

  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <Card title="My account">
        <dl>
          <Row k="Name" v={user.fullName} />
          <Row k="Account type" v={titleCase(user.category)} />
          <Row k="Email" v={`${user.email} (${user.emailVerified ? 'verified' : 'not verified'})`} />
          <Row k="Mobile" v={`${user.phone} (${user.phoneVerified ? 'verified' : 'not verified'})`} />
          <Row k="Identity status" v={titleCase(user.identityStatus)} />
        </dl>
        <p className="mt-3 text-xs text-slate-600">Your email, mobile number and identity details cannot be changed here. Changing them needs a new verification.</p>
      </Card>
      <Card title="Edit profile">
        {msg && <Alert variant={msg.v}>{msg.t}</Alert>}
        <form onSubmit={save} noValidate>
          <TextField label="Full name" value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" />
          <Button type="submit" loading={busy}>Save changes</Button>
        </form>
      </Card>
    </div>
  )
}
