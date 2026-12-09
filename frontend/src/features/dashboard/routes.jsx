// Owner: Tamim.
import { RequireAuth } from '../../shared/auth/guards.jsx'
import DashboardPage from './DashboardPage.jsx'

export const dashboardRoutes = [{ path: '/dashboard', element: <RequireAuth><DashboardPage /></RequireAuth> }]
export const dashboardNav = [{ to: '/dashboard', label: 'Dashboard', visible: (u) => !!u }]
