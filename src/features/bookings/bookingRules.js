// Owner: Ali. Pure rules for the booking screens (no React). The backend repeats every check.
export const BOOKING_STATES = {
  pending: { label: 'Waiting for payment', tone: 'warning' },
  confirmed: { label: 'Confirmed', tone: 'success' },
  cancelled: { label: 'Cancelled', tone: 'error' },
  completed: { label: 'Completed', tone: 'info' },
}
export const bookingState = (s) => BOOKING_STATES[s] || { label: String(s || 'Unknown'), tone: 'info' }

// A student can pay while the booking is pending and the 10-minute seat hold has not run out.
export const canPay = (b, nowMs = Date.now()) =>
  b.myRole === 'student' && b.state === 'pending' && !!b.hold_expires_at && new Date(b.hold_expires_at).getTime() > nowMs

// Pending and confirmed bookings can be cancelled (the backend also blocks it once the trip has started).
// A confirmed (paid) booking can be started (Start Ride, S7).
export const canStartRide = (b) => b.state === 'confirmed'

export const canCancel = (b) => b.state === 'pending' || b.state === 'confirmed'

export function validateCancel(reason) {
  const r = String(reason || '').trim()
  if (r.length < 3) return 'Give a reason (at least 3 characters).'
  if (r.length > 500) return 'The reason is too long (500 characters at most).'
  return null
}

// A provider cancelling a booking withdraws the whole offer and no replacement is assigned (FR-045).
export const cancelWarning = (role) =>
  role === 'provider'
    ? 'This will cancel the booking AND withdraw your whole offer. No other student will be assigned.'
    : 'Your seat will become available to other students.'

// Header value that makes a repeated "Book" request safe: the backend allows 8 to 100 letters, digits, _ or -.
export function newIdempotencyKey(rand = () => Math.random().toString(36).slice(2, 12)) {
  return `bk-${Date.now().toString(36)}-${rand()}${rand()}`.slice(0, 100)
}
export const KEY_RE = /^[A-Za-z0-9_-]{8,100}$/
