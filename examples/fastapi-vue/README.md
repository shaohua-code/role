# FastAPI 与 Vue 接入示例

示例使用应用工作台生成的 `reader` 模板角色和 `self` 数据范围。实际查询包含本人、同租户其他人、跨租户同主体三条记录，默认角色只能返回本人记录。

1. 在 IAM 应用工作台创建应用，Client ID 和权限命名空间均填写 `demo`。登录回调登记 `http://localhost:5176/auth/callback`。
2. 打开“开发者接入”，预览并同步示例声明。在角色列表将测试成员绑定到 `reader`。
3. 复制本目录 `.env.example` 的字段到业务服务进程环境，填写 IAM 地址、应用 ID 和密钥。示例不会自动读取或保存真实密钥文件。
4. 在仓库根目录执行 `python -m pip install -e "sdk/python[fastapi,oidc,sqlalchemy]" uvicorn`。在 `sdk/vue` 执行 `npm ci` 和 `npm run build`。
5. 在本目录执行 `python -m uvicorn backend.app:app --port 8010`。
6. 在 `frontend` 执行 `npm install` 和 `npm run dev`，访问 `http://localhost:5176`。

前端代理 `/auth` 和 `/documents` 到业务服务，不通过浏览器传递客户端密钥。点击登录后跳转 IAM，授权回调经前端开发代理送到业务服务。

确认返回的文档只有“我的文档”。退出后再次访问 `/documents` 应返回 401。移除业务权限后接口应返回 403，Vue 重新读取权限时，未授权资源应隐藏。

如果命名空间不是 `demo`，同步调整 `IAM_PERMISSION_NAMESPACE` 和前端指令编码。示例采用内存会话，进程重启后需重新登录。生产使用具有共享互斥能力的服务端存储。自动刷新在绝对会话寿命内协调单次兑换，刷新失败后重新登录。

源码构建、隔离测试和真实 IAM 登录分别记录在根 CHANGELOG。本示例不代表业务项目或生产环境已经完成验收。
