// A8 + A11: summary (provider, route, time, seat, FINAL fare) BEFORE confirming (FR-027), then book and go to payment.
// Every failure shows its own screen (BookingProblem).
import { useRef, useState } from 'react'
import { Link, Navigate, useLocation, useNavigate, useParams } from 'react-router-dom'
import { Alert, Button, Card, FullPageSpinner } from '../../shared/ui/index.js'
import { useApi } from '../../shared/hooks.js'
import { formatBdt, formatDateTime } from '../../shared/format.js'
import { createBooking, previewBooking } from './bookingsApi.js'
import { newIdempotencyKey } from './bookingRules.js'
import BookingProblem from './BookingProblem.jsx'

export default function BookingPage() {
  const { offerId } = useParams()
  const { state } = useLocation()                 // { route } comes from the search screen
  const navigate = useNavigate()
  const key = useRef(newIdempotencyKey())          // same key for every click on this page, so a double click or a retry books once
  const route = state?.route
  const { data: s, error, loading, reload } = useApi(() => (route ? previewBooking(offerId, route) : Promise.resolve(null)), [offerId])
  const [busy, setBusy] = useState(false)
  const [bookError, setBookError] = useState(null)

  if (!route) return <Navigate to="/search" replace />          // page opened directly or reloaded: search again
  if (loading) return <FullPageSpinner />
  if (error) return <BookingProblem error={error} onRetry={reload} />
  if (bookError) return <BookingProblem error={bookError} onRetry={() => setBookError(null)} />

  async function confirm() {
    setBusy(true)
    try { const r = await createBooking(offerId, route, key.current); navigate(`/pay/${r.booking.id}`, { replace: true }) }
    catch (e) { setBookError(e); setBusy(false) }
  }

  return (
    <div className="mx-auto max-w-lg">
      <Card title="Confirm your booking">
        <dl className="mb-4 space-y-1 text-sm">
          <div className="flex justify-between"><dt>Trip</dt><dd className="font-medium">{s.origin} to {s.destination}</dd></div>
          <div className="flex justify-between"><dt>Departure</dt><dd>{formatDateTime(s.departureAt)} (flexible by {s.windowMinutes} min)</dd></div>
          <div className="flex justify-between"><dt>Provider</dt><dd>{s.provider}</dd></div>
          <div className="flex justify-between"><dt>Seat</dt><dd>{s.seats} passenger seat</dd></div>
          <div className="flex justify-between"><dt>Route match</dt><dd>{s.matchPercent}%</dd></div>
          <div className="flex justify-between"><dt>Provider is</dt><dd>{s.roadDistanceKm} km away by road</dd></div>
          <div className="flex justify-between border-t pt-2 text-base"><dt>Final fare</dt><dd className="font-semibold">{formatBdt(s.finalFareBdt)}</dd></div>
        </dl>
        <Alert variant="info">Payment is by {s.paymentMethod}. After you confirm, your seat is held for {s.seatHoldMinutes} minutes while you pay. If you do not pay in time the seat is released.</Alert>
        <div className="flex gap-2">
          <Button onClick={confirm} loading={busy}>Confirm and pay with bKash</Button>
          <Link to="/search"><Button variant="secondary">Back</Button></Link>
        </div>
      </Card>
    </div>
  )
}
