<script setup lang="ts">
import { InboxOutlined } from '@/plugins/icons'

withDefaults(defineProps<{
  description?: string
  /** @deprecated Retained for call-site compatibility; empty states use the shared vector icon. */
  emoji?: string
}>(), {
  description: '暂无数据',
  emoji: '📭',
})
</script>

<template>
  <div class="flex flex-col items-center gap-2 px-4 py-8 text-center">
    <span
      class="flex h-12 w-12 items-center justify-center rounded-[var(--radius-md)] bg-[var(--color-bg-subtle)] text-xl text-[var(--color-text-secondary)] ring-1 ring-[var(--color-border)]"
      aria-hidden="true"
    ><InboxOutlined /></span>
    <p class="m-0 max-w-72 text-sm leading-relaxed text-[var(--color-text-muted)]">{{ description }}</p>
    <slot />
  </div>
</template>
