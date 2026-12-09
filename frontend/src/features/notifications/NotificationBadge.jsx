// The red number next to "Notifications" in the menu.
import { useEffect, useState } from 'react'
import { getNotifications } from './notificationsApi.js'
import { NOTIFICATIONS_EVENT, POLL_MS, badgeText } from './notificationRules.js'

export default function NotificationBadge() {
  const [n, setN] = useState(0)
  useEffect(() => {
    let alive = true
    const load = () => getNotifications().then((d) => alive && setN(d.unreadCount)).catch(() => {})   // a failing badge must never break the menu
    load()
    const timer = setInterval(load, POLL_MS)
    window.addEventListener(NOTIFICATIONS_EVENT, load)
    return () => { alive = false; clearInterval(timer); window.removeEventListener(NOTIFICATIONS_EVENT, load) }
  }, [])
  const text = badgeText(n)
  return text ? <span className="ml-1 rounded-full bg-red-600 px-1.5 text-xs font-bold text-white" aria-label={`${n} unread`}>{text}</span> : null
}
