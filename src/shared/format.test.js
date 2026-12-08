// Owner: Sarwar. Run: npm test
import test from 'node:test'
import assert from 'node:assert/strict'
import { formatBdt, formatDateTime, formatMmSs, secondsUntil, titleCase } from './format.js'
import { friendlyError } from './errors.js'

test('BDT formatting', () => { assert.equal(formatBdt(1234.5), 'BDT 1,234.50'); assert.equal(formatBdt(null), 'BDT 0.00') })
test('dates are shown in Bangladesh time (UTC+6)', () => {
  const s = formatDateTime('2026-12-01T02:00:00Z')
  assert.ok(s.includes('08:00') && s.includes('2026'), s)
  assert.equal(formatDateTime('nonsense'), '-')
  assert.equal(formatDateTime(null), '-')
})
test('countdown helpers', () => {
  assert.equal(secondsUntil('2026-01-01T00:10:00Z', Date.parse('2026-01-01T00:00:00Z')), 600)
  assert.equal(secondsUntil('2026-01-01T00:00:00Z', Date.parse('2026-01-01T00:05:00Z')), 0)
  assert.equal(formatMmSs(605), '10:05')
})
test('titleCase', () => assert.equal(titleCase('reverification_required'), 'Reverification required'))
test('friendly errors use the backend code first', () => {
  assert.match(friendlyError({ code: 'SEAT_TAKEN', message: 'x' }), /seat was just taken/i)
  assert.equal(friendlyError({ message: 'Plain message' }), 'Plain message')
  assert.match(friendlyError(null), /went wrong/i)
})
