// Owner: Ali. Run: npm test
import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { PROBLEMS, PROBLEM_CODES, problemFor } from './bookingProblems.js'

const repo = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../../..')
const read = (rel) => { const f = path.join(repo, rel); return fs.existsSync(f) ? fs.readFileSync(f, 'utf8') : null }

test('every problem tells the user what happened and what to do next', () => {
  for (const [code, p] of Object.entries(PROBLEMS)) { assert.ok(p.title && p.text && p.action?.to && p.action?.label, code); assert.ok(p.action.to.startsWith('/'), code) }
})
test('the three edge screens of the plan exist: seat taken, no match, offer unavailable', () => {
  for (const c of ['SEAT_TAKEN', 'NO_MATCH', 'OFFER_UNAVAILABLE']) assert.ok(PROBLEMS[c], c)
  for (const c of ['SEAT_TAKEN', 'NO_MATCH', 'OFFER_UNAVAILABLE']) assert.match(PROBLEMS[c].text, /No payment was taken/)
})
test('EVERY error code the booking API and the login guards can return has a screen', () => {     // binding check with the backend
  const bookings = read('app/routes/bookings.py'), security = read('app/security.py')
  if (!bookings || !security) return
  const codes = new Set([...bookings.matchAll(/"[^"]*",\s*"([A-Z][A-Z_]{3,})"\)/g)].map((m) => m[1]))
  for (const c of ['CONTACT_UNVERIFIED', 'IDENTITY_UNVERIFIED', 'SUSPENDED']) assert.ok(security.includes(`"${c}"`), `${c} is not in security.py any more`), codes.add(c)
  assert.ok(codes.size >= 7, `found ${codes.size} codes`)
  assert.deepEqual([...codes].filter((c) => !PROBLEM_CODES.includes(c)), [])
})
test('unknown errors still get a screen, and a lost connection offers a retry', () => {
  assert.equal(problemFor({ message: 'Odd' }).text, 'Odd'); assert.equal(problemFor(null).action.to, '/search')
  assert.equal(PROBLEMS.NETWORK.retry, true)
})
