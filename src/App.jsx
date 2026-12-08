// Owner: Sarwar. Each teammate exports `xxxRoutes` and `xxxNav` from their own routes.jsx;
// to add a screen, edit YOUR routes.jsx only. This file just joins them.
import { Routes, Route } from 'react-router-dom'
import AppLayout from './shared/layout/AppLayout.jsx'
import Home from './shared/pages/Home.jsx'
import { NotFound, Forbidden } from './shared/pages/ErrorPages.jsx'
import { authRoutes, authNav } from './features/auth/routes.jsx'            // Tamim (auth, dashboard, profile, verification)
import { mapRoutes, mapNav } from './features/map/routes.jsx'               // Ali (map, offers, search)
import { paymentRoutes, paymentNav } from './features/payments/routes.jsx'  // Sarwar
import { tripRoutes, tripNav } from './features/trips/routes.jsx'            // Sarwar
import { complaintRoutes, complaintNav } from './features/complaints/routes.jsx'  // Sarwar

const routes = [...authRoutes, ...mapRoutes, ...paymentRoutes, ...tripRoutes, ...complaintRoutes]
const nav = [...authNav, ...mapNav, ...paymentNav, ...tripNav, ...complaintNav]

export default function App() {
  return (
    <Routes>
      <Route element={<AppLayout nav={nav} />}>
        <Route index element={<Home />} />
        {routes.map((r) => (
          <Route key={r.path} path={r.path} element={r.element} />
        ))}
        <Route path="/forbidden" element={<Forbidden />} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  )
}
