// Owner: Sarwar. The complaints backend (Sarwar's backend Week 7) is NOT built yet. Contract: docs/trips_complaints_api_contract.md
// VITE_USE_MOCKS=true keeps fake reports in this browser tab. Bookings come from the real backend.
import { get, post } from '../../shared/api/client.js'
import { buildNoShowForm } from './complaintRules.js'

const MOCK = import.meta.env?.VITE_USE_MOCKS === 'true'
const read = (k) => { try { return JSON.parse(sessionStorage.getItem(k) || '[]') } catch { return [] } }
const write = (k, v) => { try { sessionStorage.setItem(k, JSON.stringify(v)) } catch { /* ignore */ } }
const nowIso = () => new Date().toISOString()

export const myBookingsForForms = () => get('/api/bookings/mine')

// -> [{ id, bookingId, kind, details, status, createdAt, outcome }]
export const listComplaints = async () => (MOCK ? read('ridevai.mock.complaints') : get('/api/complaints/mine'))
export async function createComplaint({ bookingId, kind, details }) {
  if (MOCK) { const c = { id: `c${Date.now()}`, bookingId, kind, details, status: 'open', createdAt: nowIso(), outcome: null }; write('ridevai.mock.complaints', [c, ...read('ridevai.mock.complaints')]); return c }
  return post('/api/complaints', { booking_id: bookingId || undefined, kind, details: details.trim() })
}

// -> [{ id, bookingId, myRole: 'reporter'|'accused', status, details, createdAt, canRespond, canAppeal, decision }]
export const listNoShows = async () => (MOCK ? read('ridevai.mock.noshows') : get('/api/no-shows/mine'))
export async function createNoShow(v) {
  if (MOCK) { const n = { id: `n${Date.now()}`, bookingId: v.bookingId, myRole: 'reporter', status: 'reported', details: v.details, createdAt: nowIso(), canRespond: false, canAppeal: false, decision: null }; write('ridevai.mock.noshows', [n, ...read('ridevai.mock.noshows')]); return n }
  return post('/api/no-shows', buildNoShowForm(v))      // multipart: booking_id, details, optional file
}
export const respondNoShow = async (id, text) => (MOCK ? { ok: true } : post(`/api/no-shows/${id}/respond`, { text: text.trim() }))
export const appealNoShow = async (id, text) => (MOCK ? { ok: true } : post(`/api/no-shows/${id}/appeal`, { text: text.trim() }))
