// Owner: Sarwar. Visitors see a welcome card; logged-in users go straight to their dashboard (Tamim's /dashboard).
import { Link, Navigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext.jsx'
import { Card } from '../ui/Layout.jsx'
import { Button } from '../ui/Button.jsx'
import { FullPageSpinner } from '../ui/Feedback.jsx'

export default function Home() {
  const { user, loading } = useAuth()
  if (loading) return <FullPageSpinner />
  if (user) return <Navigate to="/dashboard" replace />
  return (
    <Card title="Welcome to RIDEVAI">
      <p className="mb-4 text-sm text-slate-700">Share motorcycle rides with verified students and professionals along routes they already travel. Payment is bKash only.</p>
      <div className="flex gap-2">
        <Link to="/login"><Button>Log in</Button></Link>
        <Link to="/register"><Button variant="secondary">Create account</Button></Link>
      </div>
    </Card>
  )
}
