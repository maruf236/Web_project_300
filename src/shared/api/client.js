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
let onSuspended = () => {}
export function configureApi(opts) {
  getToken = opts.getToken || (() => null)
  onUnauthorized = opts.onUnauthorized || (() => {})
  onSuspended = opts.onSuspended || (() => {})
}

export async function api(path, { method = 'GET', body, headers = {}, signal } = {}) {
  const h = { Accept: 'application/json', ...headers }
  const token = getToken()
  if (token) h.Authorization = `Bearer ${token}`
  const isForm = typeof FormData !== 'undefined' && body instanceof FormData   // file upload: the browser sets the type
  if (body !== undefined && !isForm) h['Content-Type'] = 'application/json'
  let res
  try {
    res = await fetch(BASE + path, { method, headers: h, body: body === undefined ? undefined : isForm ? body : JSON.stringify(body), signal })
  } catch (e) {
    if (e?.name === 'AbortError') throw e
    throw new ApiError(0, 'Cannot reach the server. Check your connection and try again.', 'NETWORK')
  }
  let data = null
  const text = await res.text()
  if (text) { try { data = JSON.parse(text) } catch { data = null } }
  if (!res.ok) {
    if (res.status === 401 && token) onUnauthorized()   // expired or invalid session
    if (res.status === 403 && data?.code === 'SUSPENDED') onSuspended()   // the backend blocks suspended accounts
    throw new ApiError(res.status, data?.error || `Request failed (${res.status})`, data?.code, data?.details)
  }
  return data
}

export const get = (p, o) => api(p, { ...o, method: 'GET' })
export const post = (p, body, o) => api(p, { ...o, method: 'POST', body })
export const patch = (p, body, o) => api(p, { ...o, method: 'PATCH', body })

// Download a protected file (for example a verification document) with the login token. Returns a Blob.
export async function apiBlob(path, { signal } = {}) {
  const token = getToken()
  let res
  try {
    res = await fetch(BASE + path, { headers: token ? { Authorization: `Bearer ${token}` } : {}, signal })
  } catch (e) {
    if (e?.name === 'AbortError') throw e
    throw new ApiError(0, 'Cannot reach the server. Check your connection and try again.', 'NETWORK')
  }
  if (!res.ok) {
    let data = null
    try { data = JSON.parse(await res.text()) } catch { data = null }
    throw new ApiError(res.status, data?.error || `Request failed (${res.status})`, data?.code)
  }
  return res.blob()
}
