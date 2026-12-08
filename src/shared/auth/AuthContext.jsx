import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react'
import { api, configureApi } from '../api/client.js'

const KEY = 'ridevai.token'
const AuthContext = createContext(null)
export const useAuth = () => useContext(AuthContext)

// The token lives in sessionStorage (cleared when the tab closes). The backend re-checks every request.
const read = () => { try { return sessionStorage.getItem(KEY) } catch { return null } }
const write = (t) => { try { t ? sessionStorage.setItem(KEY, t) : sessionStorage.removeItem(KEY) } catch { /* ignore */ } }

export function AuthProvider({ children }) {
  const [token, setToken] = useState(read)
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(!!read())
  const [suspended, setSuspended] = useState(false)
  const tokenRef = useRef(token)
  tokenRef.current = token

  const logout = useCallback(() => { write(null); setToken(null); setUser(null) }, [])
  const login = useCallback((t, u) => { write(t); tokenRef.current = t; setToken(t); setUser(u); setSuspended(false) }, [])
  const refreshUser = useCallback(async () => { const u = await api('/api/auth/me'); setUser(u); return u }, [])

  useEffect(() => { configureApi({ getToken: () => tokenRef.current, onUnauthorized: logout, onSuspended: () => { setSuspended(true); logout() } }) }, [logout])

  useEffect(() => {
    let alive = true
    if (!token) { setLoading(false); return }
    if (user) { setLoading(false); return }
    api('/api/auth/me').then((u) => alive && setUser(u)).catch(() => alive && logout()).finally(() => alive && setLoading(false))
    return () => { alive = false }
  }, [token]) // eslint-disable-line react-hooks/exhaustive-deps

  const value = useMemo(() => ({ token, user, loading, suspended, login, logout, refreshUser }), [token, user, loading, suspended, login, logout, refreshUser])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
