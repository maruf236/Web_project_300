// Owner: Tamim. Both endpoints exist in the Flask backend (app/routes/notifications.py).
import { get, post } from '../../shared/api/client.js'

// -> { unreadCount, items: [{ id, event, title, body, createdAt, read }] }  (newest first, at most 50, my own only)
export const getNotifications = () => get('/api/notifications')
// no ids = mark ALL of my notifications as read; ids = only those (at most 100). -> { updated }
export const markRead = (ids) => post('/api/notifications/read', ids?.length ? { ids } : {})
