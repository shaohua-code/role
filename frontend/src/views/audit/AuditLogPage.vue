<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
type DayjsLike = { isValid: () => boolean; toISOString: () => string }
import { api } from '@/api'
import { ADMIN_API_PREFIX } from '@/api/capabilities'
import AdminListPage from '@/components/AdminListPage.vue'
import AdminFilterPanel from '@/components/AdminFilterPanel.vue'
import AdminFilterField from '@/components/AdminFilterField.vue'
import AdminMonoValue from '@/components/AdminMonoValue.vue'
import {
  AUDIT_ACTION_LABELS, AUDIT_TARGET_TYPE_LABELS,
  formatAuditAction, formatAuditOutcome, formatAuditTargetType,
} from '@/utils/auditLabels'
import { DownOutlined, FilterOutlined, UpOutlined } from '@/plugins/icons'

interface AuditEvent {
  id: string
  actor_user_id: string | null
  actor_display_name?: string | null
  actor_email?: string | null
  tenant_id: string | null
  action: string
  target_type: string
  target_id: string | null
  outcome: string
  source_ip: string | null
  details: unknown
  created_at: string
}

interface AuditSearchResult {
  items: AuditEvent[]
  limit: number
  offset: number
  total: number
  has_more: boolean
}

// 人性化筛选①：操作者候选（menu.audit 同码的 actor-options 端点，支持名字/邮箱/UUID 粘贴兜底）。
interface ActorOption { id: string; display_name: string; email: string }

interface AuditFilters {
  action: string | undefined
  outcome: string | undefined
  target_type: string | undefined
  target_id: string
  actor_user_id: string | undefined
  tenant_id: string
}

const props = defineProps<{ active: boolean }>()
// Wave 3 审计拆 Tab：登录与认证（auth.* 前缀）与管理操作分开浏览，服务端 action_prefix 过滤保证分页计数真实。
const auditTab = ref<'actions' | 'auth'>('actions')
const events = ref<AuditEvent[]>([])
const filters = ref<AuditFilters>({
  action: undefined, outcome: undefined, target_type: undefined, target_id: '',
  actor_user_id: undefined, tenant_id: '',
})
const startAt = ref<DayjsLike | null>(null)
const endAt = ref<DayjsLike | null>(null)
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const loading = ref(false)
const errorText = ref('')
const selectedEvent = ref<AuditEvent | null>(null)
const detailsOpen = ref(false)
let requestSequence = 0

// ── 人性化筛选②：操作编码按 Tab 分组下拉（中文 + 编码可搜索），替代手记编码 ──
const actionOptionGroups = computed(() => {
  const entries = Object.entries(AUDIT_ACTION_LABELS)
    .map(([value, label]) => ({ value, label: `${label} ${value}` }))
  const isAuth = (code: string): boolean => code.startsWith('auth.') || code.startsWith('oidc.')
  return auditTab.value === 'auth'
    ? [{ label: '登录与认证', options: entries.filter(item => isAuth(item.value)) }]
    : [{ label: '管理操作', options: entries.filter(item => !isAuth(item.value)) }]
})

// 分组选项的自定义过滤：中文标签或原始编码命中皆可。
function filterActionOption(input: string, option: unknown): boolean {
  const label = String((option as { label?: unknown })?.label ?? '')
  return label.toLowerCase().includes(input.trim().toLowerCase())
}

// 对象类型静态选项（auditLabels 同源，value 仍为编码供精确过滤）。
const targetTypeOptions = Object.entries(AUDIT_TARGET_TYPE_LABELS)
  .map(([value, label]) => ({ value, label }))

