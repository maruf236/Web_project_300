// Owner: Tamim. Pure helpers for the notification centre (no React).
export const POLL_MS = 60000                          // the unread badge is refreshed every minute
export const NOTIFICATIONS_EVENT = 'ridevai:notifications'   // fired after "mark as read" so the badge updates at once

export const unreadCount = (items) => (items || []).filter((i) => !i.read).length
export const badgeText = (n) => (n > 9 ? '9+' : n > 0 ? String(n) : '')

// Where a notification leads. The event names are the ones the backend sends (app/services/notifier.py).
const LINKS = [['verification.', '/verification'], ['booking.', '/bookings'], ['payment.', '/payments'], ['trip.', '/trips'],
               ['noshow.', '/complaints'], ['complaint.', '/complaints'], ['account.', '/dashboard']]
export const eventLink = (event) => LINKS.find(([prefix]) => String(event || '').startsWith(prefix))?.[1] || null
