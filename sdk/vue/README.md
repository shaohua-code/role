# Vue 应用权限 SDK

浏览器通过业务后端的 `/auth/me` 和 `/auth/resources` 读取身份与资源。客户端密钥和 IAM 令牌保存在服务端。

在本目录执行 `npm ci` 和 `npm run build`，业务项目使用本地包依赖 `file:.../sdk/vue`。

```ts
import { createIAM } from '@iam-platform/vue'
const iam = createIAM({ baseURL: '/auth' })
app.use(iam)
router.beforeEach(iam.guard)
await iam.load()
```

```vue
<script setup lang="ts">
import { useIAM } from '@iam-platform/vue'
const { can, user, status } = useIAM()
</script>
<template>
  <button v-permission="'demo.document.read'">查看文档</button>
</template>
```

路由 `meta.permission` 接受资源编码或资源的 `extra.permission_code`。`can` 与指令控制界面，实际接口仍需服务端判权。

加载期间、空授权、请求失败、重载失败均隐藏受控功能。`status` 区分 `idle/loading/ready/error`，`error` 可供页面显示重试提示。`load()` 请求超时为 5 秒。

执行 `node --test test/*.test.mjs` 验证编译后的包。当前尚未发布到 npm。
