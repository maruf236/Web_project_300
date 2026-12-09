// Owner: Tamim.
import { RequireAuth } from '../../shared/auth/guards.jsx'
import ProfilePage from './ProfilePage.jsx'

export const profileRoutes = [{ path: '/profile', element: <RequireAuth><ProfilePage /></RequireAuth> }]
export const profileNav = [{ to: '/profile', label: 'Profile', visible: (u) => !!u }]
