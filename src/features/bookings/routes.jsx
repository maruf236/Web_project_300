// Owner: Ali. Booking screens (students book; both sides see their bookings).
import { RequireContactVerified, RequireRole } from '../../shared/auth/guards.jsx'
import BookingPage from './BookingPage.jsx'
import MyBookingsPage from './MyBookingsPage.jsx'

export const bookingsRoutes = [
  { path: '/book/:offerId', element: <RequireRole categories={['student']}><RequireContactVerified><BookingPage /></RequireContactVerified></RequireRole> },
  { path: '/bookings', element: <RequireContactVerified><MyBookingsPage /></RequireContactVerified> },
]
export const bookingsNav = [{ to: '/bookings', label: 'My bookings', visible: (u) => !!u }]
