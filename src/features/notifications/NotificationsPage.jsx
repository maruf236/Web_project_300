// T12: notification centre (FR-042). Shows my in-app notifications; "Open" goes to the related screen.
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Alert, Button, Card, FullPageSpinner, useToast } from '../../shared/ui/index.js'
import { useApi } from '../../shared/hooks.js'
import { friendlyError } from '../../shared/errors.js'
import { formatDateTime } from '../../shared/format.js'
import { getNotifications, markRead } from './notificationsApi.js'
import { NOTIFICATIONS_EVENT, eventLink } from './notificationRules.js'

export default function NotificationsPage() {
  const { data, error, loading, reload } = useApi(getNotifications, [])
  const toast = useToast()
  const [busy, setBusy] = useState(false)

  async function mark(ids) {
    setBusy(true)
    try { await markRead(ids); window.dispatchEvent(new Event(NOTIFICATIONS_EVENT)); reload() }
    catch (e) { toast(friendlyError(e), 'error') }
    finally { setBusy(false) }
  }

  if (loading) return <FullPageSpinner />
  if (error) return <Card title="Notifications"><Alert variant="error">{friendlyError(error)}</Alert></Card>
  return (
    <Card title="Notifications">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <p className="text-sm" aria-live="polite">{data.unreadCount ? `${data.unreadCount} unread` : 'You are all caught up.'}</p>
        <Button variant="secondary" onClick={() => mark()} loading={busy} disabled={!data.unreadCount}>Mark all as read</Button>
      </div>
      {data.items.length === 0 && <p className="text-sm text-slate-600">You have no notifications yet.</p>}
      <ul className="space-y-2">
        {data.items.map((n) => {
          const link = eventLink(n.event)
          return (
            <li key={n.id} className={`rounded-md border p-3 text-sm ${n.read ? 'border-slate-200 bg-white' : 'border-brand bg-brand-light'}`}>
              <p className="font-semibold">{!n.read && <span className="sr-only">Unread: </span>}{n.title}</p>
              <p>{n.body}</p>
              <p className="mt-1 text-xs text-slate-600">{formatDateTime(n.createdAt)}</p>
              <div className="mt-2 flex gap-3">
                {link && <Link className="text-brand underline" to={link} onClick={() => { if (!n.read) mark([n.id]) }}>Open</Link>}
                {!n.read && <button type="button" className="text-brand underline" onClick={() => mark([n.id])}>Mark as read</button>}
              </div>
            </li>
          )
        })}
      </ul>
    </Card>
  )
}
