import assert from 'node:assert/strict'
import test from 'node:test'
import { createIAM } from '../dist/index.js'

const identity = { subject: 'user-1', tenant_id: 'tenant-1' }
const tree = [{ code: 'demo.docs', name: '文档', resource_type: 'menu', extra: { permission_code: 'demo.document.read' }, children: [] }]

test('permissions stay hidden until identity and resources both load', async () => {
  const requests = []
  const iam = createIAM({ fetcher: async (url, options) => {
    requests.push([url, options])
    return Response.json(url.endsWith('/me') ? identity : tree)
  } })
  assert.equal(iam.can('demo.document.read'), false)
  await iam.load()
  assert.equal(iam.can('demo.document.read'), true)
  assert.equal(iam.user.value.subject, 'user-1')
  assert.equal(await iam.guard({ meta: { permission: 'other.code' } }), false)
  assert.equal(requests[0][1].credentials, 'same-origin')
})

test('empty grants, network failures and malformed resource types deny controls', async () => {
  for (const result of [[], [{ code: 'evil', resource_type: 'unknown' }], null]) {
    const iam = createIAM({ fetcher: async url => Response.json(url.endsWith('/me') ? identity : result) })
    await iam.load()
    assert.equal(iam.can('demo.document.read'), false)
  }
  const iam = createIAM({ fetcher: async () => { throw new Error('offline') } })
  await iam.load()
  assert.equal(iam.status.value, 'error')
  assert.equal(iam.user.value, null)
})

test('failed reload removes previously visible grants', async () => {
  let fail = false
  const iam = createIAM({ fetcher: async url => fail ? new Response('', { status: 503 }) : Response.json(url.endsWith('/me') ? identity : tree) })
  await iam.load()
  assert.equal(iam.can('demo.docs'), true)
  fail = true
  await iam.load()
  assert.equal(iam.can('demo.docs'), false)
})

test('browser configuration requires the same-origin BFF', () => {
  assert.throws(() => createIAM({ baseURL: '//iam.example/auth' }))
  assert.throws(() => createIAM({ baseURL: 'https://iam.example/auth' }))
})
