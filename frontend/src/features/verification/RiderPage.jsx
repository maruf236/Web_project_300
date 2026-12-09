// T10: rider and vehicle approval (licence, motorcycle registration, vehicle).
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Alert, Button, Card, FullPageSpinner, TextField, useToast } from '../../shared/ui/index.js'
import { useApi } from '../../shared/hooks.js'
import { friendlyError } from '../../shared/errors.js'
import { titleCase } from '../../shared/format.js'
import DocumentRow from './DocumentRow.jsx'
import { getStatus, saveVehicle } from './verificationApi.js'
import { statusInfo } from './statusInfo.js'

const REG = /^[A-Za-z0-9 -]{4,20}$/

export default function RiderPage() {
  const { data: s, error, loading, reload } = useApi(getStatus, [])
  const toast = useToast()
  const [v, setV] = useState(null)
  const [verr, setVerr] = useState('')
  const [busy, setBusy] = useState(false)
  if (loading) return <FullPageSpinner />
  if (error) return <Alert variant="error">{friendlyError(error)}</Alert>
  const form = v || { regNo: s.rider.vehicle?.regNo || '', model: s.rider.vehicle?.model || '' }
  const byType = Object.fromEntries(s.documents.map((d) => [d.docType, d]))
  const st = s.rider.status === 'not_started' ? { label: 'Not started', tone: 'info', text: 'Add your motorcycle and upload your documents to start.' } : statusInfo(s.rider.status)

  async function save(ev) {
    ev.preventDefault()
    if (!REG.test(form.regNo)) { setVerr('Enter the registration number (4 to 20 letters, digits, spaces or dashes).'); return }
    setVerr(''); setBusy(true)
    try { await saveVehicle(form); toast('Motorcycle saved.', 'success'); setV(null); reload() }
    catch (e) { setVerr(friendlyError(e)) }
    finally { setBusy(false) }
  }

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <Card title="Rider and vehicle approval">
        <p className="mb-2 text-sm">Status: <strong>{st.label}</strong>. {st.text}</p>
        {s.rider.status === 'verified' && <p className="text-sm text-green-800">You are approved. <Link className="underline" to="/offers">Go to my offers and turn Service ON</Link>.</p>}
        {s.identityStatus !== 'verified' && <Alert variant="info">Your identity must also be verified before you can offer rides. <Link className="underline" to="/verification/upload">Identity documents</Link></Alert>}
      </Card>
      <Card title="1. Your motorcycle">
        {verr && <Alert variant="error">{verr}</Alert>}
        <form onSubmit={save} noValidate>
          <TextField label="Registration number" required value={form.regNo} onChange={(e) => setV({ ...form, regNo: e.target.value })} hint="Example: DHAKA METRO HA 12-3456" />
          <TextField label="Model (optional)" value={form.model} onChange={(e) => setV({ ...form, model: e.target.value })} />
          <p className="mb-3 text-xs text-slate-600">One motorcycle per rider. After approval the registration number cannot be changed here.</p>
          <Button type="submit" loading={busy}>{s.rider.hasVehicle ? 'Update motorcycle' : 'Save motorcycle'}</Button>
        </form>
      </Card>
      <Card title="2. Documents">
        <p className="mb-3 text-xs text-slate-600">Licence and registration must show an expiry date. When one expires, provider features switch off until you upload a new one.</p>
        <ul className="space-y-3">
          {[...s.rider.required, 'vehicle_doc'].map((t) => (
            <DocumentRow key={t} docType={t} doc={byType[t]} needsUpload={s.rider.toUpload.includes(t) && t !== 'vehicle_doc'} onUploaded={reload} />
          ))}
        </ul>
        <p className="mt-3 text-xs text-slate-600">Rider status: {titleCase(s.rider.status)}</p>
      </Card>
    </div>
  )
}
