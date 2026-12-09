// Owner: Tamim (T13 accessibility pass). Static checks for the most common accessibility mistakes (WCAG 2.1 AA, NFR-007).
// It reads the source code, so it runs without a browser. It does NOT replace testing with a screen reader and the keyboard.
import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const SRC = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..')      // frontend/src
const walk = (d) => fs.readdirSync(d, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(path.join(d, e.name)) : [path.join(d, e.name)]))
const files = walk(SRC).filter((f) => f.endsWith('.jsx')).map((f) => ({ f: path.relative(SRC, f).replaceAll('\\', '/'), text: fs.readFileSync(f, 'utf8') }))
const mask = (s) => s.replaceAll('=>', '=_').replace(/ [<>]=? /g, ' _ ')              // so `a > b` inside an attribute is not mistaken for the end of a tag
const tagsOf = (text, name) => [...mask(text).matchAll(new RegExp(`<${name}\\b[^>]*>`, 'gs'))]

test('there are screens to check', () => assert.ok(files.length > 40))

test('every image has alt text', () => {
  for (const { f, text } of files) for (const m of tagsOf(text, 'img')) assert.match(m[0], /\balt=/, `${f}: <img> without alt`)
})
test('clickable div or span elements are not used (use a button or a link)', () => {
  for (const { f, text } of files) {
    if (f === 'shared/ui/Layout.jsx') continue                                          // the dark backdrop behind a dialog closes it on click; Escape also works
    for (const name of ['div', 'span']) for (const m of tagsOf(text, name)) assert.doesNotMatch(m[0], /onClick=/, `${f}: <${name}> with onClick`)
  }
})
test('every form field has a label (an id for the label, an aria-label, or it sits inside a label)', () => {
  for (const { f, text } of files) {
    if (f === 'shared/ui/Fields.jsx') continue                                          // the shared fields add the labels themselves
    for (const name of ['input', 'textarea', 'select']) {
      const masked = mask(text)
      for (const m of masked.matchAll(new RegExp(`<${name}\\b[^>]*>`, 'gs'))) {
        const before = masked.slice(Math.max(0, m.index - 220), m.index)
        assert.ok(/\bid=|aria-label=/.test(m[0]) || /<label\b[^>]*>(?:(?!<\/label>).)*$/s.test(before), `${f}: <${name}> without a label`)
      }
    }
  }
})
test('external links open safely', () => {
  for (const { f, text } of files) for (const m of tagsOf(text, 'a')) if (/target="_blank"/.test(m[0])) assert.match(m[0], /rel="noopener/, `${f}: target=_blank without rel`)
})
test('the page shell has the landmarks and a skip link', () => {
  const layout = files.find((x) => x.f === 'shared/layout/AppLayout.jsx').text
  for (const needle of ['<main', 'aria-label="Main"', 'href="#main"', '<header', '<footer']) assert.ok(layout.includes(needle), `AppLayout is missing ${needle}`)
  const html = fs.readFileSync(path.resolve(SRC, '../index.html'), 'utf8')
  assert.match(html, /<html lang="en"/); assert.match(html, /name="viewport"/)
})
test('error messages are announced to screen readers', () => {
  const fields = files.find((x) => x.f === 'shared/ui/Fields.jsx').text
  assert.ok(fields.includes('role="alert"') && fields.includes('aria-invalid') && fields.includes('aria-describedby'))
  assert.ok(files.find((x) => x.f === 'shared/ui/Feedback.jsx').text.includes('aria-live'))
})
test('after a failed validation the keyboard focus moves to the first wrong field (register and login)', () => {
  for (const page of ['features/auth/RegisterPage.jsx', 'features/auth/LoginPage.jsx']) assert.ok(files.find((x) => x.f === page).text.includes('focusFirstInvalid('), page)
})
