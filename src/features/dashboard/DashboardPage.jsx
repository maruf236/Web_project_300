import { Link } from 'react-router-dom'
import { Card } from '../../shared/ui/index.js'
import { Spinner } from '../../shared/ui/Feedback.jsx'
import { useAuth } from '../../shared/auth/AuthContext.jsx'
import { get } from '../../shared/api/client.js'
import { useApi } from '../../shared/hooks.js'
import { formatBdt, formatDateTime, titleCase } from '../../shared/format.js'
import { isStudent } from '../../shared/roles.js'
import { nextStep, progressPercent, verificationSteps } from './progress.js'

// One small card that loads its own data, so one failing endpoint never breaks the whole dashboard.
function ListCard({ title, loader, render, empty, link }) {
  const { data, error, loading } = useApi(loader, [])
  return (
    <Card title={title}>
      {loading && <Spinner />}
      {error && <p className="text-sm text-slate-600">{error.status === 404 ? 'Not available yet.' : 'Could not load this right now.'}</p>}
      {data && (data.length === 0 ? <p className="text-sm text-slate-600">{empty}</p> : <ul className="space-y-2 text-sm">{data.slice(0, 3).map(render)}</ul>)}
      {link && <p className="mt-3 text-sm"><Link className="text-brand underline" to={link.to}>{link.label}</Link></p>}
    </Card>
  )
}

export default function DashboardPage() {
  const { user } = useAuth()
  const steps = verificationSteps(user)
  const pct = progressPercent(steps)
  const next = nextStep(user)
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-brand">Hello, {user.fullName}</h1>
      <div className="grid gap-4 md:grid-cols-2">
        <Card title="Verification progress">
          <div className="mb-2 h-3 w-full overflow-hidden rounded bg-slate-200" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100} aria-label="Verification progress">
            <div className="h-full bg-brand-accent" style={{ width: `${pct}%` }} />
          </div>
          <p className="mb-2 text-sm">{pct}% complete</p>
          <ul className="mb-2 text-sm">{steps.map((s) => <li key={s.key}>{s.done ? 'Done' : 'To do'}: {s.label}</li>)}</ul>
          {next ? <Link className="text-sm text-brand underline" to={next.to}>Next step: {next.label}</Link> : <p className="text-sm text-green-800">You are fully verified.</p>}
        </Card>
        <Card title="Quick actions">
          <ul className="space-y-2 text-sm">
            {isStudent(user) && <li><Link className="text-brand underline" to="/search">Find a ride</Link></li>}
            <li><Link className="text-brand underline" to="/offers/new">Publish a ride offer</Link></li>
            <li><Link className="text-brand underline" to="/offers">Manage my offers and Service ON/OFF</Link></li>
            {isStudent(user) && <li><Link className="text-brand underline" to="/payments">Payment history</Link></li>}
            <li><Link className="text-brand underline" to="/bookings">My bookings</Link></li>
            <li><Link className="text-brand underline" to="/trips">My trips</Link></li>
            <li><Link className="text-brand underline" to="/rider">Rider and vehicle setup</Link></li>
            <li><Link className="text-brand underline" to="/complaints">Complaints and no-show reports</Link></li>
            <li><Link className="text-brand underline" to="/profile">My profile</Link></li>
          </ul>
        </Card>
        <ListCard title="My bookings" loader={() => get('/api/bookings/mine')} empty="You have no bookings yet." link={{ to: '/bookings', label: 'See all bookings' }}
          render={(b) => <li key={b.id}><strong>{b.origin_name} to {b.destination_name}</strong><br />{formatDateTime(b.departure_at)} | {titleCase(b.state)} | {formatBdt(b.fare_bdt)}</li>} />
        <ListCard title="My offers" loader={() => get('/api/offers/mine')} empty="You have not published any offers." link={{ to: '/offers', label: 'See all offers' }}
          render={(o) => <li key={o.id}><strong>{o.origin_name} to {o.destination_name}</strong><br />{formatDateTime(o.departure_at)} | {titleCase(o.state)} | {formatBdt(o.fare_bdt)}</li>} />
        <Card title="Trips and complaints"><p className="text-sm"><Link className="text-brand underline" to="/trips">Trip history</Link> | <Link className="text-brand underline" to="/complaints">Complaints</Link></p><p className="mt-2 text-sm"><Link className="text-brand underline" to="/notifications">Notifications</Link></p></Card>
      </div>
    </div>
  )
}
