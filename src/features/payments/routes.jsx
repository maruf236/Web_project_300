// Owner: Sarwar. Payment screens (students pay; the backend still checks everything).
import { RequireRole } from '../../shared/auth/guards.jsx'
import { isStudent } from '../../shared/roles.js'
import PayPage from './PayPage.jsx'
import PaymentResultPage from './PaymentResultPage.jsx'
import PaymentHistoryPage from './PaymentHistoryPage.jsx'

const student = (el) => <RequireRole categories={['student']}>{el}</RequireRole>

export const paymentRoutes = [
  { path: '/pay/:bookingId', element: student(<PayPage />) },
  { path: '/payment/result', element: student(<PaymentResultPage />) },
  { path: '/payments', element: student(<PaymentHistoryPage />) },
]
export const paymentNav = [{ to: '/payments', label: 'Payments', visible: isStudent }]
