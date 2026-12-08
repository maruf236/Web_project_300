// Owner: Sarwar. Run: npm test
import test from 'node:test'
import assert from 'node:assert/strict'
import { MAX_QUEUE, canStart, enqueue, formatElapsed, isPermanentError, loadQueue, pointFromPosition, queueKey, saveQueue, shouldSample, tripState } from './tripRules.js'

const mem = () => { const m = new Map(); return { getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, v), removeItem: (k) => m.delete(k), size: () => m.size } }
const pt = (t) => ({ lon: 90.4, lat: 23.7, recorded_at: new Date(t).toISOString() })

test('only a confirmed booking can start a trip', () => { assert.equal(canStart({ state: 'confirmed' }), true); assert.equal(canStart({ state: 'pending' }), false); assert.equal(canStart(null), false) })
test('location is sampled every 15 seconds', () => {
  assert.equal(shouldSample(null, 1000), true); assert.equal(shouldSample(0, 14999), false); assert.equal(shouldSample(0, 15000), true)
})
test('a position becomes a point stamped with the GPS time', () => {
  const p = pointFromPosition({ coords: { longitude: 90.4, latitude: 23.7 }, timestamp: Date.parse('2026-12-01T08:00:00Z') })
  assert.deepEqual(p, { lon: 90.4, lat: 23.7, recorded_at: '2026-12-01T08:00:00.000Z' })
})
test('the queue ignores duplicate points (FR-039) and is capped', () => {
  let q = enqueue([], pt(1000)); q = enqueue(q, pt(1000)); assert.equal(q.length, 1)
  let big = []; for (let i = 0; i < MAX_QUEUE + 20; i++) big = enqueue(big, pt(i * 1000))
  assert.equal(big.length, MAX_QUEUE); assert.equal(big[big.length - 1].recorded_at, pt((MAX_QUEUE + 19) * 1000).recorded_at)
})
test('unsent points survive a reload through storage and are removed when empty', () => {
  const s = mem(); saveQueue(s, 't1', [pt(1000), pt(2000)])
  assert.equal(loadQueue(s, 't1').length, 2); assert.equal(loadQueue(s, 'other').length, 0)
  saveQueue(s, 't1', []); assert.equal(s.size(), 0); assert.equal(s.getItem(queueKey('t1')), null)
  s.setItem(queueKey('bad'), 'not json'); assert.deepEqual(loadQueue(s, 'bad'), [])
})
test('network errors are retried, rejected points are dropped', () => {
  assert.equal(isPermanentError({ status: 0 }), false); assert.equal(isPermanentError({ status: 500 }), false); assert.equal(isPermanentError({ status: 429 }), false)
  assert.equal(isPermanentError({ status: 400 }), true); assert.equal(isPermanentError({ status: 404 }), true)
})
test('elapsed time and state labels', () => {
  assert.equal(formatElapsed(3723000), '01:02:03'); assert.equal(formatElapsed(-5), '00:00:00')
  assert.equal(tripState('review_required').label, 'Review required'); assert.equal(tripState('xyz').label, 'Xyz')
})
