// Owner: Tamim. Run: npm test
import test from 'node:test'
import assert from 'node:assert/strict'
import { nextStep, progressPercent, verificationSteps } from './progress.js'

const base = { emailVerified: false, phoneVerified: false, identityStatus: 'pending' }
test('a new account is 0% and the next step is email', () => {
  assert.equal(progressPercent(verificationSteps(base)), 0)
  assert.equal(nextStep(base).key, 'email')
})
test('progress grows with each step', () => {
  assert.equal(progressPercent(verificationSteps({ ...base, emailVerified: true })), 33)
  assert.equal(nextStep({ ...base, emailVerified: true }).key, 'phone')
  assert.equal(progressPercent(verificationSteps({ emailVerified: true, phoneVerified: true, identityStatus: 'verified' })), 100)
  assert.equal(nextStep({ emailVerified: true, phoneVerified: true, identityStatus: 'verified' }), null)
})
test('only the verified status counts as identity done', () => {
  for (const s of ['pending', 'rejected', 'reverification_required', 'suspended']) assert.equal(verificationSteps({ ...base, identityStatus: s })[2].done, false)
})
test('missing user does not crash', () => assert.equal(progressPercent(verificationSteps(undefined)), 0))
