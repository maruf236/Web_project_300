// Owner: Tamim. Notification centre.
import { RequireAuth } from '../../shared/auth/guards.jsx'
import NotificationsPage from './NotificationsPage.jsx'
import NotificationBadge from './NotificationBadge.jsx'

export const notificationRoutes = [{ path: '/notifications', element: <RequireAuth><NotificationsPage /></RequireAuth> }]
export const notificationNav = [{ to: '/notifications', label: 'Notifications', visible: (u) => !!u, Badge: NotificationBadge }]
