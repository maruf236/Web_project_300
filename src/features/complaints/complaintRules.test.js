// Owner: Sarwar. Run: npm test
import test from 'node:test'
import assert from 'node:assert/strict'
import { buildNoShowForm, noShowState, reportableBookings, validateComplaint, validateNoShow, validateReply } from './complaintRules.js'

test('complaint needs a kind and a real description', () => {
  assert.deepEqual(validateComplaint({ kind: 'safety', details: 'The rider drove very fast.' }), {})
  assert.ok(validateComplaint({ kind: '', details: 'The rider drove very fast.' }).kind)
  assert.ok(validateComplaint({ kind: 'safety', details: 'bad' }).details)
  assert.ok(validateComplaint({ kind: 'nonsense', details: 'long enough text here' }).kind)
})
test('no-show report needs a booking, details and an acceptable evidence file (FR-047)', () => {
  const ok = { bookingId: 'b1', details: 'Waited 20 minutes at the gate.' }
  assert.deepEqual(validateNoShow(ok), {})
  assert.ok(validateNoShow({ ...ok, bookingId: '' }).bookingId); assert.ok(validateNoShow({ ...ok, details: 'short' }).details)
  assert.ok(validateNoShow({ ...ok, file: { name: 'x.exe', size: 10 } }).file); assert.ok(validateNoShow({ ...ok, file: { name: 'x.pdf', size: 6 * 1024 * 1024 } }).file)
  assert.deepEqual(validateNoShow({ ...ok, file: { name: 'photo.JPG', size: 1000 } }), {})
})
test('only confirmed bookings can be reported (a cancellation is never a no-show, FR-046)', () => {
  assert.deepEqual(reportableBookings([{ id: 1, state: 'confirmed' }, { id: 2, state: 'cancelled' }, { id: 3, state: 'pending' }]).map((b) => b.id), [1])
  assert.deepEqual(reportableBookings(null), [])
})
test('reply and appeal text', () => { assert.ok(validateReply('no')); assert.equal(validateReply('I was there on time.'), null) })
test('no-show states and form data', () => {
  assert.equal(noShowState('confirmed').tone, 'error'); assert.equal(noShowState('what').label, 'What')
  const fd = buildNoShowForm({ bookingId: 'b1', details: ' hello world ', file: new Blob(['x']) })
  assert.equal(fd.get('booking_id'), 'b1'); assert.equal(fd.get('details'), 'hello world'); assert.ok(fd.get('file'))
})
