// Owner: Tamim. Run: npm test
import test from 'node:test'
import assert from 'node:assert/strict'
import { EVIDENCE, PROVIDER_EVIDENCE, VERIFICATION_STATUS, evidenceFor, statusInfo } from './statusInfo.js'

test('all 5 statuses from FR-009 are described', () => {
  assert.deepEqual(Object.keys(VERIFICATION_STATUS).sort(), ['pending', 'rejected', 'reverification_required', 'suspended', 'verified'])
  assert.equal(statusInfo('verified').tone, 'success')
  assert.equal(statusInfo('mystery').label, 'Mystery')
})
test('student evidence needs NID, student ID, institutional email and enrolment (FR-003)', () => {
  assert.equal(evidenceFor('student').length, 4)
  assert.ok(EVIDENCE.student.some((e) => /Student ID/i.test(e)) && EVIDENCE.student.some((e) => /enrolment/i.test(e)))
})
test('professional evidence and provider documents (FR-005, FR-007)', () => {
  assert.equal(evidenceFor('professional').length, 4)
  assert.ok(PROVIDER_EVIDENCE.some((e) => /licence/i.test(e)) && PROVIDER_EVIDENCE.some((e) => /registration/i.test(e)))
  assert.deepEqual(evidenceFor('unknown'), [])
})
