// A9: my bookings (as student and as provider) and cancel with a reason (FR-041, FR-044).
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Alert, Button, Card, DataTable, FullPageSpinner, Modal, TextAreaField, useToast } from '../../shared/ui/index.js'
import { useApi, useCountdown } from '../../shared/hooks.js'
import { friendlyError } from '../../shared/errors.js'
import { formatBdt, formatDateTime, formatMmSs } from '../../shared/format.js'
import { cancelBooking, myBookings } from './bookingsApi.js'
import { bookingState, canCancel, canPay, canStartRide, cancelWarning, validateCancel } from './bookingRules.js'

const badge = { success: 'bg-green-100 text-green-800', error: 'bg-red-100 text-red-800', warning: 'bg-amber-100 text-amber-900', info: 'bg-sky-100 text-sky-900' }

function Hold({ iso }) {
  const left = useCountdown(iso)
  return left > 0 ? <span className="block text-xs text-amber-900">Pay within {formatMmSs(left)}</span> : <span className="block text-xs text-red-800">Hold expired</span>
}

export default function MyBookingsPage() {
  const { data, error, loading, reload } = useApi(myBookings, [])
  const toast = useToast()
  const [target, setTarget] = useState(null)
  const [reason, setReason] = useState('')
  const [reasonError, setReasonError] = useState('')
  const [busy, setBusy] = useState(false)

  async function confirmCancel() {
    const err = validateCancel(reason)
    if (err) { setReasonError(err); return }
    setReasonError(''); setBusy(true)
    try { await cancelBooking(target.id, reason.trim()); toast('Booking cancelled.', 'success'); setTarget(null); setReason(''); reload() }
    catch (e) { setReasonError(friendlyError(e)) }
    finally { setBusy(false) }
  }

  const columns = [
    { key: 'trip', header: 'Trip', render: (b) => `${b.origin_name} to ${b.destination_name}` },
    { key: 'departure_at', header: 'Departure', render: (b) => formatDateTime(b.departure_at) },
    { key: 'who', header: 'With', render: (b) => `${b.otherParty} (you are the ${b.myRole})` },
    { key: 'fare_bdt', header: 'Fare', render: (b) => formatBdt(b.fare_bdt) },
    { key: 'state', header: 'Status', render: (b) => {
        const i = bookingState(b.state)
        return (<><span className={`rounded-full px-2 py-1 text-xs font-semibold ${badge[i.tone]}`}>{i.label}</span>
          {canPay(b) && <Hold iso={b.hold_expires_at} />}
          {b.state === 'cancelled' && b.cancel_reason && <span className="block text-xs text-slate-600">{b.cancel_reason === 'hold_expired' ? 'Payment time ran out' : b.cancel_reason}</span>}</>)
      } },
    { key: 'actions', header: '', render: (b) => (
        <div className="flex flex-wrap gap-2">
          {canPay(b) && <Link to={`/pay/${b.id}`}><Button className="!py-1">Pay now</Button></Link>}
          {canStartRide(b) && <Link to={`/trips/start/${b.id}`}><Button className="!py-1">Start ride</Button></Link>}
          {canCancel(b) && <Button variant="danger" className="!py-1" onClick={() => { setTarget(b); setReason(''); setReasonError('') }}>Cancel</Button>}
        </div>) },
  ]
  return (
    <Card title="My bookings">
      {loading && <FullPageSpinner />}
      {error && <Alert variant="error">{friendlyError(error)}</Alert>}
      {data && <DataTable columns={columns} rows={data} empty="You have no bookings yet." />}
      <Modal open={!!target} title="Cancel this booking?" onClose={() => setTarget(null)}>
        {target && <p className="mb-3 text-sm">{target.origin_name} to {target.destination_name}, {formatDateTime(target.departure_at)}. {cancelWarning(target.myRole)} A cancellation is never counted as a no-show.</p>}
        {reasonError && <Alert variant="error">{reasonError}</Alert>}
        <TextAreaField label="Reason" required rows={3} maxLength={500} value={reason} onChange={(e) => setReason(e.target.value)} />
        <div className="flex gap-2"><Button variant="danger" loading={busy} onClick={confirmCancel}>Yes, cancel</Button><Button variant="secondary" onClick={() => setTarget(null)}>Keep it</Button></div>
      </Modal>
    </Card>
  )
}
