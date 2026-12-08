// Owner: Ali. Run: npm test
import test from 'node:test'
import assert from 'node:assert/strict'
import { initialService, serviceLabel } from './serviceState.js'

test('only an approved rider has a Service state', () => {
  assert.equal(initialService({ riderStatus: 'verified', serviceOn: true }), true)
  assert.equal(initialService({ riderStatus: 'verified', serviceOn: false }), false)
  for (const s of ['not_started', 'pending', 'rejected', 'reverification_required', undefined]) assert.equal(initialService({ riderStatus: s, serviceOn: true }), null, String(s))
  assert.equal(initialService(null), null)
})
test('labels', () => {
  assert.match(serviceLabel(true), /^ON/); assert.match(serviceLabel(false), /^OFF/); assert.match(serviceLabel(null), /rider approval/)
})
