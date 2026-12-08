// Owner: Sarwar. Run: npm test
import test from 'node:test'
import assert from 'node:assert/strict'
import { api, ApiError, configureApi } from './client.js'

const reply = (status, body) => async () => ({ ok: status < 400, status, text: async () => (body === undefined ? '' : JSON.stringify(body)) })

test('adds the Bearer token and parses JSON', async () => {
  let seen
  globalThis.fetch = async (url, opts) => { seen = { url, opts }; return reply(200, { ok: true })() }
  configureApi({ getToken: () => 'abc123' })
  const data = await api('/api/auth/me')
  assert.deepEqual(data, { ok: true })
  assert.equal(seen.opts.headers.Authorization, 'Bearer abc123')
})

test('turns backend errors into ApiError with code and details', async () => {
  globalThis.fetch = reply(400, { error: 'Validation failed', details: [{ path: 'phone', message: 'bad' }] })
  configureApi({ getToken: () => null })
  await assert.rejects(() => api('/x'), (e) => e instanceof ApiError && e.status === 400 && e.details[0].path === 'phone')
})

test('401 with a token triggers logout, 401 without a token does not', async () => {
  let calls = 0
  globalThis.fetch = reply(401, { error: 'Login required' })
  configureApi({ getToken: () => 'tok', onUnauthorized: () => calls++ })
  await assert.rejects(() => api('/x'))
  assert.equal(calls, 1)
  configureApi({ getToken: () => null, onUnauthorized: () => calls++ })
  await assert.rejects(() => api('/x'))
  assert.equal(calls, 1)
})

test('network failure gives a friendly ApiError', async () => {
  globalThis.fetch = async () => { throw new TypeError('fetch failed') }
  configureApi({ getToken: () => null })
  await assert.rejects(() => api('/x'), (e) => e.code === 'NETWORK' && e.status === 0)
})

test('sends a JSON body with the right header', async () => {
  let seen
  globalThis.fetch = async (u, o) => { seen = o; return reply(200, {})() }
  configureApi({ getToken: () => null })
  await api('/x', { method: 'POST', body: { a: 1 } })
  assert.equal(seen.headers['Content-Type'], 'application/json')
  assert.equal(seen.body, '{"a":1}')
})

import { apiBlob } from './client.js'

test('file uploads are sent as FormData without a JSON content type', async () => {
  let seen
  globalThis.fetch = async (u, o) => { seen = o; return reply(201, {})() }
  configureApi({ getToken: () => 't' })
  const fd = new FormData(); fd.append('doc_type', 'nid')
  await api('/x', { method: 'POST', body: fd })
  assert.ok(seen.body instanceof FormData)
  assert.equal(seen.headers['Content-Type'], undefined)
})

test('apiBlob downloads a protected file with the token', async () => {
  let seen
  globalThis.fetch = async (u, o) => { seen = { u, o }; return { ok: true, status: 200, blob: async () => new Blob(['pdf']) } }
  configureApi({ getToken: () => 'tok' })
  const b = await apiBlob('/api/verification/documents/1/file')
  assert.equal(b.size, 3); assert.equal(seen.o.headers.Authorization, 'Bearer tok')
})

test('apiBlob turns an error reply into ApiError', async () => {
  globalThis.fetch = async () => ({ ok: false, status: 404, text: async () => JSON.stringify({ error: 'Document not found' }) })
  configureApi({ getToken: () => 'tok' })
  await assert.rejects(() => apiBlob('/x'), (e) => e instanceof ApiError && e.status === 404)
})

test('a 403 SUSPENDED reply calls the suspended handler', async () => {
  let n = 0
  globalThis.fetch = reply(403, { error: 'Account suspended', code: 'SUSPENDED' })
  configureApi({ getToken: () => 'tok', onSuspended: () => n++ })
  await assert.rejects(() => api('/x'))
  assert.equal(n, 1)
})
