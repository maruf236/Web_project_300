// Owner: Ali. Run: npm test
import test from 'node:test'
import assert from 'node:assert/strict'
import { KEY_RE, bookingState, canCancel, canPay, cancelWarning, newIdempotencyKey, validateCancel } from './bookingRules.js'

const now = Date.parse('2026-12-01T10:00:00Z')
const pending = (over = {}) => ({ myRole: 'student', state: 'pending', hold_expires_at: '2026-12-01T10:05:00Z', ...over })

test('a student can pay only while the hold is running', () => {
  assert.equal(canPay(pending(), now), true)
  assert.equal(canPay(pending({ hold_expires_at: '2026-12-01T09:59:00Z' }), now), false)
  assert.equal(canPay(pending({ state: 'confirmed' }), now), false)
  assert.equal(canPay(pending({ myRole: 'provider' }), now), false)
  assert.equal(canPay(pending({ hold_expires_at: null }), now), false)
})
test('only pending and confirmed bookings can be cancelled', () => {
  for (const s of ['pending', 'confirmed']) assert.equal(canCancel({ state: s }), true)
  for (const s of ['cancelled', 'completed']) assert.equal(canCancel({ state: s }), false)
})
test('cancel needs a reason of 3 to 500 characters (FR-044)', () => {
  assert.ok(validateCancel('')); assert.ok(validateCancel(' a ')); assert.ok(validateCancel('x'.repeat(501)))
  assert.equal(validateCancel('Class cancelled'), null)
})
test('a provider is warned that the whole offer is withdrawn', () => {
  assert.match(cancelWarning('provider'), /withdraw your whole offer/i); assert.match(cancelWarning('student'), /seat will become available/i)
})
test('the idempotency key fits the backend rule and is different each time', () => {
  const a = newIdempotencyKey(), b = newIdempotencyKey()
  assert.match(a, KEY_RE); assert.notEqual(a, b)
})
test('state labels', () => { assert.equal(bookingState('pending').label, 'Waiting for payment'); assert.equal(bookingState('weird').label, 'weird') })

import { canStartRide } from './bookingRules.js'
test('only a confirmed booking can be started', () => {
  assert.equal(canStartRide({ state: 'confirmed' }), true)
  for (const s of ['pending', 'cancelled', 'completed']) assert.equal(canStartRide({ state: s }), false)
})
