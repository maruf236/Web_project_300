// One document: its status, and an upload box when it still has to be (re)submitted.
import { useState } from 'react'
import { Alert, Button, TextField } from '../../shared/ui/index.js'
import { friendlyError } from '../../shared/errors.js'
import { formatDateTime } from '../../shared/format.js'
import { ACCEPT, docLabel, expiryMode, validateUpload } from './docRules.js'
import { statusInfo } from './statusInfo.js'
import { uploadDocument } from './verificationApi.js'

const badge = { success: 'bg-green-100 text-green-800', error: 'bg-red-100 text-red-800', warning: 'bg-amber-100 text-amber-900', info: 'bg-sky-100 text-sky-900' }

export default function DocumentRow({ docType, doc, needsUpload, onUploaded }) {
  const [open, setOpen] = useState(needsUpload || !doc)
  const [file, setFile] = useState(null)
  const [expiresOn, setExpiresOn] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const mode = expiryMode(docType)
  const info = doc ? statusInfo(doc.status) : null

  async function submit(ev) {
    ev.preventDefault()
    const err = validateUpload({ file, docType, expiresOn })
    if (err) { setError(err); return }
    setError(''); setBusy(true)
    try { await uploadDocument({ file, docType, expiresOn }); setFile(null); setExpiresOn(''); setOpen(false); onUploaded() }
    catch (e) { setError(friendlyError(e)) }
    finally { setBusy(false) }
  }

  return (
    <li className="rounded-md border border-slate-200 p-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="font-medium">{docLabel(docType)}</p>
        {info ? <span className={`rounded-full px-2 py-1 text-xs font-semibold ${badge[info.tone]}`}>{info.label}</span> : <span className="text-xs text-slate-600">Not uploaded</span>}
      </div>
      {doc && <p className="mt-1 text-xs text-slate-600">Uploaded {formatDateTime(doc.uploadedAt)}{doc.expiresOn ? ` | expires ${doc.expiresOn}` : ''}</p>}
      {doc?.status === 'rejected' && <Alert variant="error" title="Rejected">{doc.rejectReason || 'No reason was given.'} Please upload a corrected file.</Alert>}
      {doc?.status === 'reverification_required' && <Alert variant="warning">This document has expired. Upload a new one.</Alert>}
      {!open && <Button variant="ghost" className="mt-2 !py-1" onClick={() => setOpen(true)}>Upload a new version</Button>}
      {open && (
        <form onSubmit={submit} noValidate className="mt-3">
          {error && <Alert variant="error">{error}</Alert>}
          <div className="mb-4">
            <label className="block text-sm font-medium" htmlFor={`f-${docType}`}>File (PDF, JPEG or PNG, up to 5 MB)</label>
            <input id={`f-${docType}`} type="file" accept={ACCEPT} className="mt-1 block w-full text-sm" onChange={(e) => setFile(e.target.files?.[0] || null)} />
          </div>
          {mode !== 'none' && <TextField label={`Expiry date${mode === 'required' ? '' : ' (optional)'}`} required={mode === 'required'} type="date" value={expiresOn} onChange={(e) => setExpiresOn(e.target.value)} />}
          <Button type="submit" loading={busy}>Upload</Button>
        </form>
      )}
    </li>
  )
}
