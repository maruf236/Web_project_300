// Placeholder home (Week 1). The real dashboard (Tamim, Week 2) will be added on its own route.
import { Link } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext.jsx'
import { Card } from '../ui/Layout.jsx'
import { Button } from '../ui/Button.jsx'

const Chip = ({ ok, children }) => (
  <span className={`rounded-full px-2 py-1 text-xs font-semibold ${ok ? 'bg-green-100 text-green-800' : 'bg-amber-100 text-amber-900'}`}>{children}</span>
)

export default function Home() {
  const { user } = useAuth()
  if (!user) {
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
  return (
    <Card title={`Hello, ${user.fullName}`}>
      <p className="mb-3 text-sm text-slate-700">Account type: <strong>{user.category}</strong></p>
      <div className="mb-4 flex flex-wrap gap-2">
        <Chip ok={user.emailVerified}>Email {user.emailVerified ? 'verified' : 'not verified'}</Chip>
        <Chip ok={user.phoneVerified}>Phone {user.phoneVerified ? 'verified' : 'not verified'}</Chip>
        <Chip ok={user.identityStatus === 'verified'}>Identity: {user.identityStatus}</Chip>
      </div>
      {!user.emailVerified && <p className="text-sm"><Link className="text-brand underline" to="/verify-email">Verify your email</Link></p>}
      {user.emailVerified && !user.phoneVerified && <p className="text-sm"><Link className="text-brand underline" to="/verify-phone">Verify your phone</Link></p>}
      <p className="mt-4 text-xs text-slate-500">The full dashboard arrives in Week 2.</p>
    </Card>
  )
}
