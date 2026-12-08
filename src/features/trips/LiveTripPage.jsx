// S8: live trip, end trip, Review Required state, and automatic recovery after the browser was closed (FR-036..FR-040).
import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Alert, Button, Card, FullPageSpinner, Modal, useToast } from '../../shared/ui/index.js'
import { useApi } from '../../shared/hooks.js'
import { friendlyError } from '../../shared/errors.js'
import { formatBdt, formatDateTime } from '../../shared/format.js'
import { endTrip, getTrip, sendLocation } from './tripsApi.js'
import { FLUSH_INTERVAL_MS, TRACKING_TEXT, enqueue, formatElapsed, isPermanentError, loadQueue, pointFromPosition, saveQueue, shouldSample, tripState } from './tripRules.js'

const badge = { success: 'bg-green-100 text-green-800', error: 'bg-red-100 text-red-800', warning: 'bg-amber-100 text-amber-900', info: 'bg-sky-100 text-sky-900' }

export default function LiveTripPage() {
  const { tripId } = useParams()
  const { data: trip, error, loading, reload } = useApi(() => getTrip(tripId), [tripId])
  const toast = useToast()
  const [tracking, setTracking] = useState('starting')
  const [lastFix, setLastFix] = useState(null)
  const [pending, setPending] = useState(0)
  const [now, setNow] = useState(Date.now())
  const [confirmEnd, setConfirmEnd] = useState(false)
  const [ending, setEnding] = useState(false)
  const [endError, setEndError] = useState('')
  const queue = useRef([])
  const lastSample = useRef(null)
  const watchId = useRef(null)
  const flushing = useRef(false)
  const lastPos = useRef(null)
  const active = trip?.state === 'in_progress'

  const flush = useCallback(async () => {
    if (flushing.current || !queue.current.length) return
    flushing.current = true
    try {
      while (queue.current.length) {
        try { await sendLocation(tripId, queue.current[0]) }
        catch (e) { if (!isPermanentError(e)) break }                 // no network: keep the points and retry later
        queue.current = queue.current.slice(1)
        saveQueue(localStorage, tripId, queue.current); setPending(queue.current.length)
      }
    } finally { flushing.current = false }
  }, [tripId])

  useEffect(() => { const t = setInterval(() => setNow(Date.now()), 1000); return () => clearInterval(t) }, [])

  useEffect(() => {
    if (!active) return
    queue.current = loadQueue(localStorage, tripId); setPending(queue.current.length)   // points left over from before the browser was closed
    if (!navigator.geolocation) { setTracking('unavailable'); return }
    watchId.current = navigator.geolocation.watchPosition(
      (pos) => {
        lastPos.current = pos; setLastFix(pos.timestamp); setTracking('active')
        if (shouldSample(lastSample.current, Date.now())) {
          lastSample.current = Date.now()
          queue.current = enqueue(queue.current, pointFromPosition(pos))
          saveQueue(localStorage, tripId, queue.current); setPending(queue.current.length); flush()
        }
      },
      (err) => setTracking(err.code === 1 ? 'denied' : 'no_signal'),
      { enableHighAccuracy: true, maximumAge: 10000, timeout: 20000 })
    const f = setInterval(flush, FLUSH_INTERVAL_MS)
    flush()
    return () => { navigator.geolocation.clearWatch(watchId.current); clearInterval(f) }
  }, [active, tripId, flush])

  async function end() {
    setEnding(true); setEndError('')
    try {
      await flush()
      const p = lastPos.current
      const r = await endTrip(tripId, p ? { lon: p.coords.longitude, lat: p.coords.latitude } : {})
      saveQueue(localStorage, tripId, [])
      setConfirmEnd(false); reload()
      toast(r?.state === 'review_required' ? 'Trip ended. It needs a review.' : 'Trip completed.', r?.state === 'review_required' ? 'warning' : 'success')
    } catch (e) { setEndError(friendlyError(e)) }
    finally { setEnding(false) }
  }

  if (loading) return <FullPageSpinner />
  if (error) return <Alert variant="error">{error.status === 404 ? 'This trip was not found.' : friendlyError(error)}</Alert>
  const st = tripState(trip.state)
  return (
    <div className="mx-auto max-w-lg">
      <Card title={`${trip.origin} to ${trip.destination}`}>
        <p className="mb-3"><span className={`rounded-full px-3 py-1 text-sm font-semibold ${badge[st.tone]}`}>{st.label}</span></p>
        {active ? (
          <>
            <p className="mb-1 text-3xl font-bold tabular-nums" aria-label="Time since the ride started">{formatElapsed(now - new Date(trip.startedAt).getTime())}</p>
            <p className="mb-3 text-xs text-slate-600">Started {formatDateTime(trip.startedAt)}</p>
            <Alert variant={tracking === 'active' ? 'success' : tracking === 'starting' ? 'info' : 'warning'}>{TRACKING_TEXT[tracking]}</Alert>
            <p className="mb-1 text-xs text-slate-600">Last location update: {lastFix ? formatDateTime(new Date(lastFix).toISOString()) : 'none yet'} | Waiting to be sent: {pending}</p>
            <p className="mb-4 text-xs text-slate-600">Keep this page open for the best route record. If you close the browser the trip stays open and tracking resumes when you come back.</p>
            <Button variant="danger" onClick={() => { setConfirmEnd(true); setEndError('') }}>End ride</Button>
          </>
        ) : (
          <>
            <dl className="mb-3 space-y-1 text-sm">
              <div className="flex justify-between"><dt>Distance</dt><dd>{trip.actualDistanceKm ? `${trip.actualDistanceKm} km` : '-'}</dd></div>
              <div className="flex justify-between"><dt>Fare</dt><dd>{formatBdt(trip.fareBdt)}</dd></div>
              <div className="flex justify-between"><dt>Ended</dt><dd>{formatDateTime(trip.endedAt)}</dd></div>
            </dl>
            {trip.state === 'review_required' && <Alert variant="warning" title="Needs a review">The end of this trip was not confirmed. A reviewer will check it. Your trip record is safe.</Alert>}
            {trip.state === 'completed' && <Alert variant="success">This trip is complete and saved in your history.</Alert>}
          </>
        )}
        <p className="mt-3 text-sm"><Link className="text-brand underline" to="/trips">Trip history</Link></p>
      </Card>
      <Modal open={confirmEnd} title="End this ride?" onClose={() => setConfirmEnd(false)}>
        <p className="mb-3 text-sm">Confirm only when the passenger has arrived. We save the end time and your last location.</p>
        {endError && <Alert variant="error">{endError}</Alert>}
        <div className="flex gap-2"><Button variant="danger" loading={ending} onClick={end}>Yes, end ride</Button><Button variant="secondary" onClick={() => setConfirmEnd(false)}>Keep riding</Button></div>
      </Modal>
    </div>
  )
}
