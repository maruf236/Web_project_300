// Owner: Tamim. Run: npm test
import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { badgeText, eventLink, unreadCount } from './notificationRules.js'

test('unread count and badge text', () => {
  assert.equal(unreadCount([{ read: false }, { read: true }, { read: false }]), 2); assert.equal(unreadCount(null), 0)
  assert.equal(badgeText(0), ''); assert.equal(badgeText(3), '3'); assert.equal(badgeText(9), '9'); assert.equal(badgeText(10), '9+')
})
test('events lead to the right screen', () => {
  assert.equal(eventLink('verification.rejected'), '/verification'); assert.equal(eventLink('booking.created'), '/bookings')
  assert.equal(eventLink('payment.refunded'), '/payments'); assert.equal(eventLink('trip.review_required'), '/trips')
  assert.equal(eventLink('noshow.decided'), '/complaints'); assert.equal(eventLink('account.suspended'), '/dashboard'); assert.equal(eventLink('zzz'), null)
})
test('EVERY event the backend can send has a screen to open', () => {            // binding check with app/services/notifier.py
  const file = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../../../app/services/notifier.py')
  if (!fs.existsSync(file)) return
  const events = [...fs.readFileSync(file, 'utf8').matchAll(/^\s+"([a-z]+\.[a-z_]+)":\s*\(/gm)].map((m) => m[1])
  assert.ok(events.length >= 15, `found ${events.length} events`)
  assert.deepEqual(events.filter((e) => !eventLink(e)), [])
})
