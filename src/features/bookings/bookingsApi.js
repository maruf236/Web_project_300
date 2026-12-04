// Owner: Ali. Every endpoint here exists in the Flask backend (app/routes/bookings.py).
import { get, patch, post } from '../../shared/api/client.js'

// -> { offerId, provider, origin, destination, departureAt, windowMinutes, seats, finalFareBdt, currency, matchPercent, roadDistanceKm, paymentMethod, seatHoldMinutes }
export const previewBooking = (offerId, route) => post('/api/bookings/preview', { offer_id: offerId, route })
// -> { booking: { id, state: 'pending', fare_bdt, hold_expires_at, ... }, summary, nextStep }   (201 new, 200 if the same Idempotency-Key was replayed)
export const createBooking = (offerId, route, key) => post('/api/bookings', { offer_id: offerId, route }, { headers: { 'Idempotency-Key': key } })
export const myBookings = () => get('/api/bookings/mine')
export const cancelBooking = (id, reason) => patch(`/api/bookings/${id}/cancel`, { reason })