// ── 人性化筛选①：操作者远程搜索（250ms 防抖；q 支持名字/邮箱/UUID 粘贴兜底）──
const actorOptions = ref<ActorOption[]>([])
const actorSearching = ref(false)
let actorSearchTimer: ReturnType<typeof setTimeout> | undefined
// 操作者候选请求序号：防抖后仍可能有多个请求并发，只允许最后一次搜索的结果落地。
let actorSearchSequence = 0
function searchActors(keyword: string): void {
  if (actorSearchTimer) clearTimeout(actorSearchTimer)
  const trimmed = keyword.trim()
  if (!trimmed) {
    // 关键字清空：作废进行中的搜索并复位加载态，避免旧响应回填已清空的候选。
    actorSearchSequence += 1
    actorSearching.value = false
    actorOptions.value = []
    return
  }
  actorSearchTimer = setTimeout(async () => {
    const sequence = ++actorSearchSequence
    actorSearching.value = true
    try {
      const options = await api<ActorOption[]>(
        `${ADMIN_API_PREFIX}/audit/actor-options?q=${encodeURIComponent(trimmed)}`)
      if (sequence === actorSearchSequence) actorOptions.value = options
    } catch {
      // 候选搜索失败不打断筛选：保留已选值，选择器清空重试即可。
      if (sequence === actorSearchSequence) actorOptions.value = []
    } finally {
      if (sequence === actorSearchSequence) actorSearching.value = false
    }
  }, 250)
}

// 组件卸载时清理防抖定时器，避免离开页面后仍触发操作者候选搜索。
onBeforeUnmount(() => {
  if (actorSearchTimer) clearTimeout(actorSearchTimer)
})
const actorSelectOptions = computed(() => actorOptions.value.map(item => ({
  value: item.id,
  label: item.display_name ? `${item.display_name}（${item.email}）` : item.email,
})))

// ── 人性化交互③：整行点击打开详情（详情列按钮保留，兼容明确点击路径）──
function onEventRowClick(record: AuditEvent): void {
  showDetails(record)
}
function eventRowProps(record: AuditEvent): Record<string, unknown> {
  return { class: 'audit-row-clickable', onClick: () => onEventRowClick(record) }
}

const columns = [
  { title: '发生时间', dataIndex: 'created_at', key: 'created_at', width: 190 },
  { title: '操作者', dataIndex: 'actor_user_id', key: 'actor_user_id', width: 190 },
  { title: '操作', dataIndex: 'action', key: 'action', width: 200, ellipsis: true },
  { title: '对象类型', dataIndex: 'target_type', key: 'target_type', width: 130, ellipsis: true },
  { title: '对象 ID', dataIndex: 'target_id', key: 'target_id', width: 190, ellipsis: true },
  { title: '结果', dataIndex: 'outcome', key: 'outcome', width: 100 },
  { title: '来源 IP', dataIndex: 'source_ip', key: 'source_ip', width: 140 },
  { title: '详情', dataIndex: 'details', key: 'details', width: 90, fixed: 'right' as const },
]

const uuidPattern = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i

function toUtcIso(value: DayjsLike | null): string | undefined {
  if (!value) return undefined
  if (!value.isValid()) throw new Error('日期时间格式无效')
  return value.toISOString()
}

async function loadEvents(): Promise<void> {
  if (!props.active) return
  const sequence = ++requestSequence
  loading.value = false
  errorText.value = ''
  const actorId = (filters.value.actor_user_id || '').trim()
  const tenantId = filters.value.tenant_id.trim()
  if (actorId && !uuidPattern.test(actorId)) {
    errorText.value = '操作者 ID 需要填写有效的 UUID'
    return
  }
  if (tenantId && !uuidPattern.test(tenantId)) {
    errorText.value = '租户 ID 需要填写有效的 UUID'
    return
  }

  let startIso: string | undefined
  let endIso: string | undefined
  try {
    startIso = toUtcIso(startAt.value)
    endIso = toUtcIso(endAt.value)
  } catch (error) {
    errorText.value = error instanceof Error ? error.message : '日期时间格式无效'
    return
  }
  if (startIso && endIso && startIso >= endIso) {
    errorText.value = '结束时间必须晚于开始时间'
    return
  }

  loading.value = true
  errorText.value = ''
  try {
    const query = new URLSearchParams({ limit: String(pageSize.value), offset: String((page.value - 1) * pageSize.value) })
    // 两 Tab 都显式按类别过滤（auth = auth.* ∪ oidc.*，management = 其余）；
    // 服务端在 count 与列表同源应用该谓词，分页计数不再混入另一类事件。
    query.set('action_category', auditTab.value === 'auth' ? 'auth' : 'management')
    const exactFilters: Array<[string, string | undefined]> = [
      ['action', filters.value.action],
      ['outcome', filters.value.outcome],
      ['target_type', filters.value.target_type],
      ['target_id', filters.value.target_id.trim()],
      ['actor_user_id', actorId],
      ['tenant_id', tenantId],
      ['start_at', startIso],
      ['end_at', endIso],
    ]
    for (const [key, value] of exactFilters) if (value) query.set(key, value)

    const result = await api<AuditSearchResult>(`${ADMIN_API_PREFIX}/audit/search?${query.toString()}`)
    if (sequence === requestSequence && props.active) {
      events.value = result.items
      total.value = result.total
    }
  } catch (error) {
    if (sequence !== requestSequence) return
    events.value = []
    total.value = 0
    errorText.value = error instanceof Error ? error.message : '读取审计记录失败'
  } finally {
    if (sequence === requestSequence) loading.value = false
  }
}

