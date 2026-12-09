// Owner: Tamim. This file also gathers Tamim's other folders (dashboard, profile, verification),
// so App.jsx (Sarwar) never has to change when Tamim adds screens.
import GuestOnly from './GuestOnly.jsx'
import { RequireAuth } from '../../shared/auth/guards.jsx'
import RegisterPage from './RegisterPage.jsx'
import LoginPage from './LoginPage.jsx'
import VerifyEmailPage from './VerifyEmailPage.jsx'
import VerifyPhonePage from './VerifyPhonePage.jsx'
import RecoveryPage from './RecoveryPage.jsx'
import { dashboardRoutes, dashboardNav } from '../dashboard/routes.jsx'
import { profileRoutes, profileNav } from '../profile/routes.jsx'
import { verificationRoutes, verificationNav } from '../verification/routes.jsx'
import { notificationRoutes, notificationNav } from '../notifications/routes.jsx'

export const authRoutes = [
  { path: '/register', element: <GuestOnly><RegisterPage /></GuestOnly> },
  { path: '/login', element: <GuestOnly><LoginPage /></GuestOnly> },
  { path: '/verify-email', element: <VerifyEmailPage /> },
  { path: '/verify-phone', element: <RequireAuth><VerifyPhonePage /></RequireAuth> },
  { path: '/recover', element: <GuestOnly><RecoveryPage /></GuestOnly> },
  ...dashboardRoutes, ...profileRoutes, ...verificationRoutes, ...notificationRoutes,
]

export const authNav = [
  { to: '/login', label: 'Log in', visible: (u) => !u },
  { to: '/register', label: 'Register', visible: (u) => !u },
  ...dashboardNav, ...notificationNav, ...verificationNav, ...profileNav,
]
