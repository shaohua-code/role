<script setup lang="ts">
import { ref } from 'vue'
import { useIAM } from '@iam-platform/vue'
const iam = useIAM()
const { user, status, error } = iam
const result = ref('')
async function read() {
  const response = await fetch('/documents', { credentials: 'same-origin' })
  result.value = response.ok ? JSON.stringify(await response.json(), null, 2) : `请求失败 ${response.status}`
}
</script>
<template>
  <main>
    <h1>文档工作台</h1>
    <p v-if="status === 'loading'">正在读取权限</p>
    <p v-if="error" role="alert">{{ error }}</p>
    <p v-if="user">{{ user.profile?.email || user.subject }}</p>
    <button v-if="!user" @click="iam.login">登录</button>
    <button v-else @click="iam.logout">退出登录</button>
    <button @click="iam.load">重新读取权限</button>
    <button v-permission="'demo.document.read'" @click="read">查看文档权限结果</button>
    <pre>{{ result }}</pre>
  </main>
</template>
