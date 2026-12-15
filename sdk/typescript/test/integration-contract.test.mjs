import assert from 'node:assert/strict'
import test from 'node:test'
import { readFile } from 'node:fs/promises'
import { IamAuthorizationClient } from '../src/authorization.ts'
import { InMemoryIamSessionStore, mountOidcAuth, loadIamSession } from '../src/express-auth.ts'

test('shared authorization fixtures match Python SDK behavior', async () => {
  const cases = JSON.parse(await readFile(new URL('../../contracts/authorization.json', import.meta.url), 'utf8'))
  const original = globalThis.fetch
  const client = new IamAuthorizationClient('https://iam.test')
  try {
    for (const item of cases) {
      globalThis.fetch = async () => Response.json(item.response)
      const check = () => client.check('token', { tenantId: 'tenant-1', permissionCode: item.code })
      if (item.error) await assert.rejects(check, { statusCode: item.error }, item.name)
      else assert.equal((await check()).allowed, item.allowed, item.name)
    }
  } finally { globalThis.fetch = original }
})

test('model and function grants accept explicit no-scope contract', async () => {
  const original = globalThis.fetch
  try {
    const client = new IamAuthorizationClient('https://iam.test')
    globalThis.fetch = async () => Response.json({ allowed: true, reason: 'model_distribution_grant' })
    assert.equal((await client.requireModel('token', 'tenant', 'model')).allowed, true)
    globalThis.fetch = async () => Response.json({ allowed: true, reason: 'matching_role_grant', data_scope_required: false })
    assert.equal((await client.require('token', { tenantId: 'tenant', permissionCode: 'demo.menu' })).allowed, true)
  } finally { globalThis.fetch = original }
})

test('business batch retains scopes and rejects cross-tenant clauses', async () => {
  const original = globalThis.fetch
  const client = new IamAuthorizationClient('https://iam.test')
  const decision = { allowed: true, reason: 'scope', data_scope: { mode: 'any_of', constraints: [{ kind: 'tenant', tenant_id: 'tenant' }] } }
  try {
    globalThis.fetch = async () => Response.json({ results: { 'demo.read': decision } })
    assert.equal((await client.checkBatch('token', { tenantId: 'tenant', permissionCodes: ['demo.read'] }))['demo.read'].data_scope.mode, 'any_of')
    decision.data_scope.constraints[0].tenant_id = 'other'
    await assert.rejects(() => client.checkBatch('token', { tenantId: 'tenant', permissionCodes: ['demo.read'] }))
  } finally { globalThis.fetch = original }
})

test('resource loader rejects failure and malformed trees', async () => {
  const original = globalThis.fetch
  try {
    const client = new IamAuthorizationClient('https://iam.test')
    globalThis.fetch = async () => Response.json([{ code: 'demo.docs', resource_type: 'menu', children: [] }])
    assert.equal((await client.listMyResources('token', 'demo'))[0].code, 'demo.docs')
    globalThis.fetch = async () => Response.json([{ code: 'demo.docs', resource_type: 'bad' }])
    await assert.rejects(() => client.listMyResources('token', 'demo'))
  } finally { globalThis.fetch = original }
})

test('server session cannot outlive its access token and copies isolate token state', () => {
  const store = new InMemoryIamSessionStore()
  store.put('session:test', { subject: 'u', tenantId: 't', tokens: { accessToken: 'token', expiresAt: Date.now()/1000 - 1 } }, 600)
  const request = { headers: { cookie: 'iam_session=test' } }
  assert.throws(() => loadIamSession(request, store), { status: 401 })
  store.load('session:test').tokens.accessToken = 'mutated'
  assert.equal(store.load('session:test').tokens.accessToken, 'token')
})

test('concurrent session refresh redeems one refresh token once', async () => {
  const store = new InMemoryIamSessionStore()
  const now = Math.floor(Date.now()/1000)
  store.put('session:test', { subject: 'u', tenantId: 't', profile: {}, _sessionExpiresAt: now + 3600,
    tokens: { accessToken: 'old', refreshToken: 'rt', expiresAt: now - 1, idToken: 'id', scopes: [] } }, 3600)
  let calls = 0
  const routes = new Map()
  const manager = mountOidcAuth({ get: (path, handler) => routes.set(path, handler) }, {
    sessionStore: store, refreshSession: true,
    oidcClient: { refresh: async identity => {
      calls++
      await new Promise(resolve => setTimeout(resolve, 10))
      return { ...identity, tokens: { ...identity.tokens, accessToken: 'new', refreshToken: 'rt-new', expiresAt: now + 600 } }
    } },
  })
  const values = await Promise.all(Array.from({ length: 5 }, () => manager.loadIdentity({ headers: { cookie: 'iam_session=test' } })))
  assert.equal(calls, 1)
  assert.equal(values.every(value => value.tokens.accessToken === 'new'), true)
})
