// Owner: Sarwar. Complaint and no-show screens.
import { RequireContactVerified } from '../../shared/auth/guards.jsx'
import ComplaintsPage from './ComplaintsPage.jsx'

export const complaintRoutes = [{ path: '/complaints', element: <RequireContactVerified><ComplaintsPage /></RequireContactVerified> }]
export const complaintNav = [{ to: '/complaints', label: 'Complaints', visible: (u) => !!u }]
