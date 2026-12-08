// Owner: Sarwar. Run: npm test
import test from 'node:test'
import assert from 'node:assert/strict'
import { isFinal, stateInfo, POLL_MAX } from './paymentStatus.js'

test('final and non-final payment states', () => {
  for (const s of ['confirmed', 'failed', 'refunded']) assert.equal(isFinal(s), true)
  for (const s of ['initiated', undefined, 'checking']) assert.equal(isFinal(s), false)
})
test('state labels and tones', () => {
  assert.deepEqual(stateInfo('confirmed'), { label: 'Paid', tone: 'success' })
  assert.equal(stateInfo('weird_state').label, 'Weird state')
  assert.ok(POLL_MAX > 0)
})
