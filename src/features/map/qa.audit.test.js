// Owner: Ali (A12 responsive and cross-browser QA). Static checks over every screen. They read the source code, so they run without
// a browser. They find the usual causes of broken phones and older browsers; they do NOT replace trying the screens on real devices
// (see docs/ali_week4_qa_checklist.md).
import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const SRC = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..')
const walk = (d) => fs.readdirSync(d, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(path.join(d, e.name)) : [path.join(d, e.name)]))
const rel = (f) => path.relative(SRC, f).replaceAll('\\', '/')
const code = walk(SRC).filter((f) => /\.jsx?$/.test(f) && !/\.test\.js$/.test(f)).map((f) => ({ f: rel(f), text: fs.readFileSync(f, 'utf8') }))
const jsx = code.filter((c) => c.f.endsWith('.jsx'))

test('there is code to check', () => assert.ok(code.length > 80))

test('no fixed pixel width that is wider than a phone (360 px screens)', () => {
  for (const { f, text } of jsx) {
    for (const m of text.matchAll(/\b(?:min-w|w)-\[(\d+)px\]/g)) assert.ok(Number(m[1]) <= 340, `${f}: ${m[0]}`)
    for (const m of text.matchAll(/style=\{\{[^}]*\bwidth:\s*(\d+)\b/g)) assert.ok(Number(m[1]) <= 340, `${f}: inline width ${m[1]}`)
  }
})
test('tables only exist inside the shared table, which scrolls sideways on small screens', () => {
  for (const { f, text } of jsx) if (f !== 'shared/ui/Layout.jsx') assert.doesNotMatch(text, /<table\b/, `${f}: use DataTable`)
  assert.match(jsx.find((c) => c.f === 'shared/ui/Layout.jsx').text, /overflow-x-auto/)
})
test('the page can be zoomed and scales to the device', () => {
  const html = fs.readFileSync(path.resolve(SRC, '../index.html'), 'utf8')
  assert.match(html, /name="viewport" content="width=device-width, initial-scale=1\.0"/); assert.doesNotMatch(html, /user-scalable=no|maximum-scale/)
})
test('nothing depends on hover (touch screens have no hover)', () => {
  for (const { f, text } of jsx) assert.doesNotMatch(text, /onMouse(Enter|Over|Leave|Out)=/, f)
})
test('no feature that older browsers lack', () => {
  const risky = /\.at\(|structuredClone\(|\.findLast\(|Object\.groupBy|Array\.fromAsync|AbortSignal\.timeout|\.toSorted\(|crypto\.randomUUID/
  for (const { f, text } of code) assert.doesNotMatch(text.replace(/\/\/.*$/gm, ''), risky, f)
})
test('the map has an explicit height (a map without one is invisible) and a keyboard alternative', () => {
  const t = jsx.find((c) => c.f === 'features/map/RoutePicker.jsx').text
  assert.match(t, /style=\{\{ height \}\}/); assert.match(t, /keyboard alternative/)
})
test('wide layouts collapse to one column on phones', () => {
  for (const { f, text } of jsx) for (const m of text.matchAll(/className="([^"]*\bgrid\b[^"]*)"/g)) if (/grid-cols-[2-9]/.test(m[1])) assert.match(m[1], /\b(sm|md|lg):grid-cols-|grid-cols-[2-9]\b.*\b(sm|md|lg):/, `${f}: ${m[1]}`)
})
test('the menu collapses on phones', () => {
  const t = jsx.find((c) => c.f === 'shared/layout/AppLayout.jsx').text
  assert.ok(t.includes('md:hidden') && t.includes('aria-expanded'))
})
