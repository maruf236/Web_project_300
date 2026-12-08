// Owner: Sarwar. The payments backend (bKash) is not built yet. Contract: docs/payments_api_contract.md
// Set VITE_USE_MOCKS=true in .env to try the whole flow with fake data.
import { get, post } from '../../shared/api/client.js'

export const isMock = import.meta.env?.VITE_USE_MOCKS === 'true'
const later = (ms) => new Date(Date.now() + ms).toISOString()

const mockBooking = (id) => ({ id, state: 'pending', fare_bdt: '40.00', origin_name: 'Dhanmondi', destination_name: 'Uttara',
  departure_at: later(86400000), hold_expires_at: later(600000), myRole: 'student', otherParty: 'Rahim' })

export const getBooking = async (id) => (isMock ? mockBooking(id) : get(`/api/bookings/${id}`))

// returns { attemptKey, bkashURL }: the browser then goes to bKash to pay
export const createPayment = async (bookingId) =>
  isMock ? { attemptKey: `mock-${bookingId}`, bkashURL: `/payment/result?bookingId=${bookingId}` }
         : post('/api/payments/bkash/create', { booking_id: bookingId })

// returns { state: initiated | confirmed | failed | refunded, amountBdt }. Only this server answer counts as proof of payment.
export const getPaymentStatus = async (bookingId) =>
  isMock ? { state: 'confirmed', amountBdt: '40.00' } : get(`/api/payments/status?booking_id=${encodeURIComponent(bookingId)}`)

export const listPayments = async () =>
  isMock ? [{ id: 'p1', bookingId: 'b1', amountBdt: '40.00', currency: 'BDT', state: 'confirmed', createdAt: later(-86400000), origin: 'Dhanmondi', destination: 'Uttara', gatewayPaymentId: 'MOCK123' }]
         : get('/api/payments/mine')
