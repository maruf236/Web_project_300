// T11: Verification Officer console. An officer reviews only documents assigned (claimed) to them.
import { useEffect, useState } from 'react'
import { Alert, Button, Card, DataTable, FullPageSpinner, RadioGroup, TextAreaField, useToast } from '../../shared/ui/index.js'
import { useApi } from '../../shared/hooks.js'
import { friendlyError } from '../../shared/errors.js'
import { formatDateTime, titleCase } from '../../shared/format.js'
import { validateReview } from './docRules.js'
import { claimDocument, fetchDocumentFile, getQueue, reviewDocument } from './verificationApi.js'

function Preview({ docId }) {
  const [state, setState] = useState({ url: null, type: '', error: '' })
  useEffect(() => {
    let alive = true, url = null
    setState({ url: null, type: '', error: '' })
    fetchDocumentFile(docId)
      .then((blob) => { url = URL.createObjectURL(blob); alive && setState({ url, type: blob.type, error: '' }) })
      .catch((e) => alive && setState({ url: null, type: '', error: friendlyError(e) }))
    return () => { alive = false; if (url) URL.revokeObjectURL(url) }
  }, [docId])
  if (state.error) return <Alert variant="error">{state.error}</Alert>
  if (!state.url) return <p className="text-sm text-slate-600">Loading the document...</p>
  return state.type === 'application/pdf'
    ? <object data={state.url} type="application/pdf" className="h-96 w-full rounded border" aria-label="Document preview"><a href={state.url}>Open the PDF</a></object>
    : <img src={state.url} alt="Uploaded document" className="max-h-96 w-full rounded border object-contain" />
}

export default function OfficerConsolePage() {
  const { data, error, loading, reload } = useApi(getQueue, [])
  const toast = useToast()
  const [sel, setSel] = useState(null)
  const [decision, setDecision] = useState('verified')
  const [reason, setReason] = useState('')
  const [formError, setFormError] = useState('')
  const [busy, setBusy] = useState(false)

  async function claim(row) {
    try { await claimDocument(row.id); toast('Document assigned to you.', 'success'); reload() }
    catch (e) { toast(friendlyError(e), 'error'); reload() }
  }
  async function submit(ev) {
    ev.preventDefault()
    const err = validateReview({ decision, reason })
    if (err) { setFormError(err); return }
    setFormError(''); setBusy(true)
    try {
      const r = await reviewDocument(sel.id, decision, reason)
      toast(`Saved. ${r.identityStatus ? `Applicant identity is now ${titleCase(r.identityStatus)}. ` : ''}${r.riderStatus ? `Rider status is now ${titleCase(r.riderStatus)}.` : ''}`, 'success')
      setSel(null); setReason(''); setDecision('verified'); reload()
    } catch (e) { setFormError(friendlyError(e)) }
    finally { setBusy(false) }
  }

  const columns = [
    { key: 'applicant', header: 'Applicant' },
    { key: 'category', header: 'Type', render: (r) => titleCase(r.category) },
    { key: 'label', header: 'Document' },
    { key: 'uploadedAt', header: 'Uploaded', render: (r) => formatDateTime(r.uploadedAt) },
    { key: 'expiresOn', header: 'Expires', render: (r) => r.expiresOn || '-' },
    { key: 'actions', header: '', render: (r) => r.claimedByMe
        ? <Button className="!py-1" onClick={() => { setSel(r); setFormError('') }}>Review</Button>
        : <Button variant="secondary" className="!py-1" onClick={() => claim(r)}>Claim</Button> },
  ]
  return (
    <div className="space-y-4">
      <Card title="Documents waiting for review">
        <p className="mb-3 text-xs text-slate-600">Claim a document to review it. You can only review documents assigned to you, never your own. Every file you open is recorded in the audit log.</p>
        {loading && <FullPageSpinner />}
        {error && <Alert variant="error">{friendlyError(error)}</Alert>}
        {data && <DataTable columns={columns} rows={data} empty="No documents are waiting." />}
      </Card>
      {sel && (
        <Card title={`Review: ${sel.label} from ${sel.applicant}`}>
          <Preview docId={sel.id} />
          <form onSubmit={submit} noValidate className="mt-4">
            {formError && <Alert variant="error">{formError}</Alert>}
            <RadioGroup legend="Decision" name="decision" value={decision} onChange={setDecision} options={[{ value: 'verified', label: 'Approve' }, { value: 'rejected', label: 'Reject' }]} />
            <TextAreaField label={decision === 'rejected' ? 'Reason (required)' : 'Note (optional)'} value={reason} onChange={(e) => setReason(e.target.value)} maxLength={500} hint="The applicant sees this reason." />
            <div className="flex gap-2"><Button type="submit" loading={busy}>Save decision</Button><Button variant="secondary" onClick={() => setSel(null)}>Close</Button></div>
          </form>
        </Card>
      )}
    </div>
  )
}
