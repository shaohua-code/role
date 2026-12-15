<script setup lang="ts">
// 开发者接入复用现有工作台与代码复制组件，预览确认后再写入声明。
import { computed, ref, watch } from 'vue'
import { message, Modal } from 'ant-design-vue'
import { api } from '@/api'
import CodeSample from '@/views/integration-guide/CodeSample.vue'
import AdminEmpty from '@/components/AdminEmpty.vue'

interface ApplicationRef { id: string, name: string, client_id: string, permission_namespace: string, can_manage?: boolean }
interface Integration {
  issuer: string | null
  redirect_uris: string[]
  checks: { key: string, label: string, passed: boolean }[]
  missing_data_scopes: string[]
}
interface Plan {
  fingerprint: string
  changes: { type: string, code: string, action: string }[]
  conflicts: string[]
  can_apply: boolean
  notes: string[]
}
const props = withDefaults(defineProps<{ application: ApplicationRef | null, active?: boolean, apiPrefix?: string }>(), { active: true, apiPrefix: '/admin' })
const emit = defineEmits<{ changed: [] }>()
const integration = ref<Integration | null>(null)
const loading = ref(false)
const busy = ref(false)
const error = ref('')
const manifest = ref('')
const plan = ref<Plan | null>(null)
const endpoint = computed(() => `${props.apiPrefix}/applications/${props.application?.id}`)
const environment = computed(() => [
  `IAM_ISSUER=${integration.value?.issuer || '<IAM 登录地址>'}`,
  `IAM_API_URL=${integration.value?.issuer || '<IAM API 地址>'}`,
  `IAM_APPLICATION_ID=${props.application?.id || ''}`,
  `IAM_CLIENT_ID=${props.application?.client_id || ''}`,
  'IAM_CLIENT_SECRET=<创建或轮换时保存的密钥>',
  `IAM_REDIRECT_URI=${integration.value?.redirect_uris[0] || '<已登记的回调地址>'}`,
  'IAM_COOKIE_SECURE=true',
].join('\n'))
const python = `from fastapi import FastAPI, Depends
from iam_platform import IAM
from iam_fastapi_auth import InMemorySessionStore

app = FastAPI()
iam = IAM.from_env(session_store=InMemorySessionStore())
iam.init_app(app)

@app.get('/documents')
def documents(context=Depends(iam.require('PERMISSION_CODE'))):
    # 将 context.decision.data_scope 应用到查询。
    return {'subject': context.user.subject_id}`

function sample(): void {
  const ns = props.application?.permission_namespace || 'demo'
  manifest.value = JSON.stringify({ version: 1,
    permissions: [{ code: `${ns}.document.read`, resource_type: 'document', scope: 'read', description: '查看文档' }],
    resources: [{ code: `${ns}.documents`, name: '文档', path: '/documents', permission_code: `${ns}.document.read` }],
    role_templates: [{ key: 'reader', name: '文档阅读者', grants: [{ permission: `${ns}.document.read`, data_scope: 'self' }], resources: [`${ns}.documents`] }],
  }, null, 2)
}

let loadVersion = 0
async function load(): Promise<void> {
  const version = ++loadVersion
  if (!props.application || !props.active) return
  const target = endpoint.value
  loading.value = true
  error.value = ''
  try {
    const result = await api<Integration>(`${target}/integration`)
    if (version === loadVersion) integration.value = result
  } catch (err) {
    if (version === loadVersion) error.value = err instanceof Error ? err.message : '读取接入配置失败'
  } finally {
    if (version === loadVersion) loading.value = false
  }
}

async function preview(): Promise<void> {
  const target = endpoint.value
  const source = manifest.value
  busy.value = true
  plan.value = null
  try {
    const body: unknown = JSON.parse(source)
    const result = await api<Plan>(`${target}/manifest/plan`, { method: 'POST', body: JSON.stringify(body) })
    if (target === endpoint.value && source === manifest.value) plan.value = result
  } catch (err) { message.error(err instanceof Error ? err.message : '预览失败') }
  finally { busy.value = false }
}

