// Owner: Sarwar. The trips backend (Sarwar's backend Week 6) is NOT built yet. Contract: docs/trips_complaints_api_contract.md
// Set VITE_USE_MOCKS=true in .env to try the screens with fake data kept in this browser tab.
import { get, post } from '../../shared/api/client.js'

export const isMockTrips = import.meta.env?.VITE_USE_MOCKS === 'true'
const KEY = 'ridevai.mock.trips'
const load = () => { try { return JSON.parse(sessionStorage.getItem(KEY) || '[]') } catch { return [] } }
const save = (t) => { try { sessionStorage.setItem(KEY, JSON.stringify(t)) } catch { /* ignore */ } }

// -> { id, bookingId, state, startedAt, endedAt, origin, destination, actualDistanceKm, fareBdt, paymentState, myRole }
export async function startTrip(bookingId, pos) {
  if (isMockTrips) {
    const found = load().find((t) => t.bookingId === bookingId && t.state === 'in_progress')
    if (found) return found
    const t = { id: `mock-${Date.now()}`, bookingId, state: 'in_progress', startedAt: new Date().toISOString(), endedAt: null, origin: 'Dhanmondi', destination: 'Uttara', actualDistanceKm: null, fareBdt: '40.00', paymentState: 'confirmed', myRole: 'student' }
    save([t, ...load()]); return t
  }
  return post('/api/trips/start', { booking_id: bookingId, ...(pos || {}) })
}
export const getTrip = async (id) => (isMockTrips ? (load().find((t) => t.id === id) || Promise.reject(Object.assign(new Error('Trip not found'), { status: 404 }))) : get(`/api/trips/${id}`))
export const sendLocation = async (id, point) => (isMockTrips ? { ok: true } : post(`/api/trips/${id}/location`, point))   // { lon, lat, recorded_at }
export async function endTrip(id, pos) {
  if (isMockTrips) {
    const all = load(), t = all.find((x) => x.id === id)
    if (t) { t.state = 'completed'; t.endedAt = new Date().toISOString(); t.actualDistanceKm = '4.2'; save(all) }
    return t
  }
  return post(`/api/trips/${id}/end`, pos || {})      // -> trip with state 'completed' or 'review_required'
}
export const listTrips = async () => (isMockTrips ? load() : get('/api/trips/mine'))

export const currentPosition = (timeout = 8000) => new Promise((resolve, reject) => {
  if (!navigator.geolocation) { reject(new Error('unavailable')); return }
  navigator.geolocation.getCurrentPosition((p) => resolve({ lon: p.coords.longitude, lat: p.coords.latitude }), reject, { enableHighAccuracy: true, timeout, maximumAge: 30000 })
})
