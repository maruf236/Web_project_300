// Pages like login/register are for people who are NOT logged in; logged-in people go to the dashboard.
import { Navigate } from 'react-router-dom'
import { useAuth } from '../../shared/auth/AuthContext.jsx'
import { FullPageSpinner } from '../../shared/ui/index.js'

export default function GuestOnly({ children }) {
  const { user, loading } = useAuth()
  if (loading) return <FullPageSpinner />
  if (user) return <Navigate to="/dashboard" replace />
  return children
}
