import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Alert, Button, Card, FullPageSpinner } from '../../shared/ui/index.js'
import { useApi, useCountdown } from '../../shared/hooks.js'
import { formatBdt, formatDateTime, formatMmSs } from '../../shared/format.js'
import { friendlyError } from '../../shared/errors.js'
import { createPayment, getBooking, isMock } from './paymentsApi.js'

export default function PayPage() {
  const { bookingId } = useParams()
  const { data: b, error, loading } = useApi(() => getBooking(bookingId), [bookingId])
  const left = useCountdown(b?.hold_expires_at)
  const [busy, setBusy] = useState(false)
  const [payError, setPayError] = useState('')

  if (loading) return <FullPageSpinner />
  if (error) return <Alert variant="error">{friendlyError(error)}</Alert>
  if (b.state !== 'pending') {
    return <Card title="Payment"><Alert variant="info">This booking is {b.state}, so there is nothing to pay.</Alert><Link className="text-brand underline" to="/payments">Payment history</Link></Card>
  }
  const expired = left === 0

  async function pay() {
    setPayError(''); setBusy(true)
    try { const r = await createPayment(bookingId); window.location.assign(r.bkashURL) }
    catch (e) { setPayError(friendlyError(e)); setBusy(false) }
  }

  return (
    <div className="mx-auto max-w-lg">
      <Card title="Pay for your ride">
        {isMock && <Alert variant="warning">Demo mode: no real payment is made.</Alert>}
        <dl className="mb-4 space-y-1 text-sm">
          <div className="flex justify-between"><dt>Trip</dt><dd className="font-medium">{b.origin_name} to {b.destination_name}</dd></div>
          <div className="flex justify-between"><dt>Departure</dt><dd>{formatDateTime(b.departure_at)}</dd></div>
          <div className="flex justify-between"><dt>Provider</dt><dd>{b.otherParty}</dd></div>
          <div className="flex justify-between border-t pt-2 text-base"><dt>Final fare</dt><dd className="font-semibold">{formatBdt(b.fare_bdt)}</dd></div>
        </dl>
        {left !== null && (expired
          ? <Alert variant="error">Your seat hold has expired. Please search and book again.</Alert>
          : <Alert variant="warning">Your seat is held for <strong>{formatMmSs(left)}</strong>. Pay before the time runs out.</Alert>)}
        {payError && <Alert variant="error">{payError}</Alert>}
        <Button onClick={pay} loading={busy} disabled={expired} className="w-full">Pay with bKash</Button>
        <p className="mt-3 text-xs text-slate-600">bKash is the only payment method. Cash is not accepted. You pay on the secure bKash page, and your booking is confirmed only after bKash confirms the payment to our server.</p>
      </Card>
    </div>
  )
}
