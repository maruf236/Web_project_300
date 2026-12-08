// Single place for all backend calls: adds the login token, turns errors into ApiError.
const BASE = import.meta.env?.VITE_API_URL || ''

export class ApiError extends Error {
  constructor(status, message, code, details) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.details = details || []
  }
}

let getToken = () => null
let onUnauthorized = () => {}
export function configureApi(opts) {
  getToken = opts.getToken || (() => null)
  onUnauthorized = opts.onUnauthorized || (() => {})
}

export async function api(path, { method = 'GET', body, headers = {}, signal } = {}) {
  const h = { Accept: 'application/json', ...headers }
  const token = getToken()
  if (token) h.Authorization = `Bearer ${token}`
  if (body !== undefined) h['Content-Type'] = 'application/json'
  let res
  try {
    res = await fetch(BASE + path, { method, headers: h, body: body !== undefined ? JSON.stringify(body) : undefined, signal })
  } catch (e) {
    if (e?.name === 'AbortError') throw e
    throw new ApiError(0, 'Cannot reach the server. Check your connection and try again.', 'NETWORK')
  }
  let data = null
  const text = await res.text()
  if (text) { try { data = JSON.parse(text) } catch { data = null } }
  if (!res.ok) {
    if (res.status === 401 && token) onUnauthorized()   // expired or invalid session
    throw new ApiError(res.status, data?.error || `Request failed (${res.status})`, data?.code, data?.details)
  }
  return data
}

export const get = (p, o) => api(p, { ...o, method: 'GET' })
export const post = (p, body, o) => api(p, { ...o, method: 'POST', body })
export const patch = (p, body, o) => api(p, { ...o, method: 'PATCH', body })