function search(): void {
  page.value = 1
  void loadEvents()
}

// 切换 Tab 重置分页后按新类别重新查询。
function switchAuditTab(): void {
  page.value = 1
  void loadEvents()
}

// 筛选区默认折叠：占半屏高度的表单会挤压表格可用空间，导致内容区与表格出现双纵向滚动条。
const filtersOpen = ref(false)

function handleTableChange(pagination: { current?: number; pageSize?: number }): void {
  const nextPageSize = pagination.pageSize || pageSize.value
  if (nextPageSize !== pageSize.value) page.value = 1
  else page.value = pagination.current || 1
  pageSize.value = nextPageSize
  void loadEvents()
}

function formatTime(value: string): string {
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString()
}

function formatDetails(value: unknown): string {
  if (value === null || value === undefined) return '暂无详情'
  if (typeof value === 'string') return value
  try { return JSON.stringify(value, null, 2) } catch { return '[无法展示的记录]' }
}

function showDetails(event: AuditEvent): void {
  selectedEvent.value = event
  detailsOpen.value = true
}

// G23 深链预填：用户详情抽屉跳转 #/audit?actor=<uuid> 时自动切到「登录与认证」、预填操作者并触发查询。
function applyDeepLinkPrefill(): void {
  const hash = window.location.hash
  const queryIndex = hash.indexOf('?')
  if (queryIndex === -1) return
  const params = new URLSearchParams(hash.slice(queryIndex + 1))
  const actor = params.get('actor') || ''
  if (!actor || !uuidPattern.test(actor)) return
  auditTab.value = 'auth'
  // 深链只预填 UUID：选择器无对应候选时显示裸 ID，粘贴/重新搜索即可纠正。
  filters.value = { ...filters.value, actor_user_id: actor }
  filtersOpen.value = true
  window.history.replaceState(null, '', hash.slice(0, queryIndex))
  void search()
}

watch(() => props.active, (active) => {
  if (active) {
    applyDeepLinkPrefill()
    void loadEvents()
  }
}, { immediate: true })
</script>

