<script setup lang="ts">
// 管理页统一页头：标题下直接呈现说明，保证触屏和键盘用户也能发现上下文。

withDefaults(defineProps<{
  eyebrow?: string
  title?: string
  subtitle?: string
}>(), {
  eyebrow: '',
  title: '',
  subtitle: '',
})
</script>

<template>
  <div class="mb-4 flex w-full min-w-0 flex-col items-start justify-between gap-4 md:mb-6 md:flex-row md:items-end">
    <div class="min-w-0 max-w-3xl">
      <p v-if="eyebrow" class="mgmt-eyebrow">
        <span class="mgmt-eyebrow-bar" aria-hidden="true" />
        {{ eyebrow }}
      </p>
      <h3 class="mgmt-page-title mt-1 truncate">{{ title }}</h3>
      <p v-if="subtitle" class="mgmt-page-subtitle mt-1">{{ subtitle }}</p>
    </div>
    <div v-if="$slots.extra" class="shrink-0">
      <slot name="extra" />
    </div>
  </div>
</template>
