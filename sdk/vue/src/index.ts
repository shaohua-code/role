/** Vue 项目通过自己的 BFF 加载身份与授权资源，不接收 IAM Bearer 令牌。 */
import { computed, inject, readonly, ref, watchEffect } from 'vue'
import type { App, Directive, InjectionKey } from 'vue'

export interface IAMResource {
  code: string
  name: string
  resource_type: 'menu' | 'button' | 'data_rule'
  path?: string | null
  extra?: { permission_code?: string }
  children?: IAMResource[]
}
export interface IAMUser { subject: string, tenant_id?: string, tenantId?: string, profile?: Record<string, unknown> }
export interface IAMOptions { baseURL?: string, fetcher?: typeof fetch }
export type IAMClient = ReturnType<typeof createIAM>
const IAM_KEY: InjectionKey<IAMClient> = Symbol('iam')

function validateTree(value: unknown, depth = 0): asserts value is IAMResource[] {
  if (!Array.isArray(value) || depth > 64) throw new Error('Invalid IAM resources')
  for (const node of value) {
    if (!node || typeof node.code !== 'string' || !['menu', 'button', 'data_rule'].includes(node.resource_type)) throw new Error('Invalid IAM resource')
    validateTree(node.children ?? [], depth + 1)
  }
}

export function createIAM(options: IAMOptions = {}) {
  const base = (options.baseURL ?? '/auth').replace(/\/$/, '')
  if (!base.startsWith('/') || base.startsWith('//')) throw new Error('Use a same-origin BFF path')
  const user = ref<IAMUser | null>(null)
  const resources = ref<IAMResource[]>([])
  const status = ref<'idle' | 'loading' | 'ready' | 'error'>('idle')
  const error = ref<string | null>(null)
  let version = 0
  const codes = computed(() => {
    const result = new Set<string>()
    const collect = (nodes: IAMResource[]) => nodes.forEach(node => {
      result.add(node.code)
      if (node.extra?.permission_code) result.add(node.extra.permission_code)
      collect(node.children ?? [])
    })
    collect(resources.value)
    return result
  })
  const can = (code: string) => status.value === 'ready' && codes.value.has(code)
  const stops = new WeakMap<HTMLElement, () => void>()
  const originalDisplay = new WeakMap<HTMLElement, string>()
  const bind = (element: HTMLElement, value: string) => {
    stops.get(element)?.()
    if (!originalDisplay.has(element)) originalDisplay.set(element, element.style.display)
    stops.set(element, watchEffect(() => {
      element.hidden = !can(value)
      element.style.display = can(value) ? originalDisplay.get(element)! : 'none'
    }))
  }
  const permission: Directive<HTMLElement, string> = {
    beforeMount: (el, binding) => bind(el, binding.value),
    updated: (el, binding) => { if (binding.value !== binding.oldValue) bind(el, binding.value) },
    unmounted: el => stops.get(el)?.(),
  }
  const client = {
    user: readonly(user), resources: readonly(resources), status: readonly(status), error: readonly(error), can,
    async load() {
      const current = ++version
      status.value = 'loading'
      resources.value = []
      user.value = null
      error.value = null
      const controller = new AbortController()
      const timer = setTimeout(() => controller.abort(), 5000)
      const fetcher = options.fetcher ?? fetch
      try {
        const [identity, grants] = await Promise.all(['me', 'resources'].map(async path => {
          const response = await fetcher(`${base}/${path}`, { credentials: 'same-origin', cache: 'no-store', signal: controller.signal })
          if (!response.ok) throw new Error(response.status === 401 ? '请重新登录' : '权限读取失败')
          return response.json() as Promise<unknown>
        }))
        if (!identity || typeof identity !== 'object' || typeof (identity as IAMUser).subject !== 'string') throw new Error('Invalid IAM identity')
        validateTree(grants)
        if (current !== version) return
        user.value = identity as IAMUser
        resources.value = grants
        status.value = 'ready'
      } catch (err) {
        if (current !== version) return
        status.value = 'error'
        error.value = err instanceof Error ? err.message : '权限读取失败'
      } finally { clearTimeout(timer) }
    },
    login() { window.location.assign(`${base}/login`) },
    logout() {
      version++
      resources.value = []
      user.value = null
      status.value = 'idle'
      window.location.assign(`${base}/logout`)
    },
    install(app: App) { app.provide(IAM_KEY, client); app.directive('permission', permission) },
    /** 可直接传给 router.beforeEach，route.meta.permission 使用资源码或关联业务码。 */
    async guard(to: { meta: { permission?: unknown } }) {
      if (!to.meta.permission) return true
      if (status.value !== 'ready') await client.load()
      return typeof to.meta.permission === 'string' && can(to.meta.permission)
    },
  }
  return client
}

export function useIAM(): IAMClient {
  const iam = inject(IAM_KEY)
  if (!iam) throw new Error('Install createIAM before calling useIAM')
  return iam
}
