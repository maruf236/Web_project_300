// S10: complaints and no-show reports (report, respond, appeal). Suspension banners are shown by the layout.
import { useState } from 'react'
import { Alert, Button, Card, DataTable, FullPageSpinner, Modal, SelectField, TextAreaField, useToast } from '../../shared/ui/index.js'
import { useApi } from '../../shared/hooks.js'
import { friendlyError } from '../../shared/errors.js'
import { formatDateTime, titleCase } from '../../shared/format.js'
import { KINDS, noShowState, reportableBookings, validateComplaint, validateNoShow, validateReply } from './complaintRules.js'
import { appealNoShow, createComplaint, createNoShow, listComplaints, listNoShows, myBookingsForForms, respondNoShow } from './complaintsApi.js'

const badge = { success: 'bg-green-100 text-green-800', error: 'bg-red-100 text-red-800', warning: 'bg-amber-100 text-amber-900', info: 'bg-sky-100 text-sky-900' }
const bookingOptions = (list, blank) => [{ value: '', label: blank }, ...(list || []).map((b) => ({ value: b.id, label: `${b.origin_name} to ${b.destination_name} (${formatDateTime(b.departure_at)})` }))]
const lookup = (e, msg404) => (e.status === 404 ? msg404 : friendlyError(e))

export default function ComplaintsPage() {
  const toast = useToast()
  const bookings = useApi(myBookingsForForms, [])
  const complaints = useApi(listComplaints, [])
  const noShows = useApi(listNoShows, [])
  const [c, setC] = useState({ bookingId: '', kind: '', details: '' }); const [cErr, setCErr] = useState({}); const [cBusy, setCBusy] = useState(false); const [cMsg, setCMsg] = useState('')
  const [n, setN] = useState({ bookingId: '', details: '', file: null }); const [nErr, setNErr] = useState({}); const [nBusy, setNBusy] = useState(false); const [nMsg, setNMsg] = useState('')
  const [reply, setReply] = useState(null)   // { row, mode: 'respond' | 'appeal' }
  const [text, setText] = useState(''); const [textErr, setTextErr] = useState(''); const [rBusy, setRBusy] = useState(false)

  async function sendComplaint(ev) {
    ev.preventDefault(); setCMsg('')
    const errs = validateComplaint(c); setCErr(errs)
    if (Object.keys(errs).length) return
    setCBusy(true)
    try { await createComplaint(c); toast('Complaint sent.', 'success'); setC({ bookingId: '', kind: '', details: '' }); complaints.reload() }
    catch (e) { setCMsg(lookup(e, 'Complaints are not available yet.')) } finally { setCBusy(false) }
  }
  async function sendNoShow(ev) {
    ev.preventDefault(); setNMsg('')
    const errs = validateNoShow(n); setNErr(errs)
    if (Object.keys(errs).length) return
    setNBusy(true)
    try { await createNoShow(n); toast('No-show report sent.', 'success'); setN({ bookingId: '', details: '', file: null }); noShows.reload() }
    catch (e) { setNMsg(lookup(e, 'No-show reports are not available yet.')) } finally { setNBusy(false) }
  }
  async function sendReply() {
    const err = validateReply(text)
    if (err) { setTextErr(err); return }
    setRBusy(true); setTextErr('')
    try { await (reply.mode === 'respond' ? respondNoShow : appealNoShow)(reply.row.id, text); toast('Sent.', 'success'); setReply(null); setText(''); noShows.reload() }
    catch (e) { setTextErr(friendlyError(e)) } finally { setRBusy(false) }
  }

  const complaintCols = [
    { key: 'createdAt', header: 'Date', render: (r) => formatDateTime(r.createdAt) },
    { key: 'kind', header: 'About', render: (r) => titleCase(r.kind) },
    { key: 'details', header: 'What you wrote' },
    { key: 'status', header: 'Status', render: (r) => titleCase(r.status) },
    { key: 'outcome', header: 'Outcome', render: (r) => r.outcome || '-' },
  ]
  const noShowCols = [
    { key: 'createdAt', header: 'Date', render: (r) => formatDateTime(r.createdAt) },
    { key: 'myRole', header: 'You are the', render: (r) => (r.myRole === 'accused' ? 'person reported' : 'reporter') },
    { key: 'details', header: 'Details' },
    { key: 'status', header: 'Status', render: (r) => { const i = noShowState(r.status); return <span className={`rounded-full px-2 py-1 text-xs font-semibold ${badge[i.tone]}`}>{i.label}</span> } },
    { key: 'actions', header: '', render: (r) => (
        <div className="flex gap-2">
          {r.canRespond && <Button className="!py-1" onClick={() => { setReply({ row: r, mode: 'respond' }); setText(''); setTextErr('') }}>Respond</Button>}
          {r.canAppeal && <Button variant="secondary" className="!py-1" onClick={() => { setReply({ row: r, mode: 'appeal' }); setText(''); setTextErr('') }}>Appeal</Button>}
        </div>) },
  ]
  const list = (q, cols, empty, msg404) => q.loading ? <FullPageSpinner /> : q.error ? <Alert variant="info">{lookup(q.error, msg404)}</Alert> : <DataTable columns={cols} rows={q.data} empty={empty} />

  return (
    <div className="space-y-4">
      <div className="grid gap-4 lg:grid-cols-2">
        <Card title="Report a problem">
          {cMsg && <Alert variant="error">{cMsg}</Alert>}
          <form onSubmit={sendComplaint} noValidate>
            <SelectField label="Which booking? (optional)" value={c.bookingId} onChange={(e) => setC({ ...c, bookingId: e.target.value })} options={bookingOptions(bookings.data, 'Not about a booking')} />
            <SelectField label="What is it about?" required value={c.kind} onChange={(e) => setC({ ...c, kind: e.target.value })} error={cErr.kind} options={[{ value: '', label: 'Choose...' }, ...KINDS]} />
            <TextAreaField label="What happened?" required maxLength={1000} value={c.details} onChange={(e) => setC({ ...c, details: e.target.value })} error={cErr.details} />
            <Button type="submit" loading={cBusy}>Send complaint</Button>
          </form>
        </Card>
        <Card title="Report a no-show">
          <p className="mb-3 text-xs text-slate-600">Only for a confirmed booking where the other person did not turn up. A cancellation is never a no-show. The other person can respond, an officer reviews the evidence, and the decision can be appealed. An unverified accusation never suspends anyone.</p>
          {nMsg && <Alert variant="error">{nMsg}</Alert>}
          <form onSubmit={sendNoShow} noValidate>
            <SelectField label="Booking" required value={n.bookingId} onChange={(e) => setN({ ...n, bookingId: e.target.value })} error={nErr.bookingId} options={bookingOptions(reportableBookings(bookings.data), 'Choose...')} />
            <TextAreaField label="What happened?" required maxLength={1000} value={n.details} onChange={(e) => setN({ ...n, details: e.target.value })} error={nErr.details} />
            <div className="mb-4">
              <label htmlFor="evidence" className="block text-sm font-medium">Evidence (optional, PDF, JPEG or PNG up to 5 MB)</label>
              <input id="evidence" type="file" accept=".pdf,.jpg,.jpeg,.png" className="mt-1 block w-full text-sm" onChange={(e) => setN({ ...n, file: e.target.files?.[0] || null })} />
              {nErr.file && <p role="alert" className="mt-1 text-xs font-medium text-red-700">{nErr.file}</p>}
            </div>
            <Button type="submit" loading={nBusy}>Send report</Button>
          </form>
        </Card>
      </div>
      <Card title="My complaints">{list(complaints, complaintCols, 'You have not sent any complaints.', 'Complaints are not available yet.')}</Card>
      <Card title="No-show reports about my bookings">{list(noShows, noShowCols, 'There are no no-show reports.', 'No-show reports are not available yet.')}</Card>
      <Modal open={!!reply} title={reply?.mode === 'respond' ? 'Respond to the report' : 'Appeal the decision'} onClose={() => setReply(null)}>
        {textErr && <Alert variant="error">{textErr}</Alert>}
        <TextAreaField label={reply?.mode === 'respond' ? 'Your side of the story' : 'Why should the decision change?'} required maxLength={1000} value={text} onChange={(e) => setText(e.target.value)} />
        <div className="flex gap-2"><Button loading={rBusy} onClick={sendReply}>Send</Button><Button variant="secondary" onClick={() => setReply(null)}>Cancel</Button></div>
      </Modal>
    </div>
  )
}
