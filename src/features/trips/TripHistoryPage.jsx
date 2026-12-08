// S9: trip history, created automatically from started trips. Only MY trips (FR-041).
import { Link } from 'react-router-dom'
import { Alert, Card, DataTable, FullPageSpinner } from '../../shared/ui/index.js'
import { useApi } from '../../shared/hooks.js'
import { friendlyError } from '../../shared/errors.js'
import { formatBdt, formatDateTime } from '../../shared/format.js'
import { listTrips } from './tripsApi.js'
import { tripState } from './tripRules.js'

const badge = { success: 'bg-green-100 text-green-800', error: 'bg-red-100 text-red-800', warning: 'bg-amber-100 text-amber-900', info: 'bg-sky-100 text-sky-900' }

export default function TripHistoryPage() {
  const { data, error, loading } = useApi(listTrips, [])
  if (loading) return <FullPageSpinner />
  if (error) return <Card title="My trips"><Alert variant="info">{error.status === 404 ? 'Trip history is not available yet.' : friendlyError(error)}</Alert></Card>
  const columns = [
    { key: 'startedAt', header: 'Started', render: (t) => formatDateTime(t.startedAt) },
    { key: 'trip', header: 'Trip', render: (t) => `${t.origin} to ${t.destination}` },
    { key: 'myRole', header: 'You were', render: (t) => t.myRole },
    { key: 'actualDistanceKm', header: 'Distance', render: (t) => (t.actualDistanceKm ? `${t.actualDistanceKm} km` : '-') },
    { key: 'fareBdt', header: 'Fare', render: (t) => formatBdt(t.fareBdt) },
    { key: 'state', header: 'Status', render: (t) => { const i = tripState(t.state); return <span className={`rounded-full px-2 py-1 text-xs font-semibold ${badge[i.tone]}`}>{i.label}</span> } },
    { key: 'open', header: '', render: (t) => <Link className="text-brand underline" to={`/trips/${t.id}`}>{t.state === 'in_progress' ? 'Open' : 'Details'}</Link> },
  ]
  return <Card title="My trips"><DataTable columns={columns} rows={data} empty="You have no trips yet. A trip is created when you start a ride from a confirmed booking." /></Card>
}
