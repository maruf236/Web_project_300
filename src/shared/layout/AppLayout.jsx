import { useEffect, useState } from 'react'
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext.jsx'
import { Button } from '../ui/Button.jsx'

// nav item: { to, label, visible?: (user) => boolean }. Each teammate supplies their own items.
export default function AppLayout({ nav = [] }) {
  const { user, logout, suspended } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [open, setOpen] = useState(false)
  useEffect(() => setOpen(false), [location.pathname])
  const items = nav.filter((n) => (n.visible ? n.visible(user) : true))
  const link = ({ isActive }) => `block rounded px-3 py-2 text-sm font-medium ${isActive ? 'bg-white text-brand' : 'text-white hover:bg-brand-dark'}`
  return (
    <div className="flex min-h-screen flex-col">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:rounded focus:bg-white focus:p-2">Skip to main content</a>
      <header className="bg-brand">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-2 px-4 py-3">
          <Link to="/" className="text-xl font-bold tracking-wide text-white">RIDEVAI</Link>
          <button type="button" className="rounded border border-white px-3 py-1 text-sm text-white md:hidden" aria-expanded={open} aria-controls="main-nav" onClick={() => setOpen((o) => !o)}>
            {open ? 'Close menu' : 'Menu'}
          </button>
          <nav id="main-nav" aria-label="Main" className={`${open ? 'flex' : 'hidden'} w-full flex-col gap-1 md:flex md:w-auto md:flex-row md:items-center`}>
            {!user && <NavLink to="/" end className={link}>Home</NavLink>}
            {items.map((n) => <NavLink key={n.to} to={n.to} className={link}>{n.label}</NavLink>)}
            {user && (
              <div className="mt-2 flex items-center gap-2 md:ml-3 md:mt-0">
                <span className="text-xs text-white/80">{user.fullName}</span>
                <Button variant="secondary" className="!py-1" onClick={() => { logout(); navigate('/login') }}>Log out</Button>
              </div>
            )}
          </nav>
        </div>
      </header>
      <main id="main" className="mx-auto w-full max-w-6xl flex-1 px-4 py-6">
        {suspended && (
          <div role="alert" className="mb-4 rounded-md border-l-4 border-red-600 bg-red-50 p-3 text-sm text-red-900">
            <p className="font-semibold">Your account is suspended.</p>
            <p>You cannot use RIDEVAI until the suspension ends. Contact the administrator if you think this is a mistake.</p>
          </div>
        )}
        <Outlet />
      </main>
      <footer className="border-t border-slate-200 py-4 text-center text-xs text-slate-600">
        RIDEVAI - Verified motorcycle ride-sharing for Bangladesh | CSE 300 &amp; CSE 323, Metropolitan University
      </footer>
    </div>
  )
}