async function apply(): Promise<void> {
  if (!plan.value?.can_apply) return
  const target = endpoint.value
  busy.value = true
  try {
    await api(`${target}/manifest/apply`, { method: 'POST', body: JSON.stringify({ manifest: JSON.parse(manifest.value), expected_fingerprint: plan.value.fingerprint }) })
    message.success('声明已同步，请在角色中配置成员')
    plan.value = null
    emit('changed')
    await load()
  } catch (err) { message.error(err instanceof Error ? err.message : '同步失败，请重新预览') }
  finally { busy.value = false }
}
function confirmApply(): void {
  Modal.confirm({ title: '同步当前声明？', content: '按已预览的差异新增目录和角色模板，已有角色授权保留。', onOk: apply })
}
watch(manifest, () => { plan.value = null })
watch(() => [props.application?.id, props.active] as const, () => {
  integration.value = null
  plan.value = null
  sample()
  void load()
}, { immediate: true })
</script>

<template>
  <div class="flex flex-col gap-6">
    <div class="flex items-start justify-between gap-4">
      <div>
        <h3 class="m-0 text-base font-semibold text-[var(--color-text-primary)]">接入你的项目</h3>
        <p class="mb-0 mt-2 text-sm text-[var(--color-text-secondary)]">复制配置，登记业务能力，再给测试成员分配角色。</p>
      </div>
      <a-button :loading="loading" @click="load">刷新检查</a-button>
    </div>
    <a-alert v-if="error" type="error" :message="error" show-icon />
    <a-spin v-if="loading" />
    <template v-else-if="integration">
      <div class="grid gap-2 sm:grid-cols-2">
        <div v-for="check in integration.checks" :key="check.key" class="flex items-center gap-2 py-1 text-sm">
          <a-tag :color="check.passed ? 'success' : 'warning'">{{ check.passed ? '已配置' : '待配置' }}</a-tag>
          <span>{{ check.label }}</span>
        </div>
      </div>
      <p v-if="integration.missing_data_scopes.length" class="m-0 break-words text-sm text-[var(--color-text-secondary)]">缺少数据范围的权限 {{ integration.missing_data_scopes.join('、') }}</p>
      <p class="m-0 text-xs text-[var(--color-text-muted)]">这里检查配置完整性，实际登录和数据隔离需在目标项目验收。</p>
      <CodeSample label="服务端环境变量" :text="environment" />
      <a-collapse>
        <a-collapse-panel key="python" header="FastAPI 初始化示例">
          <p class="text-sm text-[var(--color-text-secondary)]">安装 sdk/python[fastapi,oidc]。内存会话适合本地开发，生产使用共享服务端存储。本地 HTTP 开发需设置 IAM_COOKIE_SECURE=false。</p>
          <CodeSample label="app.py" :text="python.replace('PERMISSION_CODE', `${application?.permission_namespace}.document.read`)" />
        </a-collapse-panel>
      </a-collapse>
      <div v-if="application?.can_manage !== false" class="flex flex-col gap-3">
        <h3 class="m-0 text-base font-semibold">权限声明</h3>
        <p class="m-0 text-sm text-[var(--color-text-secondary)]">在项目中保存 iam.json。一次同步权限、菜单与角色模板。已有角色和成员授权保留。</p>
        <a-textarea v-model:value="manifest" :auto-size="{ minRows: 10, maxRows: 24 }" aria-label="应用权限声明 JSON" class="font-mono text-xs" />
        <div class="flex flex-wrap gap-2">
          <a-button :loading="busy" @click="preview">预览变更</a-button>
          <a-button type="primary" :loading="busy" :disabled="!plan?.can_apply" @click="confirmApply">同步声明</a-button>
        </div>
        <template v-if="plan">
          <a-alert v-for="conflict in plan.conflicts" :key="conflict" type="error" :message="conflict" show-icon />
          <div class="max-h-80 overflow-auto rounded-lg border border-[var(--color-border)]">
            <div v-for="change in plan.changes" :key="`${change.type}-${change.code}`" class="flex items-center gap-3 border-b border-[var(--color-border)] px-3 py-2 text-sm last:border-b-0">
              <a-tag :color="change.action === 'create' ? 'processing' : 'default'">{{ change.action === 'create' ? '新增' : '保留' }}</a-tag>
              <code class="min-w-0 break-all">{{ change.code }}</code>
            </div>
          </div>
          <p v-for="note in plan.notes" :key="note" class="m-0 text-xs text-[var(--color-text-muted)]">{{ note }}</p>
        </template>
      </div>
    </template>
    <AdminEmpty v-else-if="!error" description="选择应用后查看接入配置" />
  </div>
</template>
