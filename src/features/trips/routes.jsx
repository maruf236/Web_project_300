// Owner: Sarwar. Trip screens (both the student and the provider use them).
import { RequireContactVerified } from '../../shared/auth/guards.jsx'
import StartRidePage from './StartRidePage.jsx'
import LiveTripPage from './LiveTripPage.jsx'
import TripHistoryPage from './TripHistoryPage.jsx'

const verified = (el) => <RequireContactVerified>{el}</RequireContactVerified>
export const tripRoutes = [
  { path: '/trips', element: verified(<TripHistoryPage />) },
  { path: '/trips/start/:bookingId', element: verified(<StartRidePage />) },
  { path: '/trips/:tripId', element: verified(<LiveTripPage />) },
]
export const tripNav = [{ to: '/trips', label: 'My trips', visible: (u) => !!u }]
