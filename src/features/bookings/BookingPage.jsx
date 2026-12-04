// A8: summary (provider, route, time, seat, FINAL fare) BEFORE confirming (FR-027), then book and go to payment.
import { useRef, useState } from 'react'
import { Link, Navigate, useLocation, useNavigate, useParams } from 'react-router-dom'
import { Alert, Button, Card, FullPageSpinner } from '../../shared/ui/index.js'
import { useApi } from '../../shared/hooks.js'
import { friendlyError } from '../../shared/errors.js'
import { formatBdt, formatDateTime } from '../../shared/format.js'
import { createBooking, previewBooking } from './bookingsApi.js'
import { newIdempotencyKey } from './bookingRules.js'

export default function BookingPage() {
  const { offerId } = useParams()
  const { state } = useLocation()                 // { route } comes from the search screen
  const navigate = useNavigate()
  const key = useRef(newIdempotencyKey())          // same key for every click on this page, so a double click books once
  const route = state?.route
  const { data: s, error, loading } = useApi(() => (route ? previewBooking(offerId, route) : Promise.resolve(null)), [offerId])
  const [busy, setBusy] = useState(false)
  const [bookError, setBookError] = useState(null)

  if (!route) return <Navigate to="/search" replace />          // page opened directly or reloaded: search again
  if (loading) return <FullPageSpinner />
  if (error) {
    return <Card title="Booking"><Alert variant="error">{friendlyError(error)}</Alert><Link className="text-brand underline" to="/search">Back to search</Link></Card>
  }

  async function confirm() {
    setBookError(null); setBusy(true)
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
        {bookError && (
          <Alert variant="error">
            {friendlyError(bookError)}{' '}
            {['SEAT_TAKEN', 'NO_MATCH', 'OFFER_UNAVAILABLE'].includes(bookError.code) && <Link className="underline" to="/search">Search again</Link>}
            {bookError.code === 'ALREADY_BOOKED' && <Link className="underline" to="/bookings">See my bookings</Link>}
          </Alert>
        )}
        <div className="flex gap-2">
          <Button onClick={confirm} loading={busy}>Confirm and pay with bKash</Button>
          <Link to="/search"><Button variant="secondary">Back</Button></Link>
        </div>
      </Card>
    </div>
  )
}
