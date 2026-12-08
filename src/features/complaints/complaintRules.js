// Owner: Sarwar. Pure rules for complaints and no-show reports (FR-046..FR-051). No React.
import { titleCase } from '../../shared/format.js'

export const KINDS = [
  { value: 'safety', label: 'Safety concern' }, { value: 'behaviour', label: 'Behaviour of the other person' },
  { value: 'payment', label: 'Payment problem' }, { value: 'other', label: 'Something else' },
]
const MAX_EVIDENCE_BYTES = 5 * 1024 * 1024

export function validateComplaint({ kind, details }) {
  const e = {}
  if (!KINDS.some((k) => k.value === kind)) e.kind = 'Choose what the complaint is about.'
  const d = String(details || '').trim()
  if (d.length < 10) e.details = 'Describe what happened (at least 10 characters).'
  else if (d.length > 1000) e.details = 'Please keep it under 1000 characters.'
  return e
}

export function validateNoShow({ bookingId, details, file }) {
  const e = {}
  if (!bookingId) e.bookingId = 'Choose the booking.'
  const d = String(details || '').trim()
  if (d.length < 10) e.details = 'Describe what happened (at least 10 characters).'
  else if (d.length > 1000) e.details = 'Please keep it under 1000 characters.'
  if (file) {
    if (file.size > MAX_EVIDENCE_BYTES) e.file = 'The evidence file is larger than 5 MB.'
    else if (!/\.(pdf|jpe?g|png)$/i.test(file.name || '')) e.file = 'Evidence must be a PDF, JPEG or PNG file.'
  }
  return e
}

export const validateReply = (text) => (String(text || '').trim().length < 5 ? 'Write at least 5 characters.' : String(text).length > 1000 ? 'Please keep it under 1000 characters.' : null)

// A no-show needs evidence, a response from the other person, a review and an appeal (FR-047). Three confirmed ones cause a suspension (FR-049).
export const NO_SHOW_STATES = {
  reported: { label: 'Reported, waiting for a response', tone: 'warning' },
  responded: { label: 'Response received, waiting for review', tone: 'info' },
  under_review: { label: 'Under review', tone: 'info' },
  confirmed: { label: 'Confirmed', tone: 'error' },
  dismissed: { label: 'Dismissed', tone: 'success' },
  appealed: { label: 'Appeal under review', tone: 'warning' },
}
export const noShowState = (s) => NO_SHOW_STATES[s] || { label: titleCase(s) || 'Unknown', tone: 'info' }

export function buildNoShowForm({ bookingId, details, file }) {
  const fd = new FormData()
  fd.append('booking_id', bookingId); fd.append('details', details.trim())
  if (file) fd.append('file', file)
  return fd
}
// Only bookings that were confirmed can have a no-show (a cancellation is never a no-show, FR-046).
export const reportableBookings = (bookings) => (bookings || []).filter((b) => b.state === 'confirmed')
