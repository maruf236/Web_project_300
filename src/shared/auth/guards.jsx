// UI route guards. They only improve the experience: the BACKEND enforces every permission.
import { Navigate, useLocation } from 'react-router-dom'
import { useAuth } from './AuthContext.jsx'
import { FullPageSpinner } from '../ui/Feedback.jsx'

export function RequireAuth({ children }) {
  const { user, loading } = useAuth()
  const location = useLocation()
  if (loading) return <FullPageSpinner />
  if (!user) return <Navigate to="/login" replace state={{ from: location }} />
  return children
}

// categories: ['student'] | ['professional'] ; staffRoles: ['admin', 'verification_officer', ...]
export function RequireRole({ categories, staffRoles, children }) {
  const { user, loading } = useAuth()
  const location = useLocation()
  if (loading) return <FullPageSpinner />
  if (!user) return <Navigate to="/login" replace state={{ from: location }} />
  const okCat = !categories || categories.includes(user.category)
  const okStaff = !staffRoles || staffRoles.includes(user.staffRole)
  if (!(okCat && okStaff)) return <Navigate to="/forbidden" replace />
  return children
}

// Needs verified email AND phone (FR-002) before protected features.
export function RequireContactVerified({ children }) {
  const { user, loading } = useAuth()
  if (loading) return <FullPageSpinner />
  if (!user) return <Navigate to="/login" replace />
  if (!user.emailVerified) return <Navigate to="/verify-email" replace />
  if (!user.phoneVerified) return <Navigate to="/verify-phone" replace />
  return children
}
