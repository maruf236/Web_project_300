// Owner: Tamim. Run: npm test
import test from 'node:test'
import assert from 'node:assert/strict'
import { MAX_FILE_BYTES, buildUploadForm, canReview, docLabel, expiryMode, isoDate, validateReview, validateUpload } from './docRules.js'

const file = (name, size = 1000, type = 'application/pdf') => ({ name, size, type })
const today = new Date('2026-12-01T10:00:00')

test('expiry rules follow FR-010: licence and registration need a date', () => {
  assert.equal(expiryMode('licence'), 'required'); assert.equal(expiryMode('bike_reg'), 'required')
  assert.equal(expiryMode('enrolment'), 'optional'); assert.equal(expiryMode('nid'), 'none')
})
test('upload accepts a good PDF or image', () => {
  assert.equal(validateUpload({ file: file('nid.pdf'), docType: 'nid' }, today), null)
  assert.equal(validateUpload({ file: file('a.JPG', 10, 'image/jpeg'), docType: 'nid' }, today), null)
})
test('upload rejects missing, empty, big and wrong files', () => {
  assert.ok(validateUpload({ file: null, docType: 'nid' }, today))
  assert.ok(validateUpload({ file: file('a.pdf', 0), docType: 'nid' }, today))
  assert.ok(validateUpload({ file: file('a.pdf', MAX_FILE_BYTES + 1), docType: 'nid' }, today))
  assert.ok(validateUpload({ file: file('a.exe', 10, 'application/x-msdownload'), docType: 'nid' }, today))
  assert.ok(validateUpload({ file: file('a.pdf', 10, 'text/html'), docType: 'nid' }, today))
})
test('licence needs a future expiry date', () => {
  const f = file('licence.pdf')
  assert.ok(validateUpload({ file: f, docType: 'licence' }, today))
  assert.ok(validateUpload({ file: f, docType: 'licence', expiresOn: '2026-12-01' }, today))      // today is already expired (backend rule)
  assert.ok(validateUpload({ file: f, docType: 'licence', expiresOn: 'soon' }, today))
  assert.equal(validateUpload({ file: f, docType: 'licence', expiresOn: '2027-12-01' }, today), null)
})
test('review: a rejection needs a reason', () => {
  assert.equal(validateReview({ decision: 'verified', reason: '' }), null)
  assert.ok(validateReview({ decision: 'rejected', reason: ' ' }))
  assert.equal(validateReview({ decision: 'rejected', reason: 'Blurry photo' }), null)
  assert.ok(validateReview({ decision: 'maybe' }))
})
test('only officers and admins see the review menu', () => {
  assert.equal(canReview({ staffRole: 'verification_officer' }), true); assert.equal(canReview({ staffRole: 'admin' }), true)
  assert.equal(canReview({ staffRole: 'none' }), false); assert.equal(canReview(null), false)
})
test('form data matches POST /api/verification/documents', () => {
  const fd = buildUploadForm({ file: new Blob(['x']), docType: 'licence', expiresOn: '2027-01-01' })
  assert.equal(fd.get('doc_type'), 'licence'); assert.equal(fd.get('expires_on'), '2027-01-01'); assert.ok(fd.get('file'))
  assert.equal(buildUploadForm({ file: new Blob(['x']), docType: 'nid' }).get('expires_on'), null)
  assert.equal(isoDate(new Date('2026-03-05T12:00:00')), '2026-03-05'); assert.equal(docLabel('bike_reg'), 'Motorcycle registration (blue book)')
})
