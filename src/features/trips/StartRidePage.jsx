// S7: Start Ride confirmation and GPS permission prompt (FR-036, FR-037).
import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { Alert, Button, Card, FullPageSpinner } from '../../shared/ui/index.js'
import { useApi } from '../../shared/hooks.js'
import { friendlyError } from '../../shared/errors.js'
import { formatBdt, formatDateTime } from '../../shared/format.js'
import { getBooking } from '../payments/paymentsApi.js'
import { canStart } from './tripRules.js'
import { currentPosition, isMockTrips, startTrip } from './tripsApi.js'

export default function StartRidePage() {
  const { bookingId } = useParams()
  const navigate = useNavigate()
  const { data, error, loading } = useApi(() => getBooking(bookingId), [bookingId])
  const [perm, setPerm] = useState('unknown')
  const [busy, setBusy] = useState(false)
  const [startError, setStartError] = useState('')

  useEffect(() => {
    if (!navigator.permissions?.query) return
    navigator.permissions.query({ name: 'geolocation' }).then((r) => { setPerm(r.state); r.onchange = () => setPerm(r.state) }).catch(() => {})
  }, [])

  if (loading) return <FullPageSpinner />
  if (error) return <Alert variant="error">{friendlyError(error)}</Alert>
  const b = isMockTrips ? { ...data, state: 'confirmed' } : data

  async function allow() { try { await currentPosition(); setPerm('granted') } catch { setPerm('denied') } }
  async function start() {
    setStartError(''); setBusy(true)
    let pos = null
    if (perm !== 'denied') { try { pos = await currentPosition() } catch { pos = null } }   // the start point is saved only when available (FR-038)
    try { const t = await startTrip(bookingId, pos); navigate(`/trips/${t.id}`, { replace: true }) }
    catch (e) { setStartError(friendlyError(e)); setBusy(false) }
  }

  return (
    <div className="mx-auto max-w-lg">
      <Card title="Start your ride">
        {isMockTrips && <Alert variant="warning">Demo mode: nothing is sent to the server.</Alert>}
        <dl className="mb-4 space-y-1 text-sm">
          <div className="flex justify-between"><dt>Trip</dt><dd className="font-medium">{b.origin_name} to {b.destination_name}</dd></div>
          <div className="flex justify-between"><dt>Departure</dt><dd>{formatDateTime(b.departure_at)}</dd></div>
          <div className="flex justify-between"><dt>{b.myRole === 'student' ? 'Provider' : 'Passenger'}</dt><dd>{b.otherParty}</dd></div>
          <div className="flex justify-between"><dt>Fare</dt><dd>{formatBdt(b.fare_bdt)}</dd></div>
        </dl>
        {!canStart(b) && <Alert variant="warning">{b.state === 'pending' ? <>This booking is not paid yet. <Link className="underline" to={`/pay/${bookingId}`}>Pay now</Link>.</> : `This booking is ${b.state}, so it cannot be started.`}</Alert>}
        <Alert variant="info" title="Before you start">
          Press Start only when the passenger has really boarded. Location alone cannot prove boarding. We record your route while this page is open; tracking can stop if the browser is closed or your phone limits it in the background. The trip is never deleted if tracking stops.
        </Alert>
        <p className="mb-3 text-sm">Location: <strong>{perm === 'granted' ? 'allowed' : perm === 'denied' ? 'blocked in your browser' : 'not allowed yet'}</strong></p>
        {perm === 'denied' && <Alert variant="warning">Location is blocked. You can still start the ride, but your route will not be recorded. Allow location in your browser settings to record it.</Alert>}
        {startError && <Alert variant="error">{startError}</Alert>}
        <div className="flex flex-wrap gap-2">
          {perm !== 'granted' && perm !== 'denied' && <Button variant="secondary" onClick={allow}>Allow location</Button>}
          <Button onClick={start} loading={busy} disabled={!canStart(b)}>Start ride</Button>
        </div>
      </Card>
    </div>
  )
}
