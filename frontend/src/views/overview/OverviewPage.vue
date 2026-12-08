<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import type { Component } from 'vue'
import { ArrowRightOutlined, ApartmentOutlined, AppstoreOutlined, SafetyOutlined, UserOutlined } from '@ant-design/icons-vue'
import type { AdminOverview } from '@/api'
import type { PageKey } from '@/router/navigation'
import AdminPageHeader from '@/components/AdminPageHeader.vue'
import OverviewDashboardCharts from './OverviewDashboardCharts.vue'
import OverviewStatCard from './components/OverviewStatCard.vue'

const props = defineProps<{
  overview: AdminOverview | null
  healthState: string
  loading: boolean
  primaryColor?: string
}>()

const emit = defineEmits<{
  navigate: [page: PageKey]
  refresh: []
}>()

// 数据新鲜度标注：运营台以数据为主角，需让「快照何时生成」一眼可见。
const lastRefreshedAt = ref('')
watch(() => props.overview, snapshot => {
  if (snapshot) lastRefreshedAt.value = new Date().toLocaleTimeString('zh-CN', { hour12: false })
}, { immediate: true })

// 指标卡只呈现可操作的管理规模，数字可直达对应模块。
const statCards = computed(() => {
  const o = props.overview
  return [
    { key: 'tenants' as const, label: '租户', value: o?.tenants },
    { key: 'applications' as const, label: '应用', value: o?.applications },
    { key: 'users' as const, label: '用户', value: o?.users },
    { key: 'roles' as const, label: '角色', value: o?.roles },
    { key: 'audits' as const, label: '近期审计', value: o?.recent_audits },
  ]
})

// 指标卡点击跳转与 PageKey 对齐
const statPageMap: Record<(typeof statCards.value)[number]['key'], PageKey> = {
  tenants: 'tenants',
  applications: 'application_workspace',
  users: 'users',
  roles: 'application_workspace',
  audits: 'audit',
}

const primaryActions: Array<{ title: string, desc: string, icon: Component, page: PageKey }> = [
  { title: '应用工作台', desc: '管理应用、应用角色和业务权限', icon: AppstoreOutlined, page: 'application_workspace' },
  { title: '组织工作台', desc: '管理组织、成员归属和用户组', icon: ApartmentOutlined, page: 'organization_workspace' },
  { title: '用户管理', desc: '创建账号并维护租户与角色绑定', icon: UserOutlined, page: 'users' },
  { title: '平台角色', desc: '配置管理台菜单权限与授权范围', icon: SafetyOutlined, page: 'roles' },
]

function goPage(page: PageKey): void {
  emit('navigate', page)
}
</script>

<template>
  <section class="flex w-full min-w-0 flex-col gap-8 pb-8">
    <!-- 页头：与登录页品牌区（IDENTITY & ACCESS）刻意区分，采用运营台口吻 -->
    <AdminPageHeader
      eyebrow="平台概况"
      title="运营总览"
      subtitle="平台资源规模、服务状态与管理入口一览。"
    >
      <template #extra>
        <a-space wrap>
          <a-button :loading="loading" @click="emit('refresh')">刷新概览</a-button>
        </a-space>
      </template>
    </AdminPageHeader>

    <div class="flex flex-wrap items-center gap-x-4 gap-y-2 text-xs text-[var(--color-text-secondary)]">
      <span class="inline-flex items-center gap-2">
        <span
          class="h-1.5 w-1.5 rounded-full"
          :class="healthState === '服务正常' ? 'bg-[var(--color-success)]' : 'bg-[var(--color-warning)]'"
          aria-hidden="true"
        />
        {{ healthState }}
      </span>
      <span class="text-[var(--color-text-muted)]">数据更新于 {{ lastRefreshedAt || '—' }}</span>
    </div>

    <div>
      <div class="mb-3 flex items-baseline justify-between gap-3">
        <h3 class="mb-0 text-base font-semibold text-[var(--color-text-primary)]">常用工作</h3>
        <p class="mb-0 text-xs text-[var(--color-text-muted)]">选择模块继续管理</p>
      </div>
      <div class="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <button
          v-for="item in primaryActions"
          :key="item.page"
          type="button"
          class="group flex min-h-28 items-start gap-3 rounded-[var(--radius-md)] border border-[var(--color-border)] bg-[var(--color-bg-elevated)] p-4 text-left transition-colors duration-150 hover:border-[var(--color-brand)] hover:bg-[var(--color-bg-subtle)]"
          @click="goPage(item.page)"
        >
          <span class="flex h-9 w-9 shrink-0 items-center justify-center rounded-[var(--radius-sm)] bg-[var(--color-brand-subtle)] text-base text-[var(--color-brand)]" aria-hidden="true">
            <component :is="item.icon" />
          </span>
          <span class="flex min-w-0 flex-col">
            <span class="flex items-center gap-2 text-sm font-semibold text-[var(--color-text-primary)]">
              {{ item.title }}
              <ArrowRightOutlined class="text-[11px] text-[var(--color-text-muted)] transition-transform group-hover:translate-x-0.5" aria-hidden="true" />
            </span>
            <span class="mt-1 text-xs leading-relaxed text-[var(--color-text-secondary)]">{{ item.desc }}</span>
          </span>
        </button>
      </div>
    </div>

    <div>
      <div class="mb-3 flex items-baseline justify-between gap-3">
        <h3 class="mb-0 text-base font-semibold text-[var(--color-text-primary)]">管理规模</h3>
        <p class="mb-0 text-xs text-[var(--color-text-muted)]">点击数字查看对应目录</p>
      </div>
      <a-spin :spinning="loading">
        <div class="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
          <OverviewStatCard
            v-for="card in statCards"
            :key="card.key"
            :label="card.label"
            :value="card.value"
            @click="goPage(statPageMap[card.key])"
          />
        </div>
      </a-spin>
    </div>

    <!-- 同一快照的两种读法：条形比较规模，环形查看占比。 -->
    <div>
      <div class="mb-3 flex items-baseline justify-between gap-3">
        <h3 class="mb-0 text-base font-semibold text-[var(--color-text-primary)]">规模与构成</h3>
        <p class="mb-0 text-xs text-[var(--color-text-muted)]">条形比规模 · 环形看占比</p>
      </div>
      <OverviewDashboardCharts
        :overview="overview"
        :primary-color="primaryColor"
        :loading="loading"
      />
    </div>
  </section>
</template>
