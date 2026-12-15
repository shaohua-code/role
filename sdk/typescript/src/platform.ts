/** 连接已有 OIDC、会话路由与判权适配器的 Node.js 入口。 */
import { IamAuthorizationClient } from './authorization.js'
import { createIamExpress } from './express.js'
import { mountOidcAuth } from './express-auth.js'
import { IamOIDCClient } from './oidc.js'
import type { IAMAuthApp, IAMAuthSessionStore, OidcRouteOptions } from './express-auth.js'
import type { IAMSessionContext } from './express.js'
import type { IamOIDCOptions } from './oidc.js'

export function createIAM(options: {
  oidc: IamOIDCOptions
  apiUrl: string
  applicationId?: string
  sessionStore: IAMAuthSessionStore
  permissionMap?: Record<string, string>
  routeOptions?: OidcRouteOptions
  localUserIdResolver?: (user: IAMSessionContext) => string | Promise<string>
}) {
  const oidc = new IamOIDCClient(options.oidc)
  const client = new IamAuthorizationClient(options.apiUrl, options.applicationId)
  let sessions: ReturnType<typeof mountOidcAuth> | undefined
  const loadSession = async (req: Parameters<NonNullable<typeof sessions>['loadIdentity']>[0]) => {
    const identity = await sessions?.loadIdentity(req)
    const tokens = identity?.tokens as { accessToken?: string } | undefined
    if (!identity || !tokens?.accessToken) throw Object.assign(new Error('No active session'), { statusCode: 401, status: 401 })
    return { accessToken: tokens.accessToken, tenantId: String(identity.tenantId), iamSubject: String(identity.subject) }
  }
  const adapter = createIamExpress({ client, loadSession, permissionMap: options.permissionMap, localUserIdResolver: options.localUserIdResolver })
  return {
    client, oidc, loadSession, ...adapter,
    initApp(app: IAMAuthApp) {
      if (sessions) throw new Error('IAM has already been initialized')
      const routeOptions = { cookieSecure: true, scopes: ['openid', 'profile', 'email', 'offline_access'], ...options.routeOptions }
      sessions = mountOidcAuth(app, { oidcClient: oidc, sessionStore: options.sessionStore, routeOptions, refreshSession: routeOptions.scopes.includes('offline_access') })
      app.get('/auth/resources', async (req, res) => {
        res.setHeader?.('Cache-Control', 'no-store')
        try {
          const user = await loadSession(req)
          res.status(200).json(await client.listMyResources(user.accessToken, options.oidc.clientId))
        } catch (error) {
          const status = (error as { statusCode?: number }).statusCode ?? 503
          res.status(status).json({ detail: status === 401 ? 'No active session' : 'IAM resources unavailable' })
        }
      })
    },
  }
}