<template>
  <AdminListPage
    eyebrow="SECURITY & COMPLIANCE"
    title="审计日志"
    subtitle="按「管理操作 / 登录与认证」两个类别追踪平台事件；此页面只读。"
    :columns="columns"
    :data-source="events"
    :loading="loading"
    row-key="id"
    :scroll="{ x: 1580, y: 'calc(max(280px, 100vh - 520px))' }"
    :pagination="{ current: page, pageSize, total, showSizeChanger: true, pageSizeOptions: ['10', '20', '50', '100'], showTotal: (count: number) => `共 ${count} 条` }"
    :error-text="errorText"
    empty-emoji="🔍"
    :empty-text="total ? '当前页没有记录' : (auditTab === 'auth' ? '没有匹配的登录与认证记录' : '没有匹配的审计记录')"
    :hint="`符合条件 ${total} 条 · 按时间倒序分页`"
    :custom-row="eventRowProps"
    @table-change="handleTableChange"
  >
    <!-- 卡片顶部：类别 Tab + 筛选展开面板；筛选开关并入表格工具条（避免收起时整行空占位）。 -->
    <template #card-top>
      <a-tabs v-model:active-key="auditTab" class="mb-1" @change="switchAuditTab">
        <a-tab-pane key="actions" tab="管理操作" />
        <a-tab-pane key="auth" tab="登录与认证" />
      </a-tabs>
      <div v-show="filtersOpen" class="audit-filters-wrap">
        <AdminFilterPanel>
          <!-- 人性化筛选：操作编码/对象类型/操作者均改为选择器，替代手记编码与粘贴 UUID。 -->
          <AdminFilterField label="操作">
            <a-select v-model:value="filters.action" :options="actionOptionGroups" show-search
              :filter-option="filterActionOption" allow-clear placeholder="选择或搜索操作" />
          </AdminFilterField>
          <AdminFilterField label="结果">
            <a-select v-model:value="filters.outcome" allow-clear placeholder="全部结果">
              <a-select-option value="success">成功</a-select-option>
              <a-select-option value="denied">拒绝</a-select-option>
            </a-select>
          </AdminFilterField>
          <AdminFilterField label="对象类型">
            <a-select v-model:value="filters.target_type" :options="targetTypeOptions" allow-clear placeholder="全部类型" />
          </AdminFilterField>
          <AdminFilterField label="对象 ID"><a-input v-model:value="filters.target_id" allow-clear placeholder="精确匹配" :maxlength="180" @press-enter="search" /></AdminFilterField>
          <AdminFilterField label="操作者">
            <a-select v-model:value="filters.actor_user_id" show-search :filter-option="false"
              :options="actorSelectOptions" :loading="actorSearching" allow-clear
              placeholder="搜索用户名 / 邮箱 / 粘贴 UUID" @search="searchActors" />
          </AdminFilterField>
          <AdminFilterField label="租户 UUID"><a-input v-model:value="filters.tenant_id" allow-clear placeholder="按回车查询" @press-enter="search" /></AdminFilterField>
          <AdminFilterField label="开始时间"><a-date-picker v-model:value="startAt" show-time placeholder="开始时间" class="w-full" aria-label="审计开始时间" /></AdminFilterField>
          <AdminFilterField label="结束时间"><a-date-picker v-model:value="endAt" show-time placeholder="结束时间" class="w-full" aria-label="审计结束时间" /></AdminFilterField>
          <template #actions>
            <a-button type="primary" :loading="loading" @click="search">查询</a-button>
            <a-button :loading="loading" @click="loadEvents">刷新</a-button>
          </template>
        </AdminFilterPanel>
      </div>
    </template>
    <template #bodyCell="{ column, record }">
      <template v-if="column.key === 'created_at'">{{ formatTime(String(record.created_at || '')) }}</template>
      <!-- 操作者列：用户名为主、邮箱副行；悬停 title 保留完整 UUID，详情弹窗也可查。 -->
      <template v-else-if="column.key === 'actor_user_id'">
        <div v-if="record.actor_user_id" :title="String(record.actor_user_id)">
          <div class="truncate">{{ record.actor_display_name || record.actor_email || '未知用户' }}</div>
          <div v-if="record.actor_email && record.actor_display_name" class="truncate text-xs text-[var(--color-text-muted)]">{{ record.actor_email }}</div>
        </div>
        <span v-else class="text-xs text-[var(--color-text-muted)]">系统 / 未记录</span>
      </template>
      <!-- 操作列中文为主；悬停 title 保留原始编码便于对照筛选。 -->
      <template v-else-if="column.key === 'action'">
        <a-tag :title="record.action">{{ formatAuditAction(record.action) }}</a-tag>
      </template>
      <template v-else-if="column.key === 'target_type'">
        <span :title="record.target_type">{{ formatAuditTargetType(record.target_type) }}</span>
      </template>
      <template v-else-if="column.key === 'outcome'">
        <a-tag :color="record.outcome === 'success' ? 'green' : record.outcome === 'denied' ? 'red' : 'default'">
          {{ formatAuditOutcome(record.outcome) }}
        </a-tag>
      </template>
      <template v-else-if="column.key === 'details'"><a-button type="link" size="small" @click="showDetails(record)">查看详情</a-button></template>
      <template v-else-if="record[column.dataIndex] === null || record[column.dataIndex] === undefined">—</template>
    </template>
    <!-- 卡片底部：只读说明 -->
    <template #card-bottom>
      <p class="audit-retention-note">审计事件只读；结束时间按开区间查询。来源 IP 展示 API 接收到的地址，经过代理时可能是代理节点。</p>
    </template>
    <!-- 筛选开关并入表格工具条右侧（与「符合条件 X 条」同一行，收起时不再整行空占位）。 -->
    <template #actions>
      <a-button class="flex items-center gap-2" @click="filtersOpen = !filtersOpen">
        <FilterOutlined />
        {{ filtersOpen ? '收起筛选' : '筛选' }}
        <UpOutlined v-if="filtersOpen" />
        <DownOutlined v-else />
      </a-button>
    </template>
  </AdminListPage>

  <a-modal v-model:open="detailsOpen" title="审计事件详情" :footer="null" width="800px">
    <template v-if="selectedEvent">
      <a-descriptions bordered :column="1" size="small" class="audit-event-meta">
        <a-descriptions-item label="事件 ID">{{ selectedEvent.id }}</a-descriptions-item>
        <a-descriptions-item label="操作者">
          <div>{{ selectedEvent.actor_display_name || selectedEvent.actor_email || '未知用户' }}</div>
          <div v-if="selectedEvent.actor_email" class="audit-detail-code">{{ selectedEvent.actor_email }}</div>
        </a-descriptions-item>
        <!-- 操作者 UUID：排查/跨页对照仍需精确标识，mono + 复制组件保留。 -->
        <a-descriptions-item label="操作者 ID">
          <AdminMonoValue v-if="selectedEvent.actor_user_id" :value="String(selectedEvent.actor_user_id)" max-width="220px" />
          <span v-else>—</span>
        </a-descriptions-item>
        <a-descriptions-item label="租户 ID">{{ selectedEvent.tenant_id || '—' }}</a-descriptions-item>
        <a-descriptions-item label="发生时间">{{ formatTime(selectedEvent.created_at) }}</a-descriptions-item>
        <!-- 中文语义 + 原始编码双显：中文给可读性，mono 编码保证排查时与筛选/日志精确对照。 -->
        <a-descriptions-item label="操作">
          <div>{{ formatAuditAction(selectedEvent.action) }}</div>
          <div class="audit-detail-code">{{ selectedEvent.action }}</div>
        </a-descriptions-item>
        <a-descriptions-item label="结果">
          <div>{{ formatAuditOutcome(selectedEvent.outcome) }}</div>
          <div class="audit-detail-code">{{ selectedEvent.outcome || '—' }}</div>
        </a-descriptions-item>
        <a-descriptions-item label="对象类型">
          <div>{{ formatAuditTargetType(selectedEvent.target_type) }}</div>
          <div class="audit-detail-code">{{ selectedEvent.target_type }}</div>
        </a-descriptions-item>
        <a-descriptions-item label="对象 ID">{{ selectedEvent.target_id || '—' }}</a-descriptions-item>
        <a-descriptions-item label="来源 IP">{{ selectedEvent.source_ip || '—' }}</a-descriptions-item>
      </a-descriptions>
      <h3 class="audit-detail-heading">变更摘要</h3>
      <pre class="audit-detail-json">{{ formatDetails(selectedEvent.details) }}</pre>
    </template>
  </a-modal>
</template>

<style scoped>
/* P2-10：原 var(--subtle)/var(--text)/var(--soft) 全前端未定义导致样式静默失效，改用 tokens.css 变量。 */
.audit-retention-note { margin: 14px 0 0; color: var(--color-text-muted); font-size: 12px; line-height: 1.6; }
/* 行点击可达性：整行可点开详情；hover 高亮走 bridge 的 rowHoverBg，这里只补指针与焦点反馈。 */
.audit-detail-code { margin-top: 2px; color: var(--color-text-secondary); font-family: var(--font-mono, ui-monospace, monospace); font-size: 12px; overflow-wrap: anywhere; }
.audit-row-clickable { cursor: pointer; }
.audit-event-meta { margin-top: 8px; overflow-wrap: anywhere; }
.audit-detail-heading { margin: 20px 0 8px; font-size: 14px; font-weight: 600; }
.audit-detail-json { max-height: 360px; overflow: auto; padding: 14px; border-radius: 8px; color: var(--color-text-primary); background: var(--color-bg-subtle); font-size: 12px; line-height: 1.6; white-space: pre-wrap; overflow-wrap: anywhere; }
</style>
