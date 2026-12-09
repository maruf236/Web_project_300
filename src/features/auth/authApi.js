// Calls to /api/auth/* (see app/routes/auth.py). The backend uses snake_case; the screens use camelCase.
import { get, post } from '../../shared/api/client.js'

export const loginUser = (email, password) => post('/api/auth/login', { email: email.trim(), password })

export function registerUser(v) {
  const body = {
    category: v.category,
    full_name: v.fullName.trim(),
    email: v.email.trim(),
    phone: v.phone.trim(),
    password: v.password,
    consent: v.consent,
  }
  if (v.category === 'student') {
    if (v.institution.trim()) body.institution = v.institution.trim()
    if (v.studentIdNo.trim()) body.student_id_no = v.studentIdNo.trim()
  } else if (v.employer.trim()) {
    body.employer = v.employer.trim()
  }
  return post('/api/auth/register', body)
}

export const verifyEmail = (token) => post('/api/auth/verify-email', { token: token.trim() })
export const sendOtp = () => post('/api/auth/otp/send', {})
export const verifyOtp = (code) => post('/api/auth/otp/verify', { code: code.trim() })
export const fetchMe = () => get('/api/auth/me')
// No backend route yet (tests/test_frontend_backend_contract.py lists it as KNOWN_MISSING).
export const requestRecovery = (email) => post('/api/auth/recover', { email: email.trim() })
