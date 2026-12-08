// Owner: Ali. Run: npm test
import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { FAQ, MATCH_PERCENT, MIN_ROAD_KM, RULES, SEAT_HOLD_MINUTES, STEPS } from './content.js'

const repo = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../../..')
const backend = (rel) => { const f = path.join(repo, rel); return fs.existsSync(f) ? fs.readFileSync(f, 'utf8') : null }
const all = [...STEPS.map((s) => s.text), ...RULES.map((r) => r.text), ...FAQ.map((f) => f.a)].join(' ')

test('the pages state the main rules of the SRS', () => {
  for (const needle of ['bKash', 'BDT 10', 'Cash is not accepted', 'Three confirmed no-shows', 'two months', 'School students', 'never a no-show']) assert.ok(all.includes(needle), needle)
  assert.equal(STEPS.length, 6); assert.ok(FAQ.length >= 5)
})
test('the numbers on the pages match the backend', () => {                       // binding check: the page cannot promise a rule the system does not follow
  const hold = backend('app/services/booking_rules.py'), match = backend('app/services/matching.py'), fare = backend('app/services/fare.py')
  if (!hold || !match || !fare) return
  assert.equal(Number(hold.match(/^HOLD_MINUTES = (\d+)/m)[1]), SEAT_HOLD_MINUTES)
  assert.equal(Number(match.match(/^MATCH_MIN_BPS = (\d+)/m)[1]) / 100, MATCH_PERCENT)
  assert.equal(Number(match.match(/^MIN_ROAD_DISTANCE_M = (\d+)/m)[1]) / 1000, MIN_ROAD_KM)
  assert.equal(Number(fare.match(/^BASE_RATE_BDT_PER_KM = Decimal\("(\d+)"\)/m)[1]), 10)
})
test('the pages never claim what is not built', () => {
  assert.doesNotMatch(all, /encrypt/i)                                           // documents are private, but encryption at rest is not done yet
  assert.doesNotMatch(all, /guarantee/i)
})
