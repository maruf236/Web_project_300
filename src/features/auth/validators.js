// Front-end checks that mirror the backend rules in app/routes/auth.py. The backend still checks everything again.
const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
const PHONE = /^(\+?88)?01[3-9]\d{8}$/
const STUDENT_DOMAINS = ['.ac.bd', '.edu.bd']

export function validateLogin(v) {
  const e = {}
  if (!v.email.trim()) e.email = 'Enter your email.'
  else if (!EMAIL.test(v.email.trim())) e.email = 'Enter a valid email address.'
  if (!v.password) e.password = 'Enter your password.'
  return e
}

export function validateRegister(v) {
  const e = {}
  if (v.fullName.trim().length < 2) e.fullName = 'Enter your full name (at least 2 characters).'
  const email = v.email.trim().toLowerCase()
  if (!EMAIL.test(email)) e.email = 'Enter a valid email address.'
  else if (v.category === 'student' && !STUDENT_DOMAINS.some((d) => email.endsWith(d))) e.email = 'Students must use an institutional email ending in .ac.bd or .edu.bd.'
  if (!PHONE.test(v.phone.trim())) e.phone = 'Enter a valid Bangladesh mobile number, e.g. 01712345678.'
  if (v.password.length < 10) e.password = 'Use at least 10 characters.'
  else if (v.password.length > 128) e.password = 'Use at most 128 characters.'
  if (v.confirm !== v.password) e.confirm = 'The two passwords do not match.'
  if (!v.consent) e.consent = 'You must agree to continue.'
  return e
}

export const validateToken = (t) => (/^[0-9a-f]{64}$/.test(t.trim()) ? '' : 'Paste the full 64-character code from your email.')
export const validateOtp = (c) => (/^\d{6}$/.test(c.trim()) ? '' : 'Enter the 6-digit code.')

// Backend validation errors look like { details: [{ path: 'phone', message: '...' }] }.
const API_FIELD = { full_name: 'fullName', student_id_no: 'studentIdNo' }
export function fieldErrorsFromApi(err) {
  const out = {}
  for (const d of err?.details || []) {
    const key = API_FIELD[d.path] || d.path
    if (key && !out[key]) out[key] = d.message
  }
  return out
}
