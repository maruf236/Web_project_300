// Owner: Sarwar. Pure rules for trips and GPS tracking (no React, no browser) so they can be tested.
import { titleCase } from '../../shared/format.js'

export const TRIP_STATES = {
  in_progress: { label: 'In progress', tone: 'info' },
  completed: { label: 'Completed', tone: 'success' },
  review_required: { label: 'Review required', tone: 'warning' },   // the end of the trip was never confirmed (FR-040)
  cancelled: { label: 'Cancelled', tone: 'error' },
}
export const tripState = (s) => TRIP_STATES[s] || { label: titleCase(s) || 'Unknown', tone: 'info' }

export const SAMPLE_INTERVAL_MS = 15000   // PROPOSED (OR-08 is open): one location point every 15 seconds
export const FLUSH_INTERVAL_MS = 5000     // how often unsent points are retried
export const MAX_QUEUE = 500

export const canStart = (booking) => booking?.state === 'confirmed'        // a trip starts from a CONFIRMED (paid) booking
export const shouldSample = (lastMs, nowMs, interval = SAMPLE_INTERVAL_MS) => lastMs == null || nowMs - lastMs >= interval

// recorded_at comes from the phone's GPS time, so re-sending the same point never creates a duplicate (FR-039)
export const pointFromPosition = (pos) => ({ lon: pos.coords.longitude, lat: pos.coords.latitude, recorded_at: new Date(pos.timestamp).toISOString() })

export function enqueue(queue, point, max = MAX_QUEUE) {
  if (queue.some((p) => p.recorded_at === point.recorded_at)) return queue
  const next = [...queue, point]
  return next.length > max ? next.slice(next.length - max) : next
}

// A network problem keeps the point for a later retry. A reply like 400 or 404 means the server will never accept it, so drop it.
export const isPermanentError = (e) => e?.status >= 400 && e?.status < 500 && e.status !== 408 && e.status !== 429

export function formatElapsed(ms) {
  const s = Math.max(0, Math.floor(ms / 1000))
  const p = (n) => String(n).padStart(2, '0')
  return `${p(Math.floor(s / 3600))}:${p(Math.floor((s % 3600) / 60))}:${p(s % 60)}`
}

// Unsent points survive a closed tab or browser (FR-039). `storage` is localStorage in the app.
export const queueKey = (tripId) => `ridevai.gps.${tripId}`
export function loadQueue(storage, tripId) {
  try { const q = JSON.parse(storage.getItem(queueKey(tripId)) || '[]'); return Array.isArray(q) ? q : [] } catch { return [] }
}
export function saveQueue(storage, tripId, queue) {
  try { queue.length ? storage.setItem(queueKey(tripId), JSON.stringify(queue)) : storage.removeItem(queueKey(tripId)) } catch { /* storage full or blocked */ }
}

export const TRACKING_TEXT = {
  starting: 'Waiting for your first location...',
  active: 'Tracking is working',
  denied: 'Location permission was denied. The trip continues but no route is recorded.',
  no_signal: 'No GPS signal right now. Tracking resumes automatically.',
  unavailable: 'This browser cannot share location.',
}
