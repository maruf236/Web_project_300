import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext.jsx'
import { Button } from '../ui/Button.jsx'

// nav item: { to, label, visible?: (user) => boolean }
export default function AppLayout({ nav = [] }) {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const items = nav.filter((n) => (n.visible ? n.visible(user) : true))
  const link = ({ isActive }) => `rounded px-3 py-2 text-sm font-medium ${isActive ? 'bg-white text-brand' : 'text-white hover:bg-brand-dark'}`
  return (
    <div className="flex min-h-screen flex-col">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:rounded focus:bg-white focus:p-2">Skip to main content</a>
      <header className="bg-brand">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-2 px-4 py-3">
          <Link to="/" className="text-xl font-bold tracking-wide text-white">RIDEVAI</Link>
          <nav aria-label="Main" className="flex flex-wrap items-center gap-1">
            <NavLink to="/" end className={link}>Home</NavLink>
            {items.map((n) => <NavLink key={n.to} to={n.to} className={link}>{n.label}</NavLink>)}
            {user && (
              <Button variant="secondary" className="ml-2 !py-1" onClick={() => { logout(); navigate('/login') }}>Log out</Button>
            )}
          </nav>
        </div>
      </header>
      <main id="main" className="mx-auto w-full max-w-6xl flex-1 px-4 py-6">
        <Outlet />
      </main>
      <footer className="border-t border-slate-200 py-4 text-center text-xs text-slate-600">
        RIDEVAI - Verified motorcycle ride-sharing for Bangladesh | CSE 300 &amp; CSE 323, Metropolitan University
      </footer>
    </div>
  )
}
