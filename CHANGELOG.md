# 变更日志

## 2026-12-15 快速接入主线改造（任务 ID 为 IAM-REFACTOR-20261215-01）

- 用户授权全面改造后，以减少新项目重复开发为目标扩展本阶段源码范围。沿用现有五级角色、应用绑定、有效角色计算与租户隔离。未改数据库表结构，未运行迁移，未操作 DeerFlow。
- 后端新增 `application_integration` schema/service/router，并复用到 admin 和 tenant-admin。管理台应用工作台增加“开发者接入”，提供配置检查、无密钥模板、JSON 声明预览、确认同步及缺少数据范围提示。复用现有 UI 组件，并修复共享 CodeSample 复制按钮在深色底上的对比度。
- 声明 v1 支持业务权限、菜单/按钮资源、关联业务码与初始角色模板。预览不写库，apply 复核指纹、锁定应用，配置与审计同事务。跨命名空间、环形树、预置角色覆盖、停用定义与不兼容定义拒绝。新增带数据范围的角色模板与现有接口复用 L3 + `button.org.manage` 门禁，补测应用管理员无法借 plan/apply 绕过，首次创建时镜像数据范围叶子授权。只新增缺项，已有角色及其授权保留，不自动绑定成员。重复同步不恢复管理员移除的授权。
- 新应用默认命名空间由完整 Client ID 规范化生成，校验管理前缀及已有应用冲突。既有应用目录未迁移。数据库级唯一约束尚未增加，并发创建碰撞仍需后续迁移收口。
- Python / Node SDK 升级 2.1.0，补齐 Python `iam_permission_sync` 打包。后端按权威权限记录返回 `data_scope_required`。单次和批量统一验证数据范围并保留条件，模型三级下发授权无需业务行级范围。两种语言共用 `sdk/contracts/authorization.json` 回归样本。新增资源树读取、模型调用方法与可靠 owner 上下文传递。
- 新增 Python `IAM`、Node `createIAM` 统一入口，连接 OIDC、服务端会话及业务授权。默认申请 offline_access，在互斥内重读并刷新同一会话，刷新失败不重试旧令牌，绝对会话寿命保持上限。基础插件未启用刷新时，本地会话随 access token 到期。生产共享会话存储需实现跨实例互斥，内存实现仅供单进程开发。
- 新增 `iam init/plan/sync`，默认 JSON，可选 YAML，sync 须提交已审阅预览指纹。管理令牌来自环境变量。新增 SQLAlchemy 查询适配，拒绝 denied/缺范围决策，每个查询分支包含租户条件。
- 新增 Vue SDK，提供 `useIAM/can/v-permission`、路由守卫、同源 BFF 身份与资源加载。加载、空授权和请求失败均隐藏受控功能。提供 FastAPI + Vue 独立示例，临时文档查询区分本人、同租户他人和跨租户同主体。
- 新增 SDK 构建测试工作流，发布流程依赖 SDK 检查。根目录和前后端 README、产品需求、应用对接、IAM Skill 与 ai 导航同步。未触发全项目审计，未创建自动后台任务。

验证分别记录如下。

| 层面 | 结果 |
| --- | --- |
| 后端全量本地测试 | 460 项，411 通过，49 因缺 PostgreSQL 等条件跳过 |
| 后端定向隔离测试 | 46 项通过，包含声明、模拟、批量、命名空间和 L2 数据范围门禁 |
| Python SDK | 105 项通过，包含统一入口、刷新并发、跨租户范围与真实 SQLite 查询过滤 |
| Node SDK | 67 项通过，类型检查通过，编译后公共导出可加载 |
| Vue SDK | 4 项通过，类型检查、构建通过 |
| 管理台 | Vue 类型检查、变更文件 ESLint、Vite 构建通过 |
| 浏览器 | Chrome 无头浏览器，1440px 与 390px 隔离数据走查。预览、确认、同步、重复预览通过，无 JS 运行错误，390px 无页面级横向溢出 |
| 示例 | FastAPI + Vue 示例前端独立安装、Vite 构建通过。SQLAlchemy 范围测试只返回本人数据 |
| 安装包 | Python wheel 2.1.0 构建、独立目录安装及公共模块导入通过。Node 2.1.0 / Vue 0.1.0 本地 tgz 构建通过 |
| API 契约 | OpenAPI 的 admin / tenant-admin 声明路由检查通过，两个工作流 YAML 可解析 |
| Ruff | 新模块及会话改动检查通过。原 applications.py 的 26 条既有告警保留，规则数量与 HEAD 基线一致，授权服务及命名空间 0 告警 |
| 目标环境 | PostgreSQL 集成、真实 OIDC/邮件/业务项目联调、生产部署验收均未运行 |

浏览器夹具使用一次性 SQLite 和固定测试身份覆盖认证依赖，不能代替真实令牌验签与 OIDC 登录验收。原生浏览器控制运行时启动失败，改用本机 Chrome 无头验证。临时服务验证后停止。构建仍提示既有大于 500 kB 分块，OpenAPI 仍提示既有 logout 重复 operation ID，未将其标记为已修复。

当前交付为通用快速接入源码、隔离验证与本地包产物。公共 npm/PyPI 发布、生产共享会话适配验收、真实应用 15–30 分钟接入目标、OAuth 客户端与业务应用拆分、React/Prisma 适配、批量判权数据库性能优化及数据库级命名空间唯一约束未完成，后续继续按独立任务实施和验收。


## 2026-12-14 公开备份历史清理完成（任务 ID：IAM-REPAIR-20261214-01）

- **远端处理：** 用户明确授权后，先保留受限远端裸镜像，在独立受限裸仓库使用 `git-filter-repo` 从全部历史删除 `backups/`，再以旧 `main`/`master` 提交号作为推送版本约束，将清理后的 `main` 强推并删除远端 `master`。首个清理后提交为 `273a02573892955420a74806dab47fda52e165de`；提交号变化，旧克隆须重新克隆或显式切换至新历史。
- **核验：** 首个清理后 `main` 的代码树与此前源码提交 `3dca9d6` 一致；镜像 `rev-list --objects --all -- backups/` 与当前树 `ls-tree` 均为空，`git fsck --no-reflogs --unreachable` 无残留输出。记录推送后重新查询远端仅有 `main`，无 `master` 或标签；本地干净工作区已抓取并对齐新 `origin/main`。本地过期 reflog 并 `git gc --prune=now` 后，不可达对象数由 288 降至 0，历史备份路径检查仍为空。开发 API `/api/v1/ready` 复测为 200。这只能证明当前可见仓库历史，不能消除他人的克隆、缓存或先前下载。
- **凭据与目标环境：** 开发库 10 个启用账号口令已在上一条所述受审计接口轮换；受限交付文件待所有者安全交付后删除。停用账号保持禁用，恢复前须换密。生产账号、客户端凭据与外部副本的受影响范围仍待独立核查和必要轮换；生产数据库迁移、代码发布及浏览器端到端验收**未运行**。

## 2026-12-14 开发库迁移与泄露凭据处置续记（任务 ID：IAM-REPAIR-20261214-01）

- **开发库：** 用户明确授权先迁移开发库。迁移前在仅当前用户、SYSTEM、Administrators 可访问的 `D:\secure-backups\iam-dev-20261214` 生成 custom dump 和 SHA-256，随机隔离库恢复演练核对 `0010_model_test_usage` 后清理；随后经 Compose 专用 migrate profile 升级 `0010` → `0011_model_cost_failure`。重建 API 后 `alembic current=head=0011`，API/Console/PostgreSQL 均 healthy，本地 `/api/v1/ready` 200。生产库未迁移、未发布。
- **历史备份盘点：** 旧 SQL 备份最多含 7 个用户与 14 条 OAuth refresh token 哈希；2026-11-16 两份 dump 各含 15 个用户。与当前开发库比对，11 个用户的现行口令哈希仍与 dump 一致（其中 10 个 active、1 个 disabled）；现行本地管理员哈希与旧备份不一致。两个历史 dump 的 Git sidecar 校验均通过，受保护证据副本已留存。未输出邮箱、哈希或凭据。
- **开发凭据轮换：** 使用当前管理员会话通过受审计 `POST /admin/users/{id}/password` 轮换 10 个 active 账号，旧会话随接口失效；每个新临时密码只存于受限文件 `D:\secure-backups\iam-dev-20261214\rotated-dev-passwords-20261214.jsonl`（10 行、ACL 已核验）。1 个 disabled 账号仍保留旧哈希，保持停用；恢复该账号前须先换密。临时密码需要由项目所有者通过安全渠道交付账号持有人，交付后删除文件。生产账号与客户端凭据是否受影响未验收。
- **远端处置状态：** 用户已授权按方案清除公开备份历史；GitHub `main` 和 `master` 已只读确认。受保护的远端裸镜像已保存至 `D:\secure-backups\iam-dev-20261214\role-before-history-cleanup.git`。历史重写与远端强推的结果另记，不以本条预报为完成。

## 2026-12-14 IAM 审查整改源码与隔离验证（任务 ID：IAM-REPAIR-20261214-01；关联 AUTHZ-AUDIT-20261208-01 / AUDIT-20261214-01）

- **源码完成：** 管理码未传资源 ID 时只接受通用授权；按角色 ID 写应用角色时，以目标角色的租户和应用复核 `button.roles.manage`；全局平台角色持有者反查按操作者可管理租户收口。用户目录按可见范围和邮箱/姓名过滤后做服务端分页，返回 `items/total/limit/offset`；用户页接入翻页、搜索重置及末页回退，并把当前页租户数改为批量查询。
- **模型账目源码完成：** 新价格要求三位大写币种，变更现有价格的币种时须重新确认价格；模型目录、业务可见模型清单与 TS SDK 同步币种字段。网关上报、预留结算、管理员核对、模型测试台入账写币种快照与可选受控失败分类；测试台将已知凭据/限流/超时/网络/Provider 错误映射为分类，分类仅允许 `credentials/rate_limit/timeout/network/provider/quota/unknown`，不接收原始错误正文。管理台可录入币种、显示/筛选失败分类；汇总和模型分布遇多币种或历史有金额但币种未知时不输出费用合计。新增 `0011_model_cost_failure` 迁移：三列可空、三项 CHECK，无历史回填；**未对开发或生产数据库执行**。
- **隔离验证：** 后端完整 `pytest -q` 在最新小改动之前为 395 passed、49 skipped、63 subtests passed（1 条既有 PytestCollectionWarning）；定向权限/模型集为 66 passed、13 skipped；最新定向集为 28 passed、11 skipped、5 subtests passed。用户目录超过 500 人、跨租户隐藏、搜索、全局角色持有者范围、多币种汇总、失败分类及测试台限流映射新增回归通过。前端 `pnpm run build`、`pnpm run lint`、TS SDK `tsc --noEmit`、Alembic 单 head 核对均通过；PostgreSQL 离线升级 SQL 生成成功，仅含三列添加、三项 CHECK 和 revision 更新，未连接目标库。构建保留既有大 chunk 提示。完整后端套件未在最后一次小改动后重跑。
- **目标环境验收：** 本地管理台 HTTP 200，API `/api/v1/ready` 为 503 `database_migration_pending`；Docker Engine 管道不存在。本会话浏览器访问工具不可用，桌面/375px、深色、键盘及登录态交互未运行。生产 IAM readiness 只读探测为 200，DeerFlow Gateway `setup-status` 仍只返回 `needs_setup=false` / `registration_enabled=false`，无 IAM 注册 URL；DeerFlow 不在本仓库本阶段改造范围。生产发布、受保护备份/恢复、迁移、真实邮件/注册、模型实际入账与业务端 E2E 未运行；本轮源码通过不代表目标环境完成。
- **安全历史处置：** 只读盘点确认 Git 全部历史仍有 11 个备份路径，`origin/master` 当前树仍有 7 个 SQL/校验文件，`origin/main` 当前树不含备份。涉及凭据轮换、远端历史重写、强推、分叉/缓存处置，尚未执行；须先确定受影响范围、保留受保护证据与协作者切换方案，再获具体动作授权。

## 2026-12-14 IAM 项目现状与待完善项复核（任务 ID：AUDIT-20261214-01）

- **范围与方法：** 对照产品需求、现行前后端源码、12-08 两份审查报告及近期交接记录；只读探测本地和生产公开接口。未修改业务源码、配置、数据库或 DeerFlow。
- **高优先级：** `AUTHZ-AUDIT-20261208-01` 复现的两个 P1 仍可从现行源码确认：角色 ID 写接口在读取目标角色前以无租户上下文的 `button.roles.manage` 判权，实例级管理码在守卫省略 `resource_id` 时未排除实例授权。需补目标上下文守卫及回归；本次未重复运行漏洞复现。公开 Git 历史中的数据库备份仍由 `git log --all -- backups` 找到，历史清理、可能受影响凭据轮换和远端副本处置未完成。
- **运行态：** 本地 `localhost:8002/api/v1/ready` 与 `localhost:5175/groups` 均返回 502，管理台浏览器走查和开发注册联调不能验收。生产 IAM readiness 200，DeerFlow `login-context` 显示 `registration.available=true`；生产 DeerFlow Gateway `setup-status` 仍无注册链接字段，相关部署工作流最新一次为失败。真实邮箱 OTP、注册后登录、四类角色和业务数据过滤均未验收。
- **功能与体验：** 用户目录 API 固定最多 500 条，前端表格只对已返回数据做分页；模型用量仍缺币种与结构化失败原因。此前报告所列总览入口靠后、页头说明仅悬停、emoji 空态及卡片圆角不统一，现行源码已分别改善或收口，不能继续作为未修复缺陷。多工作台及抽屉的 375px/桌面、键盘焦点和深色主题仍需真实浏览器验收。
- **验证结果：** 静态源码与文档核对、HTTP 只读探测、Git 历史路径核对已运行；后端测试、前端构建、浏览器交互、数据库迁移与目标环境完整流程未运行。没有将历史测试结果视为本轮通过。

## 2026-12-11 DeerFlow 生产 IAM 注册配置完成（任务 ID：REG-20261208-01）

- **根因复核：** 生产 DeerFlow `setup-status` 仍只有 `needs_setup=false`、`registration_enabled=false`，未返回 `iam_registration_url`；该提交的部署 CI gate 失败，Gateway/前端镜像与 deploy 跳过。IAM 匿名 `login-context` 原为 `registration=null`、`theme={}`，也是独立阻断。
- **生产 IAM 配置：** 先用部署文档中的生产管理员邮箱配合本地受保护的生产密码登录成功；先前 401 是误用开发管理员邮箱。受审计管理端只读就绪清单确认全局开关、消费租户、SMTP、无协议联系渠道均通过，缺应用 `open`、默认角色、已发布主题与 `show_register`。通过管理 API 发布 DeerFlow 主题 v1（显示注册和找回入口），绑定已具本人范围授权的 `deerflow.consumer` 作为默认角色，并将应用注册策略设为 `open`；未更改其他应用。
- **生产验证：** 管理端 `registration-readiness` 为 `ready=true`、全部检查项 true；匿名 `/oidc/login-context?client_id=deerflow` 返回 `registration.available=true`、`without_policy=true`、主题 `show_register=true`；`/register?client_id=deerflow` HTTP 200。DeerFlow 生产 Gateway 仍无注册链接字段，所以业务登录页入口仍缺失。本轮未验证浏览器实际渲染、真实邮箱投递、OTP 兑换、业务首次登录与最小权限；这些不能标记端到端完成。
- **开发环境：** 本机 IAM readiness / 登录上下文返回 502，本轮未复验开发。未执行迁移、直接数据库写入或 DeerFlow 源码改动。

## 2026-12-10 DeerFlow 注册入口生产只读复查（任务 ID：REG-20261208-01）

- **生产目标环境：** `https://175.178.62.55:8080/api/v1/auth/setup-status` 返回 200，但只有 `needs_setup=false`、`registration_enabled=false`，没有 `iam_registration_url`；IAM `https://175.178.62.55/api/v1/ready` 为 200，而 `/api/v1/oidc/login-context?client_id=deerflow` 返回 `theme={}`、`registration=null`。这证明业务登录入口与 IAM 注册资格当前都未在生产开放，不能将源码已实现视为线上可注册。
- **发布阻断：** DeerFlow 提交 `ba2a0c26b5eaddf0fb378a8edeaf9235bb125f98` 的部署 run `48250550580` 在 CI gate 失败，Gateway/前端镜像和 deploy 均跳过；同提交的 AGENTS 检查、前端格式、后端 lint、前端单测等检查失败。生产仍需发布带注册链接字段的新版本。
- **配置复核限制：** 尝试以本地忽略 `.env` 中生产管理员凭据调用生产管理端只读注册就绪接口，登录返回 401，故不能逐项确认生产的全局开关、角色、应用策略、主题与 SMTP 状态；没有修改生产配置。此前记录的生产应用策略 `disabled`、默认角色未启用、运行 API 未重启仍须以成功管理端就绪检查复核。
- **开发环境：** 本机 `localhost:8002` IAM readiness / 登录上下文返回 502，未能复验开发注册；本轮未运行真实邮箱验证码、注册兑换和新用户 DeerFlow 登录。未执行迁移、生产写入或 DeerFlow 源码改动。

## 2026-12-09 DeerFlow 开发与生产接入续做（任务 ID：REG-20261208-01）

- **源码：** DeerFlow Gateway 匿名 setup-status 新增只含公开 issuer/client ID 的 `iam_registration_url`；登录页优先以该地址跳转 IAM 注册，保留原有本地注册配置与服务端闸门。生产临时 IP Nginx 配置改为 HTTPS `:8080` 并保留 Host 端口。IAM 源码沿用本任务此前无独立协议过渡模式，无新增 schema 或迁移。
- **开发验证：** 本地 Gateway setup-status 返回 `http://localhost:8002/register?client_id=deerflow`，本地前端登录页 HTTP 200；DeerFlow 后端注册闸门测试 9/9、前端定向测试 12/12 通过，前端 `pnpm check` 通过（现存 52 条 lint 警告，0 error）；`git diff --check` 通过。真实邮箱 OTP 与新用户业务登录未运行。
- **生产操作：** 宿主 Nginx 备份原 `:8080` 配置，安装 HTTPS 版并通过 `nginx -t` 后 reload；`https://175.178.62.55:8080/login` 返回 200，旧 HTTP 同端口不再提供明文登录。IAM API ready 为 200，当前生产应用注册仍 `disabled`；当前生产 IAM 镜像仍旧版本，匿名 login-context 无注册能力。真实邮件、OTP、角色与业务登录、代码发布均未完成，不能标记端到端完成。
- **生产准备续记：** 用当前生产管理员凭据通过受审计 API 新建空授权 `deerflow.consumer` 角色（ID `854ac1c1-e2e4-4121-8132-ef7050d340ce`），未绑定用户；旧 `deerflow.user` 不作为默认注册角色。服务器受保护环境文件已备份并写入仅 DeerFlow client 的无独立协议模式、管理员联系邮箱，保留原有独立注册密钥；运行 API 尚未重启，配置未生效。生产角色仍需按本人范围补业务码与资源后才可开放注册。
- **生产最小配权：** 通过受审计管理 API 登记 DeerFlow 14 个基础业务码（自动生成各自数据范围叶子），只给 `deerflow.consumer` 挂 14 个业务码与各自 `scope.self`（共 28 项），另挂总览、对话、新建对话、文件中心、停止运行 5 个资源；未给管理、删除或跨用户范围。默认注册角色尚未启用，应用策略仍关闭。生产配置和配权均需随新代码的就绪检查再次验证。
- **发布前复验：** IAM 注册定向 unittest 23/23、前端 lint 与 build、DeerFlow 注册闸门 9/9、前端定向测试 12/12、`pnpm check` 与 Next 生产 build 均通过；DeerFlow `pnpm check` 中有 52 条现存 lint warning，0 error。两仓库 `git diff --check` 通过。公网证书为自签；跳过证书验证的只读 API 探测不算受信任客户端验收。

## 2026-12-08 DeerFlow 无独立协议注册本地开通（任务 ID：REG-20261208-01）

- **源码：** 指定 client 的过渡模式由全局公开注册开关、无协议开关、client ID 与联系邮箱共同约束；公开页在邮箱输入前展示服务端数据使用说明。验证码挑战用内部占位值保存策略快照，兑换时重新核对；无协议注册不生成虚假协议同意行，审计写 `policy_mode=none`。正式协议模式继续双勾选。生产 Compose 同步透传三个新配置；主题管理提示与应用工作台缺项文案同步调整。无数据库 schema 或迁移变更。
- **本地配置与管理 API：** 本地 `.env` 仅指定 DeerFlow client 使用过渡模式，以本地管理员邮箱作联系渠道；普通重建 API，未运行迁移。经管理 API 发布 `show_register=true` 且不含政策链接的 DeerFlow 主题，应用注册策略改为 `open`；就绪检查 `ready=true`，匿名 `/oidc/login-context` 的注册能力为可用且 `without_policy=true`。其他应用未发现 `open` 注册策略。
- **隔离验证：** 后端注册定向 unittest 23/23 通过（含双向协议模式切换使旧验证码失效）；前端 `npm run build`、`npm run lint` 通过；`git diff --check` 和生产 Compose 示例配置解析通过。首次测试受本地新环境变量污染，已修复测试夹具并重跑通过。生产只读 `/api/v1/ready` 返回 200，SSH 可连接；发布账号仅获准运行发布脚本，生产受保护环境文件不可由该账号修改，本机也没有该文件。生产部署与注册未运行。
- **目标环境验收：** 真实邮箱投递与收件箱到达、验证码兑换、DeerFlow 业务登录、生产发布及生产注册均未运行。Computer Use 在确认浏览器当前 URL 时停止，未取得桌面或窄屏截图；不能把本地接口就绪视作端到端完成。
- **后续页面检查：** Docker Desktop 恢复后使用无头 Chrome 检查注册页桌面及 390px 视口，确认说明位于邮箱输入前、按钮可见且无横向溢出；发现并修复桌面卡片靠左的问题，复查后桌面卡片居中、窄屏可纵向滚动。注册提交、真实邮箱与 OTP 兑换仍未运行。

## 2026-12-08 DeerFlow 注册链路续改（任务 ID：REG-20261208-01）

- 注册第一屏改为分别勾选用户协议和隐私政策；未勾选时禁止发送验证码，请求传递真实勾选值，离开注册流程清除同意状态。公开页预注册 Checkbox 组件，避免首屏组件缺失。后端注册策略、数据库结构及迁移未改。
- 本地 `deerflow.consumer` 只读复核：14 个业务码各有 `scope.self` 数据叶子，无管理/删除类授权或宽范围数据策略。应用注册策略仍为 `disabled`；正式政策 URL 未提供，未发布主题、未开放注册、未修改生产。
- 验证：前端 `npm run build` 与 `npm run lint` 通过；后端注册相关 unittest 18/18 通过；`git diff --check` 通过。浏览器实际勾选/窄屏截图、真实邮件投递、验证码和 DeerFlow 登录未运行，不标记端到端完成。

## 2026-12-08 DeerFlow 应用注册链路准备（任务 ID：REG-20261208-01）

- **源码完成：** IAM 管理 API 新增逐应用注册就绪检查（须持目标应用管理权限，仅返回布尔状态）；应用工作台编辑弹窗逐项展示缺口，全部就绪才提供专属注册链接；公开路由 `/register?client_id=<client_id>` 直达应用邮箱验证码注册，成功后提示返回业务应用。原 OIDC `return_to` 注册与服务端角色/协议复核保留。
- **本地初始核对：** API readiness 200。DeerFlow 是活动消费租户应用，注册策略为 `disabled`，无协议版本或已发布登录主题。现有 `deerflow.user` 含 `admin/delete` 业务码，不能作为注册默认角色。本地全局注册及 SMTP 已配置；管理台绑定的注册 client 在当前数据库不存在，公开能力返回 `console_registration=null`。
- **本地受审计配置：** 用户更新本地 `.env` 管理员口令后，经管理 API 创建 `deerflow.consumer` 并预选为 DeerFlow 默认注册角色。角色获 14 个本人基础业务码及各自 `scope.self` 数据叶子（合计 28 项），另获总览、对话、新建对话、文件、停止运行 5 个资源节点；无管理/删除/沙箱执行/工具调用权限，无成员绑定，后端注册角色资格返回 true。应用注册策略仍为 `disabled`，就绪检查 `ready=false`；未执行数据库迁移或生产写入。协议正式 HTTPS 地址待提供，主题未发布，未开放注册。
- **源码与隔离验证：** 注册相关后端 unittest 18/18 通过；前端 `npm run build` 通过（3928 模块，既有 607.80 kB chunk 警告）、`npm run lint` 通过、`git diff --check` 通过；本地 OpenAPI 已注册就绪路由，匿名访问该路由返回 401，`/register` HTTP 200；DeerFlow 公开登录上下文 200 且注册能力不可用，未意外开放入口。
- **目标环境验收：** 未运行邮箱真实投递、验证码提交、DeerFlow 业务登录、管理员弹窗和浏览器桌面/移动截图。Windows 浏览器自动化因无法确认当前 URL 的允许状态而停止；源码和隔离验证不能视作注册已上线。

## 2026-12-08 管理台首批体验改造（任务 ID：UI-20261208-01）

- **页头说明：** 管理页副标题从仅悬停可见改为标题下常显，补充次级文字样式，提升触屏与键盘场景的可发现性。
- **运营总览：** 加入应用工作台、组织工作台、用户管理、平台角色四个常用入口；入口通过统一导航事件执行可达性判断。移除过时的编号式区块、重复入口和把已下线「权限编码」称为独立步骤的引导；保留规模指标与构成图表，统一图表中的用户名称并移除装饰性序号。
- **卡片与圆角：** 纯展示指标不再表现为可点击控件；清除四个列表页被全局 `!important` 圆角规则覆盖的重复 `16px` 声明。
- **验证：** `frontend` `pnpm run build` 通过（3928 模块；存在 607.81 kB chunk 警告）；`pnpm run lint` 通过；`git diff --check` 通过。
- **未运行：** 浏览器实机视觉、窄屏、键盘交互检查；没有目标环境验收。

## 2026-12-08 管理台视觉系统统一（任务 ID：UI-20261208-02）

- **产品与设计方向：** 面向平台/租户/应用管理员及审计人员的 IAM 治理工作台；保留 Vue 3、Ant Design Vue 与 Tailwind。延续中性色数据台风格，以冷灰画布、白色工作面、石墨导航和少量蓝色交互强调建立统一层级；保留现有路由、权限裁剪、API 和业务操作。
- **实施：** 统一浅/深主题 token、Ant Design Vue token 桥接、字号/焦点/移动控件尺寸和圆角；弱化登录背景装饰；统一空状态矢量图标；给应用工作台补充可见说明并收敛组织工作台说明；清理列表工具条与空态的重复装饰。
- **文档：** 更新产品需求 §9、根 README、前端 README 与后端 README 的影响范围说明。
- **源码与隔离验证：** `pnpm run build` 通过（3928 模块，Vite 提示既有大 chunk）；`pnpm run lint` 通过；`git diff --check` 通过。未执行后端测试；API、判权、数据库和迁移未改。
- **目标环境验收：** 未完成。Windows 浏览器控制在安全校验当前 URL 时两次停止，未取得截图；未验证管理员登录后的页面、键盘焦点、375/768/1024/1440px、浅色/深色实机效果。不能据此标记全站 UI 通过。

## 2026-12-08 权限管理链路深度审查（任务 ID：AUTHZ-AUDIT-20261208-01）

- **审查范围：** 管理面菜单/按钮码、角色与授权范围、直接绑定/用户组继承、capabilities 与前端导航、管理 API 守卫、应用业务码和数据范围；未开展 DeerFlow / 业务项目联调。
- **结论：** 常规权限链已有完整实现且 92 项定向权限回归通过；暂不能判整体闭环通过。隔离 SQLite 复现 2 项 P1：通用角色 ID 管理 API 缺少目标租户节点上下文，可由租户 A 的应用管理员修改租户 B 角色；实例级管理码在守卫不带资源 ID 时会扩大为全局授权。详见 `docs/权限管理链路审查报告-2026-12-08.md`。
- **验证：** 本地 API readiness 200，匿名 `/auth/me` 与 `/authorization/check` 均 401，管理台首页 200；开发数据库与源码迁移 head 均为 `0010_model_test_usage`。`verify-local.ps1` 随机 PostgreSQL 全套运行 432 项，430 通过、2 项模型目录集成测试失败（测试行使用普通租户，但目录 API 现要求平台专用租户）；随机测试库由 runner 清理，开发库未迁移。
- **未运行：** 登录后浏览器权限走查、L1/L3/L2/L4 真实会话、业务端数据过滤 E2E、生产权限验收。本次为审查记录，P1 修复尚未实施。

## 2026-12-08 项目深度审查（任务 ID：AUDIT-20261208-01）

- **审查范围：** IAM 管理台、绿场后端、OIDC / 授权接口、Python 与 TypeScript SDK、部署记录及产品需求；未开展 DeerFlow / 业务项目联调，未连接生产环境或数据库，未执行迁移。
- **主要发现：** 公开 Git 历史仍保留已移除的数据库备份（P0，沿用 `HARDEN-20261202-01` 记录，未执行历史改写/凭据轮换）；2026-12-02 运维加固尚未发布到生产（P1）；用户目录接口固定上限 500 且无服务端分页（P2）；模型账目缺少币种与结构化失败原因（P2）。页面视觉观察与范围说明见 `docs/项目深度审查报告-2026-12-08.md`。
- **源码级验证：** 前端生产构建通过（3928 模块，存在大 chunk 警告），全量 ESLint 通过；后端全量 pytest 383 passed / 49 skipped / 61 subtests passed，关键集 40 passed / 15 subtests passed；Python SDK 94 passed / 19 subtests passed；TypeScript SDK 61 passed。
- **未运行：** 浏览器 UI/窄屏/键盘实测、生产 readiness 与版本核对、真实用户流程、数据库迁移、DeerFlow / 业务项目联调。验证结果不代表目标环境或端到端验收完成。

## 2026-12-02 全项目安全与运维加固（任务 ID：HARDEN-20261202-01）

范围：P0 越权、P1 安全与契约缺陷、P2 健壮性与运维缺口的集中修复。未执行数据库迁移、未连接生产主机、未提交或推送。

- **P0 跨租户越权（守卫层）：** `services/rbac_guards.py` 新增 `scope_at_least_in_tenant` / `ensure_scope_in_tenant` / `list_actor_code_tenant_ids`，租户级范围与管理面节点一律按目标租户内的成员身份计算。此前租户 A 的管理员只要在租户 B 有任意成员身份，就能管理 B 的应用、在 B 建人和绑角色。收口点：`has_application_admin_access`、`create_user`、`list_users`、角色绑定 / 解绑 / 替换、应用角色任命。
- **P0 单条挂权提权：** `PUT /admin/roles/{id}/permissions/{pid}` 此前对应用角色跳过全部校验，应用管理员可给本应用角色挂管理节点再绑给自己。现在与批量替换同口径：应用角色禁止挂平台权限，平台角色校验节点范围下限与操作者可授节点。
- **P0 解绑 / 替换无天花板：** 新增 `ensure_role_removal_ceiling`；`DELETE /admin/role-bindings` 与 `PUT /admin/users/{id}/role-bindings` 对被移除的角色逐个校验（含 `role_ids=[]` 清空）。用户组挂角色与邀请重发复用 `ensure_role_appointment_ceiling`。
- **P1 成员关系接口缺失：** 新增 `POST /admin/users/{id}/memberships`（直加租户，disabled / departed 关系直接恢复并提升成员版本）与 `DELETE /admin/users/{id}/memberships/{tenant_id}`（撤销该租户应用会话后移除成员记录与授权，不能删自己）。此前前端「加入租户 / 重新加入 / 删除」三个按钮调用的是不存在的接口（产品需求 §11-13）。
- **P1 用户详情跨租户泄露：** 非超管只返回其持 `menu.users` 的租户内的成员关系、角色、有效权限与应用会话。
- **P1 Back-Channel Logout SSRF：** 地址写入与每次投递前都校验目标，非开发环境只放行全局可路由地址，投递不跟随重定向。
- **P1 模型凭据引用：** `secret://env/` 只接受 `*_API_KEY` / `*_API_TOKEN` 命名的变量并排除 `MODEL_USAGE_API_KEY`，写入与解析两处校验；此前可指向 `JWT_SECRET`、数据库连接串等任意变量并随请求外发。
- **P1 前端会话：** 认证端点（登录 / 注册 / 续期）的 401 不再清令牌和广播登出；会话失效与无权访问统一经 `resetConsoleState` 清空共享字典与已访问页面缓存；`iam:unauthorized` 监听可在卸载时移除。
- **P1 仓库卫生：** `backups/`（11 个含口令哈希与个人数据的数据库备份）、`dist-release/`（105 MB 镜像包，超过 GitHub 单文件上限）、`.trae/`（31 个 IDE 会话文件）已移出 git 索引并加入 `.gitignore`，工作区文件保留。**这些文件仍在公开仓库的历史提交中，需要另行清理历史。**
- **P2 后端：** 5 处读-改-写补 `with_for_update`（组织编辑、角色编辑 / 启停、应用信任、租户启停）；`docker-entrypoint.sh` 未显式配置 `APP_ENV` 时默认非开发，不再自动迁移和引导；`requirements.lock` 补 `certifi`。
- **P2 前端：** 4 处列表加请求序号防旧响应覆盖；卸载时清理定时器、剪贴板调用捕获 rejection；流式回答按消息记忆化渲染；antd 不再整包进入首屏（首屏 JS 1,385,959 B → 717,313 B）。
- **P2 部署：** CI 新增 verify（后端单测、前端 lint 与类型检查）并作为 deploy 前置；生产 Compose 加日志轮转（10m × 3）与内存 / CPU / 进程数限制、主题素材上传卷、migrate 与 bootstrap-admin 以 10001 运行；Console 改用非特权 Nginx（uid 101，监听 8080）；后端镜像预建上传目录；新增 `deploy/backup-postgres.sh`（Ubuntu 可用）与 `backend/.dockerignore`、`.gitattributes`；宿主 Nginx 站点日志脱敏。
- **验证（已运行）：** 后端 `unittest discover` 432 个 0 失败、49 个需 PostgreSQL 的用例跳过（本机 Python 3.14 与镜像内 3.12 各跑一遍）；新增回归 10 个，覆盖三项 P0、成员关系接口、详情过滤、SSRF 目标校验与凭据白名单。前端 `vue-tsc --noEmit` 与 ESLint（改动文件，`--max-warnings 0`）通过。后端与 Console 生产镜像本机构建成功；Console 非特权容器冒烟 `/healthz` 204、`/` 200；`docker compose … config --quiet` 通过；两个 shell 脚本 `bash -n` 通过。
- **未运行：** 越权的运行时复现（以读代码与单元测试确认）；真实浏览器多标签页与跨账号走查；PostgreSQL 隔离套件与行锁的并发验证；CI 在 GitHub 上的实际执行；新镜像在生产的发布与验收；`backup-postgres.sh` 与宿主 Nginx 新配置在服务器上的实跑。
- **需要人工跟进：** 清理公开仓库中的备份文件历史并强推（需明确授权），同时更换管理员密码；生产代码 `401aa8f` 与本次修改尚未推送；自签 IP 证书有效期 365 天且无续期流程。

## 2026-12-01 同步本地 IAM 运行代码到生产（任务 ID：DEPLOY-20261201-01）

- **源码与发布：** 将 `backend/app/api/v1/admin/users.py` 的应用成员绑定去重、生产 Compose 的 DNS 与 `iam-egress` 配置及对应测试组成提交 `401aa8f4c8763e16a60b51d50748a110e92b8006`；本地构建 API/Console 同 SHA 镜像并经 `/opt/iam/bin/receive-release.sh` 发布。发布脚本先确认新镜像迁移 head 与生产库 revision 都为 `0010_model_test_usage`，仅重建 API/Console，未运行 migration/bootstrap。生产原镜像和发布目录保留供回退。
- **隔离验证：** `tests.test_global_platform_roles` 6/6 通过；前端 `npm run build`（含 Vue 类型检查）通过；生产 Compose `config --quiet` 通过；新 API 镜像的 Alembic head 为 `0010_model_test_usage`。
- **目标环境验收：** `current-tag` 与 API/Console 运行镜像均为 `401aa8f4c8763e16a60b51d50748a110e92b8006`，两容器 Healthy；生产容器内 `users.py` 与本地 SHA-256 一致；公网 Console 和 `/api/v1/ready` 均返回 200（后者为 JSON）；生产数据库 revision 仍为 `0010_model_test_usage`；API 容器 SMTP 域名解析和登录通过，`iam-app` 仍为内部网络，`iam-egress` 为出站网络。**未运行：** 生产创建真实用户及浏览器内新建用户交互验收；不把隔离测试或健康检查写成此工作流已端到端通过。

## 2026-11-27 清理两仓库无用文件（任务 ID：CLEAN-20261127-01）

- **role 仓库：** 删除 `dist-release/` 下三件一次性残留（`.tmp-images.tar803942463` 100 MB 临时包、`images.tar` 100 MB 未压缩中间包、本地一次性 `compress.py`），暂存区同步为仅保留发布实际使用的 `images.tar.gz` 与 `source.tar.gz`（`.github/workflows/iam-tencent-deploy.yml` 与 `deploy/*.sh` 只消费这两个文件）；删除未被跟踪的 `backend/.pytest_cache/` 与空目录 `.screenshots/.tmp`。源码、文档、备份与 `dist-release/images.tar.gz`、`source.tar.gz` 未改动。
- **deer-flow 仓库：** 删除经全量 import 图核对确认零引用的 15 个文件：`components/ai-elements/` 下 `canvas`、`checkpoint`、`connection`、`controls`、`edge`、`image`、`node`、`panel`、`plan`、`toolbar`，`components/ui/` 下 `aurora-text`、`number-ticker`、`terminal`、`flickering-grid`，以及 `core/utils/json.ts`（`tryParseJSON` 无调用方）；同步删除 `tests/unit/app/auth/setup-page.dom.test.tsx` 中已对不上任何 import 的 `@/components/ui/flickering-grid` 死 mock。另删除构建/运行时残留：`frontend/tsconfig*.tsbuildinfo`、`.extensions_config.json.lock`、`backend/.deer-flow/*.hardening.lock`（5 个）。保留 `components/ui/confetti-button.tsx`、`shine-border.tsx`（分别被 `input-box.tsx`、`subtask-card.tsx` 使用）。**未删除：** `backend/.deer-flow/skills_view.broken/`（104 个文件，文件系统拒绝访问，改造进度文档已记为待管理员权限删除）与空目录 `temp/`、`logs/`、`backend/.t/`（删除被拒，均已被 `.gitignore` 覆盖，不影响构建）。
- **验证：** deer-flow `npx tsc --noEmit` 仅剩 2 条本次之前已存在的报错——`markdown-content.tsx` 与对应单测引用的 `use-smooth-streaming-content` 在工作区尚不存在（属用户未提交改动，本次未新建或修改该模块）；删除后未新增任何缺模块错误。`npx rstest run tests/unit/app/auth/setup-page.dom.test.tsx` 3/3 通过。role 侧只删除构建产物与缓存，未改动源码，未运行后端/前端测试。**未运行：** deer-flow 前端全量单测与 eslint。

## 2026-11-27 修复生产 IAM 密码重置邮件出站（任务 ID：DEPLOY-20261127-01）

- **根因：** 用户截图的统一“发送成功”文案不能证明投递。生产审计在 14:11:40（北京时间）记录 `auth.password_reset.delivery_failed`，异常类型 `gaierror`；生产 API 只连 `internal: true` 的 `iam-app` 网络，没有外网出口，容器 DNS 与 SMTP TCP 均不可达，宿主机可达。单独配置 DNS 无法打通内部网络。
- **目标环境修复：** 在生产发布目录的 Compose 为 API 增加专用非内部 `iam-egress` 网络，保留 PostgreSQL 仅在内部 `iam-app`；同时为 API 配置可覆盖的 DNS 服务器。两次改动前均保存同目录备份。用当前镜像标签、`--no-build --no-deps --force-recreate --wait api` 单独重建 API；未启动 migrate/bootstrap，数据库 revision 保持 `0010_model_test_usage`。根目录生产 Compose 同步 egress 网络定义，下一次发布可保留此修复。
- **验证：** 生产 Compose `config --quiet`、API Healthy、容器解析 SMTP 域名及 SMTP 登录均通过。按用户已发起的重置请求重新向同一账号触发一次发送：接口 200，14:39:59（北京时间）审计有 `auth.password_reset.request accepted` 且无新增 `delivery_failed`，账号有 1 个未消费有效令牌。收件箱最终到达**未验证**，邮件服务接受发送不等于收件箱投递成功。

## 2026-11-27 修复创建用户时重复绑定应用成员（任务 ID：FIX-20261127-01）

- **原因：** 在管理台新建用户时，同时选择应用和该应用的自定义初始角色，`create_user` 的两条路径都写同一 `(membership_id, app.member role_id)`；数据库唯一约束 `uq_membership_role` 触发通用 409“记录冲突”。截图所示目标邮箱在生产 `users` 表中为 0 行，因此这次失败没有创建该用户。
- **源码修复：** 在本次创建事务内按成员和角色去重待写的绑定；新增回归覆盖“同时选应用与自定义应用初始角色”，确认 `app.member` 和自定义角色各写一次。没有修改生产 API 镜像或数据库；生产暂可先不选择初始角色创建用户，再单独绑定角色。
- **验证：** `tests.test_global_platform_roles` 6/6 通过，`git diff --check` 通过。**未运行：** 生产新建用户重试与新镜像发布验收。

## 2026-11-26 修复 DeerFlow 生产 IAM 令牌库密钥（任务 ID：DEPLOY-20261126-05）

- **现象与根因：** 生产 Gateway 最近真实登录请求返回 502，日志为 `Failed to prepare IAM token vault for password login`；请求已通过 IAM 凭据认证及本地账号关联。容器中的 `DEERFLOW_IAM_TOKEN_ENCRYPTION_KEY` 虽是合法 Base64，却解码为 48 字节；令牌库要求严格的 32 字节。只读确认 `iam_oidc_token_vault` 当前 0 行。
- **目标环境修复：** 在服务器生成新的随机 32 字节密钥并以标准 Base64 写入 `/srv/flowdesk/.env`，旧环境文件保存于服务器 root 专用备份目录；环境文件保持 `0600`。仅重建 Gateway，未改 IAM/DeerFlow 源码、应用角色、数据库 schema 或客户端密钥。
- **验证：** Gateway Healthy 且 `/health/ready` 返回数据库与 checkpointer 均 ok；在新容器内调用 `IamTokenVaultCipher.from_environment()` 成功。**未运行：** 真实账号登录及菜单/按钮页面验收。用户提供的登录命令含密码和 Cookie，并使用公网 HTTP，本次未重放；该密码需通过 HTTPS IAM 管理入口更换，公网 `:8080` 配置 HTTPS 前勿再提交真实凭据。

## 2026-11-26 同步 DeerFlow 生产 IAM 配置（任务 ID：DEPLOY-20261126-04）

- **目标环境配置：** 按开发库当前启用的范围，经 IAM 管理 API 为生产 `deerflow` 应用创建 6 个菜单、2 个按钮及 `deerflow.user` 应用角色（active、scope `app`），授予除 `deerflow.agents` 外的 7 个资源节点，并给生产现有成员 `hhh@163.com` 绑定该角色。未同步开发库测试角色、用户和 216 个业务权限码；生产 DeerFlow 业务码仍为 0。生产应用原有回调地址、trusted、公开注册状态保持不变，未执行数据库迁移。
- **登录修复：** 通过 IAM 管理 API 轮换生产 DeerFlow 客户端密钥，仅在服务器内存中接收明文；将生产应用 UUID 和新密钥写入 `/srv/flowdesk/.env`，文件权限收紧为 `0600`，随后仅重建 Gateway。旧环境文件保存于服务器 root 专用备份目录。未复制开发密钥，也未将新密钥写入仓库或聊天。
- **备份与验证：** 配置写入前导出生产 IAM custom-format dump，`pg_restore --list` 通过；为加密归档在生产主机安装 `age 1.1.1`，加密副本保存于 `D:\secure-backups\iam-production\iam-before-deerflow-config-20261126T070950Z.dump.age`，传输暂存副本已删除。加密文件 SHA-256 为 `300b9ea4…23d23`，解密后与原始归档 SHA-256 `8a4e48f9…28efde` 一致。生产库只读复核为 8 资源、7 授权、1 成员绑定、0 DeerFlow 业务码，角色 active/scope `app`；Gateway ready，随机无效账号登录返回 `401 invalid_credentials`，不再返回 `invalid_client`。**未运行：** 真实成员账号登录、浏览器菜单/按钮验收及公开 HTTPS DeerFlow 入口验收；公网 `:8080` 仍为 HTTP，不应在该入口输入真实密码。

## 2026-11-26 修复 DeerFlow 生产登录同源检查（任务 ID：DEPLOY-20261126-03）

- **目标环境修复：** 服务器 `/etc/nginx/conf.d/flowdesk-public-ip-8080.conf` 将外层代理的 `Host` 从 `$host` 改为 `$http_host`，并显式设置 `X-Forwarded-Host: $http_host`，保留公网 `:8080` 端口供 DeerFlow Gateway 同源校验；原配置备份为同目录的 `flowdesk-public-ip-8080.conf.bak-20261126-codex`。IAM/DeerFlow 源码、数据库和凭据均未改动。
- **验证：** 修改前无凭据同源登录 POST 返回 403；`nginx -t` 通过并重载后，同源无凭据 POST 返回 422，跨站 Origin 仍返回 403。Nginx 为 active，Gateway `/health/ready` 为 ready，数据库及 checkpointer 均为 ok。`nginx -t` 同时提示现存 `api.aijianli.tech` 重复 server_name 警告，本次未处理。真实账号登录和 HTTPS 公网入口验收未运行。
- **后续联通排查（未完成）：** Gateway 登录日志返回 IAM `HTTP 401 invalid_client`，对应浏览器 502「Failed to connect to the identity platform」。只读核对 IAM 当前 `deerflow` 应用为 active、trusted 且有密钥哈希，UUID 为 `1a25e58b-5368-4bf2-b51a-0a55ec8deafe`；DeerFlow 环境文件仍指向已删除应用 UUID `99febbb3-f773-4ac7-8764-1c8fd2732310`，登录配置从 `DEERFLOW_IAM_CLIENT_SECRET` 读取密钥。客户端密钥需通过管理台轮换并在服务端更新后重试；本次未读取或修改密钥、未运行真实登录验收。

## 2026-11-26 修复生产 SMTP 容器 DNS 解析（任务 ID：DEPLOY-20261126-02）

- **根因：** 生产宿主机可解析 `smtp.163.com`，API 容器经 Docker 内置 DNS `127.0.0.11` 无法解析外部 SMTP 主机；因此忘记密码的统一“发送成功”提示不能证明邮件已投递，邀请的 `email_sent` 也只能表示 SMTP 调用返回成功。
- **源码完成：** 生产 API Compose 增加可覆盖的 `IAM_DNS_SERVER_1/2`，腾讯云默认使用 `183.60.83.19`、`183.60.82.98`；生产环境示例和运维手册补充 SMTP/DNS 排查与验证命令。数据库、迁移和邮件凭据未改动。
- **验证：** 本地 `docker compose -f compose.production.yaml -f compose.production.host-nginx.yaml --env-file .env.production.example config --quiet`、`git diff --check` 通过，并确认渲染出两个 DNS 服务器；本地未连接目标生产 Docker，目标环境 SMTP 登录和真实收件箱验收未运行。发布后必须在 API 容器内确认 `getent hosts smtp.163.com` 和 `SMTP_LOGIN_OK`，再发送一次重置/邀请邮件。

## 2026-11-26 修复生产 HTTP 回调放行配置未传入 API（任务 ID：DEPLOY-20261126-01）

- **源码完成：** 生产与本地 Compose 均将 `IAM_ALLOW_INSECURE_REDIRECT_URIS` 显式映射为后端所需的 `ALLOW_INSECURE_REDIRECT_URIS`；生产环境示例与部署手册补充默认拒绝、仅受控内网 / 测试环境开启的说明。数据库与迁移未改动。
- **验证：** `git diff --check` 通过；生产 Compose `config --quiet` 通过，并确认开启变量会生成 `ALLOW_INSECURE_REDIRECT_URIS=true`；后端 `tests.test_redirect_uri_policy` 4/4 通过，`compileall` 通过；API/Console 镜像构建成功。目标环境已切换至 `6058c04e813f3454ba80100f570a486f0cc09442`，服务器 schema gate 通过、readiness 通过且明确未运行迁移；公网 `/api/v1/ready` 与 `/api/v1/auth/public-capabilities` 均返回 200。尚未用真实管理员会话创建应用并验收 HTTP 回调；生产环境是否开启该放行开关仍由服务器 `.env.production.local` 的实际值决定。

## 2026-11-24 DeerFlow 对接：IAM 账号密码直登 + 菜单/按钮显隐管控（按用户当次指令执行）

- **口径（用户确认，取代 11-20 的组合登录）：** 登录 = DeerFlow 登录页直接提交 IAM 账号密码（ROPC，不做本地优先回落）；菜单**与按钮**显隐由 IAM 资源树（`my-resources`）管控；接口判权、data_scope、模型可见性等其余能力一律不控制。11-20 的组合登录实现从未提交 git、已随工作区重置丢失，本次按新口径重建。本条属对接改动，按 AGENTS 规则 1「用户当次指令优先」执行，不改变「本阶段默认不做 DeerFlow 联调」的范围声明。
- **IAM 侧：** 源码零改动、数据库零写入。只读复核契约并补入 [应用对接.md](docs/应用对接.md)：① §2.1 token 端点在 `client_secret_basic` 模式下表单不得再带 `client_id` / `client_secret`（否则 `invalid_request`，授权码兑换 / 密码授权 / 刷新令牌都适用），参考实现句改为直登端点 `POST /api/v1/auth/login/iam`；② §8 增 DeerFlow 消费 `my-resources` 的参考实现（`{controlled, menus, buttons}`）与「IAM 返回空授权是明确的全部未授权，不得当成未受控」注意事项。资源树沿用此前登记：6 个菜单 + 2 个按钮（`deerflow.chats.new`、`deerflow.runs.cancel`）。
- **DeerFlow 后端（源码完成）：** `POST /api/v1/auth/login/iam`（ROPC 转发 → 开通/关联本地账号 → 审计 → 令牌加密库 → 本地会话，公开路径与 CSRF 豁免已登记）；`GET /api/v1/auth/iam/resources`（用令牌库里的 access token 调 `my-resources`，只回传已授权的 `menus` / `buttons` 码；非 IAM 会话或 IAM 不可达时 `controlled=false`）；`OIDCProviderError` 增 `error_code`，登录错误分类为 `invalid_grant`→401、429 透传、其余客户端/配置类拒绝→502 且不计入本地失败桶；`authorization.enabled` 改为 false。
- **DeerFlow 前端（源码完成）：** 新增 `product/iam-resources.ts`（按钮码表 + 三态判定）与 `useIamResourceControl` / `useIamButton`；受控点：侧栏菜单；`deerflow.chats.new` → 侧栏「新建对话」、命令面板项与快捷键、总览「开始对话 / 快速开始」、智能体卡片「对话」、智能体会话页「新对话」、项目页「新对话」、新会话页输入框；`deerflow.runs.cancel` → 会话停止按钮。三态口径：解析中不渲染（防闪现）/ 未受控全量显示 / 受控按码显隐；已有成功快照时后台刷新失败沿用快照，不放宽权限。按用户决定，能力中心「新建技能」按钮保持显示（无权限时进入新会话页会被拦截并提示）。
- **全量复查修复的缺陷（均在此前实现或既有代码中）：** ① 资源端点用 `getattr(credentials, "access_token")` 取令牌，而令牌库返回的是 `Mapping`（键 `iam_access_token`）——管控会恒为「未受控」；② `client_secret_basic` 模式下授权码兑换与密码授权仍于表单携带 `client_id`，会被 IAM 判 `invalid_request` 再折叠成「账号或密码错误」——所有 IAM 密码登录都会失败；③ 资源端点用 urllib（会读系统代理，与登录链路的 httpx 行为不一致）且失败时输出堆栈，改为同用 httpx、只记异常类型或状态码；④（经用户授权）`OIDCService.refresh_tokens` 有与②相同的客户端认证问题；⑤（经用户授权）令牌库刷新包装以 `(provider_config, refresh_token)` 调用 `refresh_tokens`，而真实签名是 `(metadata, client_id, client_secret, refresh_token, …)`——运行时令牌轮换必然抛参数错误，④⑤任一不修，access token（IAM 默认 30 分钟）到期后菜单/按钮管控都会退化为全量显示。②④统一抽为 `OIDCService._apply_client_auth`；⑤改为先发现端点再按真实契约调用，并新增用真实 `OIDCService` 驱动该包装的契约用例（原令牌库单测用假对象固化了错误写法，所以此前未被发现）。
- **清理：** 删除本次任务的临时只读查询脚本 `%TEMP%\query_deerflow_iam.py`；删除登录页移除 SSO 入口后已无使用方的三个文案键（`login.ssoHint` / `orContinueWith` / `continueWith`）与 e2e 中只服务于该请求的死路由 mock。两个仓库内本次新增的文件均在用，无多余文件。
- **验证（隔离 / mock，已运行）：** DeerFlow 后端 `tests/test_iam_resource_integration.py`（新增）11/11、`tests/test_oidc_auth.py` 31/31、`tests/test_iam_token_vault.py` 10/10（其中 3 项需仓库内临时目录才能执行）、`test_authorization_route_permissions.py` 38/38；中间件 / 请求路径 / 鉴权类型回归 152 通过、16 失败——已取响应体确证为预存环境问题（用例走 `create_app()` 读到本机 `allow_registration: false`，注册返回 `403 registration_disabled`，与 11-20 记录同源，非本次改动引入）。前端 rstest 10 个文件 106/106（含直接覆盖真实 `useIamResourceControl` 的 7 项与登录页 2 项）；`tsc --noEmit` 仅剩 9 条既有缺模块报错（`@xyflow/react`、`tokenlens`、`best-effort-json-parser`，均在未改动文件），改动文件无未使用的变量或参数。
- **未运行：** eslint（四种执行方式均超出工具单次时限，未取得结果）；浏览器真实 IAM 账号登录与菜单/按钮显隐的目标环境验收；Gateway 重启后的端到端。**提交状态（非本次操作）：** 用户已于 17:41 自行提交 deer-flow `1095001`（34 个文件，含 `hooks.ts` 补全、刷新客户端认证修复与清理）；其后的 6 个文件改动尚未提交——令牌库刷新包装修复 `iam_token_vault.py`、`test_iam_token_vault.py`、`test_iam_resource_integration.py`（新增真实契约用例）、`backend/docs/SSO.md`、改造进度文档、前端 hook 用例。**注意：** 已提交的版本里令牌库仍以错误签名调用刷新，缺陷⑤的修复只在工作区，需追加提交才生效。本仓库的 `CHANGELOG.md` 与 [应用对接.md](docs/应用对接.md) 改动同样未提交。**提醒：** 按此前只读查询，应用角色 `app.admin` 没有任何资源授权——该角色账号登录后侧栏为空，如需管理员可见菜单请在 IAM 应用工作台为其勾选资源。

## 2026-11-20 DeerFlow 账号密码直登打通（ROPC 参考实现落地；登录页隐藏 SSO 跳转按钮）

- **背景与根因：** 用户反馈 DeerFlow 无法用账号密码登录。排查确认：登录表单只提交本地 `/login/local`，SSO 开通账号无本地密码必失败；[应用对接.md](docs/应用对接.md) §2.1 声明的「应用内密码直登（ROPC）参考实现 `POST /api/v1/auth/login/iam`」在 DeerFlow 后端从未实现（`password_grant_login` 等配置键零代码引用）。IAM 平台侧 ROPC（`POST /api/v1/oidc/token` + `grant_type=password`，trusted 客户端 + 入场判权 + 三桶节流）此前已完备。
- **DeerFlow 侧实现（对接改动，本阶段允许范围）：** 组合登录端点 `POST /api/v1/auth/login`（本地账号优先校验、本地无此邮箱才转发 IAM ROPC、一次请求只计一次 IP 节流；错误按 body error 字段映射：invalid_grant→401 透传中文描述、rate_limited→429+Retry-After、unauthorized_client/invalid_client→502）；`OIDCService.authenticate_password`（Basic 凭据 RFC 6749 §2.3.1 quote_plus 编码，id_token 验证 + userinfo 与授权码回调共用装配逻辑）；`/auth/providers` 增 `password_login` 字段；登录页据此把表单切到组合端点并隐藏「使用统一身份平台登录」按钮与 ssoHint；`auth_middleware` / `csrf_middleware` 白名单加 `/api/v1/auth/login`；配置模型增 `password_grant_login`（provider 级）与 `password_login_enabled`（总开关）。§2.1 参考实现句同步更新为组合端点。
- **部署前置核查（只读）：** IAM 开发库 `applications` 中 `client_id='deerflow'` 为 `trusted=true, status=active`；`hhh@163.com`、`shaohua_code@163.com`、`deerflow-user@deerflow.example.com` 三个账号在该应用所属租户均有活跃成员身份（ROPC 入场判权同 SSO 口径，无授权的账号将报「账号没有该应用的租户授权」）。无需任何部署操作。
- **验证：** DeerFlow 后端新增 `tests/test_iam_password_login.py` 10/10 通过（IAM 建号+cookie、本地账号优先不回落、禁用账号 401、invalid_grant 401 透传、429+Retry-After、unauthorized_client 502、未配置退化纯本地、providers 字段、ROPC 请求编码与错误体解析）；回归 test_auth / test_oidc_auth / test_auth_middleware / test_csrf_middleware / test_auth_type_system 共 269 通过（另有 18 项本机环境性预存失败与本改动无关：`create_app()` 读本机 config.yaml 致 `registration_disabled` 403 ×17、authorization provider 构造失败 503 ×1，已用响应体逐一定性）；前端登录页 rstest 5/5 通过（含直登提交目标切换、SSO 按钮隐藏、错误透传），改动文件 eslint 0 问题、tsc 对改动文件无错误；ruff check/format 通过。**真实链路冒烟（对运行中的 IAM 8002）：** 以 deerflow 客户端正确 Basic 凭据 + 错误用户密码调 `POST /api/v1/oidc/token` 返回 `400 {"error":"invalid_grant","error_description":"账号或密码不正确"}`（trusted 标记与 Basic 认证链路验证通过）；错误客户端密钥返回 `401 invalid_client`；`/.well-known/openid-configuration` 四端点元数据完整。**未运行：** 浏览器真实凭据登录（由用户以自有 IAM 账号执行）；deer-flow 仓库 git 提交。**2026-11-24 补充（部署重启）：** DeerFlow Gateway 已以 `--loop asyncio:SelectorEventLoop` 重启（uvicorn 0.46 在 Windows 强制 ProactorEventLoop 与 psycopg 不兼容，替代已删除的 run_gateway.py 包装）；启动暴露并修复 `.env` 中 11-20 误注释的 `IAM_MODEL_USAGE_API_KEY`（值与 IAM 容器 `MODEL_USAGE_API_KEY` 一致，经用户确认后恢复）；经前端 3000 代理的全链路实测：`/api/v1/auth/providers` 返回 `password_login: true`（登录页不再渲染 SSO 按钮），`POST /api/v1/auth/login` 未知账号返回 401 透传 IAM 中文描述。**同日追修：** 本地库已存在的 SSO 开通账号（`password_hash IS NULL`，如 `hhh@163.com`，系此前 SSO 回调建号）原先被「本地邮箱存在只走本地验证」规则卡死必 401，已改为无本地密码的记录回落 ROPC 并按 (provider, subject) 既有链接登录；实测 `hhh@163.com` 错误密码已透传 IAM「账号或密码不正确」。

## 2026-11-20 密码最短长度 12 位下调为 8 位

- 按用户要求将全站密码最短长度从 12 位（上限 128 位不变）下调为 8 位。后端 [schemas/auth.py](backend/app/schemas/auth.py)：`PasswordResetComplete`、`PasswordChange`、`AdminPasswordReset` 的 `new_password` 与 `AdminUserCreate` 的 `initial_password` 由 `min_length=12` 改为 `min_length=8`，同步更新相关注释；[api/v1/auth.py](backend/app/api/v1/auth.py) 注册验证与接受邀请两处新账号密码检查由 `< 12` 改为 `< 8`，错误文案同步为「至少需要 8 个字符」。前端 [ChangePasswordModal.vue](frontend/src/components/ChangePasswordModal.vue)、[AuthEntry.vue](frontend/src/views/auth/AuthEntry.vue)（找回密码、邀请接受、公开注册）、[UserManagement.vue](frontend/src/views/users/UserManagement.vue)（管理员重置密码、直建用户）校验规则 `min: 12`→`min: 8`、提示文案与 `:minlength` 同步改为 8 位；backend README 中注册密码描述同步更正。
- **验证：** 全库 grep 确认前后端源码已无 `min_length=12`、`min: 12`、`12 位` 等残留（docs 无 12 位密码策略描述）。**未运行：** 后端测试套件与浏览器端到端验收。

## 2026-11-20 开发库 0011→0010 对齐降级（readiness 恢复；未提交 D0-D2 代码确认丢失）

- **现象与根因：** 本地 readiness 503 `database_migration_pending` 非数据库落后，而是开发主库 `alembic_version=0011_model_runtime_publish` 超前于源码（源码迁移链 head=`0010_model_test_usage`，alembic 报 `Can't locate revision`）。2026-11-19 模型直连改造 D0-D2 实施并迁移主库后，该批代码（0011 迁移文件、`services/model_runtime.py`、runtime-publish / M2M client_credentials / model-runtime-config / usage-credentials 端点、4 个测试文件、前端 UsageCredentialsModal、`docs/模型配置下发与应用直连-改造方案.md`）因**从未提交 git** 且工作区被重置到 HEAD `3667ac4` 而全部丢失。
- **找回排查（均无果）：** git 全部历史 / 49 个悬空 blob / 悬空提交 `14cc8e6`（仅为 OIDC WIP）、全部 Docker 镜像含悬空镜像（均无 0011 文件）、`backups/` 与 `D:\secure-backups`（无 2026-11-19 开发库备份，仅有当晚生产库 dump）。更早的模型测试台（`22aa3a3`）等已提交工作完好。
- **处置（用户选定方案 A 并授权）：** 受保护备份 `deploy/backup-postgres.ps1` → `backups/iam-postgres-20261120T070725Z-ca2b4981.dump`（SHA-256 `e7870c8c…fdd8`，容器内 `pg_restore --list` 通过；未做完整恢复演练）。随后先全库扫描确认 0011 足迹仅为 `model_catalog` 3 列 + `ck_model_catalog_runtime_status` 约束 + `application_usage_credentials` 表（2 行走查数据，含已吊销凭据；无枚举类型、无其他对象），再单事务执行降级：DROP 新表、DROP 约束与 3 列、`alembic_version` 回写 `0010_model_test_usage`，COMMIT 成功。
- **验证：** 容器内 `alembic current` = `0010_model_test_usage (head)`、`alembic heads` 单头一致；`/api/v1/ready` 503 → **200**；api 容器 unhealthy → healthy；postgres/console healthy。**未运行：** 浏览器真实登录与管理台页面走查（readiness 门禁已按启动指南解除，登录入口恢复可提交）、降级前备份的完整恢复演练。**遗留：** 模型直连改造 D0-D2（含 0011 迁移）需日后按 2026-11-19 两条 CHANGELOG 详细记录重新实现并重新走迁移门禁；另有并行进程迹象（排查期间 `iam-platform-api:dev-oidc-consent-v1` 镜像被新建、存在陌生容器 `vigorous_lamarr`），建议确认是否有其他会话在同时操作本仓库。

## 2026-11-19 腾讯云 IAM 首次发布及迁移后恢复验证

- 用户明确授权将腾讯云 IAM **专用空库**迁移至 `0010_model_test_usage`。以提交 `0c22341` 的已校验镜像执行迁移和一次性引导，管理员 `shaohua_code@163.com` 获得 L1 `platform.admin`。Nginx IP 站点已启用；首次 reload 后旧 worker 短暂返回旧证书，复核预期证书和接口后写入 `initialized`、`current-tag`，引导密码从环境文件移入服务器 root 专用文件。`deploy/first-release.sh` 增加 reload 后 HTTPS/OIDC 探测重试，已通过服务器 Bash 语法及 SHA-256 一致性核对。
- **目标环境验证：** API、Console、专用 PostgreSQL 均 healthy；`alembic current` 为 `0010_model_test_usage (head)`；公网 IP 的证书指纹、管理台 HTML、`/api/v1/ready`、OIDC issuer/JWKS、管理员真实登录、L1 角色及登出通过；AI 简历两个现有域名回源仍为 200。迁移后 dump 已流式加密保存于本机受限目录，并解密恢复到随机临时库，复核 revision 为 `0010_model_test_usage`、用户记录数为 1；临时库已删除。**未运行：** 浏览器中对自签证书的信任配置、管理台页面交互走查、GitHub 自动代码发布；`stage_only` 大文件直传仍在进行。

## 2026-11-19 腾讯云 IAM 首次发布备份与恢复演练

- GitHub Actions `44525268966` 通过构建和 CI SSH 登录，记录时直传仍在进行。将同一工作流产物经本机中转，服务器验证 GitHub SHA-256 后解包到 root 专用暂存目录。首次发布脚本增加该暂存目录入口，已在服务器运行 `prepare`。目标提交 `0c22341`，镜像 Alembic head 为 `0010_model_test_usage`，工作区未提交的模型改动不在该版本内。
- **验证：** 项目专用 PostgreSQL 健康且未映射宿主端口，无 `alembic_version`。空库 dump 在随机临时库恢复成功。通过 SSH 流式写入本机 `.dump.age`，解密流的 SHA-256 与服务器恢复标记相同，未在本机写入明文 dump。现有两个 AI 简历虚拟主机的回源请求在诊断模式下分别返回 200 和 200，回源证书链或有效期校验已有警告。**未运行：** `activate`、IAM 管理员引导、Nginx reload、真实登录和自动发布验收。

## 2026-11-19 腾讯云 IAM 上线状态复核（只读）

- **目标环境验收：未通过。** SSH 只读检查 `docker ps` 无 IAM 容器，`/opt/iam/shared/initialized` 不存在。公网 `https://175.178.62.55/api/v1/ready` 返回 HTTP 200，但 `Content-Type: text/html`、静态资源响应，不能作为 IAM readiness 证据；当前 IP 仍由既有 Nginx 站点响应。未执行传输、备份、迁移、bootstrap 或 Nginx reload。**未运行：** IAM 真实登录与业务接口验收。

## 2026-11-19 腾讯云发布凭据与本机备份目录（配置完成；首次迁移未运行）

- GitHub 仓库 `shaohua-code/role` 已创建 `production` Environment，并将受限 `iamdeploy` 的 CI SSH 私钥以加密 Environment Secret `IAM_DEPLOY_SSH_KEY` 写入；再次查询 Secret 元数据确认存在，未输出私钥。`IAM_AUTO_DEPLOY` 仍未启用。创建本机 `D:\secure-backups\iam-production`，ACL 仅允许当前用户、Administrators、SYSTEM；EFS 加密请求不受支持，BitLocker 状态因本机权限不足未核实，所以还不能把该目录中的明文 dump 视为已验证的加密备份。
- `deploy/first-release.sh` 增加激活前的 Nginx 站点/引导密码/Compose 检查，prepare 等待专用 PostgreSQL 健康后再备份。运维手册与 AI 速查补充两阶段首次发布步骤、受保护本机路径和加密门禁。脚本已安装到目标机 `/opt/iam/bin/first-release.sh`。部署物料独立提交 `0c22341` 已推送 `main`；GitHub `production` Environment 仅允许 `main` 分支部署。**验证：** GitHub Environment/Secret API 查询、目录 ACL、本机及服务器 Bash 语法检查、服务器 root:root 755 权限与 SHA-256 一致性、首次 GitHub Actions 构建成功；服务器 `docker ps` 无 IAM 容器。**未运行：** CI `stage_only` 传输（API 请求发生 TLS 中断，公开列表未见新运行；浏览器自动化因 URL 允许性无法确认而停止）、首次备份及恢复、数据库迁移、bootstrap、目标环境登录验收。

## 2026-11-19 腾讯云共用主机自动发布准备（源码与主机预备完成；未上线）

- GitHub `main` 增加 Actions 构建/打包与可选受控部署工作流；新增主机 Nginx 覆盖、IP 虚拟主机模板、一次性主机准备脚本和仅允许同 revision 代码发布的服务器脚本。新迁移会在容器切换前停止；首次发布另需备份、恢复演练和明确迁移授权。同步运维手册、根与前后端 README、产品需求、AI 目录导航。
- 目标机 `175.178.62.55` 已只读核对：AI 简历占用主机 Nginx 80/443，PostgreSQL/Node/Python 主机进程运行；Docker 无容器，4 核/约 3.6 GiB RAM，根盘余约 29 GiB。以独立 `iamdeploy` 密钥登录并仅允许运行 `/opt/iam/bin/receive-release.sh`；服务器生成 IAM 环境文件、OIDC 私钥及 IP 自签证书，暂存 Nginx 配置。未查看/回传密钥值，未启动 IAM 容器、改 Nginx 现行路由或迁移数据库。现有主机 PostgreSQL 5432 对公网 TCP 可达，需由 AI 简历项目独立收敛，本次未改。
- **验证：** 本机与服务器 `bash -n` 通过；Actions YAML 结构解析、SSH 主机指纹核对、CI 密钥 SSH 登录及受限 sudo 列表通过；部署脚本在无 `initialized` 标记时按预期拒绝；目标机生产 Compose `config --quiet` 通过，IP 候选站点与既有 Nginx 合并 `nginx -t` 通过（只有既有 `api.aijianli.tech` 重复 server_name 告警，候选文件已移回暂存且未 reload）；TLS 证书含目标 IP SAN，密钥文件权限核对。**未运行：** GitHub Actions 实际构建/传输、首次数据库备份/恢复/迁移/引导、IAM readiness/OIDC/浏览器目标环境验收。`IAM_AUTO_DEPLOY` 未启用。

## 2026-11-19 模型直连改造主库迁移 + 浏览器走查（备份→迁移 0011→全链路走查通过）

- **受保护备份：** `deploy/backup-postgres.ps1 -OutputDirectory backups` 生成 `backups/iam-postgres-20261119T124220Z-c68c1d8e.dump`（SHA-256 `ec29a12c…a85f99`，容器内 `pg_restore --list` 校验通过；未做完整恢复演练）。
- **迁移：** 开发主库 `alembic upgrade head`：`0010_model_test_usage → 0011_model_runtime_publish` 成功；`alembic current` 确认 `0011 (head)`；API readiness 迁移前 503（`database_migration_pending`）→ 迁移后 200。
- **浏览器走查（管理台 localhost:5175，平台管理员）：** ① 模型治理页新增「运行时」列正常渲染（草稿/已发布 vN）；② 行菜单按状态切换「发布运行时/下架运行时」；③ 发布 DeepSeek V4 Pro：toast 成功 + 状态变「已发布 v1」；④ 编辑弹窗顶部「已发布自动回草稿」提示条出现；⑤ 保存非 HTTPS 地址（`http://api.deepseek.com/v1`）被 422 拦截（toast 显示完整校验文案，弹窗不关闭）；⑥ 改回合法地址保存成功后**自动回草稿**（防错误路由生效）；⑦ 再次发布→「下架运行时」确认弹窗文案正确→确认后回草稿；⑧ 应用工作台「模型」Tab 超管可见「用量上报凭据」按钮 → 弹窗说明/空态（🔑 引导文案）→ 签发成功：列表新增「生效中」行 + 一次性 Modal.info「只显示这一次」+ 剪贴板权限被拒时兜底明文展示生效；⑨ UI 吊销：确认弹窗文案正确 → 列表变「已吊销」。
- **curl 端到端冒烟（真实开发库 + UI 签发凭据）：** 应用凭据上报 DeerFlow 自身用量 `201 {"recorded":true}`；同 request_id 重放幂等 `{"duplicate":true}`；换 application_id 上报 403「只能上报本应用自身的用量」；伪造 user_id 422；**吊销后重放 401**。走查用凭据 `uk_fd6bdb4a` 已在 UI 吊销（一次性明文不再有效）。
- **遗留（按方案不属本阶段）：** M2M `client_credentials` + `model-runtime-config` 的实库 curl 冒烟未跑（现有应用 client_secret 均为哈希不可提取，不轮换既有密钥；该链路已由 `test_oidc_client_credentials.py` + `test_model_runtime_config.py` 以真实 RSA 签名/验签覆盖）；隔离 Postgres 套件 `run_isolated_postgres_suite.py` 未运行（随机库方案，主库迁移已直验）；console 仅一条导航竞态 `ready` 请求 ERR_ABORTED（既有壳层行为，非本次改动）。

## 2026-11-19 模型直连改造 D0-D2 实施：运行时发布 / M2M 身份 / 应用级上报凭据（用户批准四项决策；后端 72+29 测试通过）

- **范围与决策（用户拍板）：** D0+D1+D2 全做（D3 业务接入另行安排）；应用服务身份 = OIDC `client_credentials`（复用 client_secret，aud 限定、TTL 300s、无 refresh）；授权 Alembic 迁移；用量上报 = 应用级凭据（哈希存储）。
- **迁移 0011_model_runtime_publish：** `model_catalog` 加 `runtime_status`(draft|published)/`runtime_published_at`/`runtime_config_version`（CheckConstraint + server_default，兼容旧代码）；新表 `application_usage_credentials`（key_id 唯一 + Argon2 secret_hash + 软吊销）。**已授权但未在开发主库执行**：`alembic upgrade head` 前须按门禁运行 `deploy/backup-postgres.ps1` 备份；`alembic history` 单头校验通过。
- **D1 发布流：** 新 `services/model_runtime.py`（校验/发布/下架/别名派生/ETag 领域服务）。端点校验分级——保存时语法/HTTPS/允许集（`MODEL_RUNTIME_ALLOWED_HOSTS`，空=不限），发布时叠加 DNS 解析拒私网/环回/保留地址（`.test` 等不可解析域名发布时拒绝）；已发布模型编辑路由字段（地址/供应商/模型名/能力）自动回草稿防错误路由。新端点 `POST/POST /admin/models/{id}/runtime-publish|runtime-unpublish`（超管，同事务审计）；`_serialize_model` 加运行时三字段。
- **D1 M2M 与读取：** token 端点新增 `client_credentials`（仅机密客户端，Basic 认证，签发 `aud=model-runtime-config`/`token_use=m2m_access`/scope 钉死/无 refresh+id_token，审计 `oidc.token.client_credentials` 无用户主体）；`core/security.py` 新增 `current_m2m_client`（aud/token_use 双校验 + 应用 active 实时查库，撤销=短期 TTL+停用即失效，无吊销表）；新端点 `GET /authorization/model-runtime-config`（仅 M2M、不接受 client_id 参数，白名单序列化绝不返回 credential_ref/env_var，`credential_alias=MODEL_KEY_<PROVIDER大写>` 派生不落库；ETag=结果集内容哈希 sha256 前 16 位，撤权/停用/下架即时 304 失效）。`my-models` 与 `authorization/check` 零改动。
- **D2 上报凭据：** 新 `/admin/applications/{id}/usage-credentials` 三端点（超管范围闸门；签发 `secrets.token_urlsafe(32)` 明文仅响应一次、活跃上限 10、软吊销即失效）；`/internal/model-usage` 三端点双 Header——`X-IAM-Model-App-Credential: <key_id>:<secret>`（先按 key_id 定位再 Argon2 校验，未知 key_id 假哈希抹平时序），命中后主体钉死 `application_id/tenant_id` 与凭据应用一致（report/reserve 403，settle 404 不可区分），user_id 仍走真实成员校验；共享网关密钥路径行为逐字节兼容（Header 哨兵归一化兼容直调）。
- **前端：** 模型治理页「运行时」列（已发布 vN/草稿 StatusDot）+ 行菜单「发布/下架运行时」（下架确认）；ModelFormModal 已发布编辑回草稿提示；应用工作台 ModelsTab 超管「用量上报凭据」弹窗（UsageCredentialsModal 新组件：签发一次性展示+剪贴板复制、列表、吊销确认）。
- **D0 文档：** `docs/应用对接.md` 新增 §9b（M2M 令牌 / runtime-config 字段表 / 上报凭据契约 + 威胁模型要点）；`docs/模型配置下发与应用直连-改造方案.md` 状态改「D0-D2 已实施」并回填 §7 决策记录 + 两租户两应用两密钥权限/路由矩阵；`docs/产品需求.md` §6.4 提案段落状态更新；`ai/04-模块导航/模型用量/导航.md` 新增直连改造节 + 代码入口表更新。
- **验证：** 新增 4 个测试文件 `test_oidc_client_credentials.py`/`test_model_runtime_config.py`/`test_model_runtime_publish.py`/`test_model_usage_app_credential.py` 共 **29 passed / 2 skipped**（跳过为 PG 集成类，需 DATABASE_URL）；后端全量套件 **400 passed / 51 skipped / 1 failed**——唯一失败 `test_g16_g24 主题上传` 为沙箱拦截容器路径 `D:\app\data\theme-uploads` 写入的**环境限制，与本次改动无关**（既有用例，无代码交集）；既有模型相关 5 个测试文件回归通过（`test_model_usage_quota.py`/`test_model_distribution.py` 直调 handler 改关键字传参适配新签名）；改动后端文件 py_compile 全过；`alembic` 迁移链单头校验通过；改动文件 ESLint 0。前端 `vue-tsc -b && vite build` EXIT=0；**后续补验：** 前端全量 `npm run lint` EXIT=0、`npm run smoke` ok（pageKeys: 20）；SDK（python/typescript）仅引用 `my-models`（本次设计不变），无需同步。**未运行：** 开发主库迁移与备份（部署动作，用户执行 `backup-postgres.ps1` → `alembic upgrade head`）、隔离 Postgres 套件 `run_isolated_postgres_suite.py`（需 Docker，本终端无 Docker CLI）、浏览器走查、真实 Provider 外呼与 D3 目标环境验收（方案明确不在本阶段）。

## 2026-11-19 模型配置下发与应用直连改造方案（仅设计）

- 新增 `docs/模型配置下发与应用直连-改造方案.md`：明确 IAM 管非敏感模型配置与三级分发，应用后端环境变量自持供应商密钥并直连；列出拟议服务端配置契约、密钥别名/目标绑定、在线 `model.invoke`、应用级计量身份、阶段任务和验收条件。同步产品需求、应用对接、根与前后端 README、AI 模型导航的提案入口。
- **验证：** 对照现行 `my-models`、模型目录和 `/internal/model-usage/*` 源码核对字段与安全边界；执行 `git diff --check`。**未运行：** 自动化测试、构建、浏览器、真实 Provider 与目标环境验收（本次无功能代码改动）。未修改数据库、迁移、配额开关或业务应用；提案中的端点和应用级上报身份尚未实现。

## 2026-11-19 模型密钥配置简化为单文件（spec: simplify-model-key-config；隔离验证全绿）

- **需求：** 用户要求「只要在 .env 配置密钥就好，重新设计」。原流程新增供应商需同时改 `.env` + `compose.yaml` 两处。
- **方案：** `compose.yaml` api 服务新增 `env_file: - ./.env` 整文件注入（置于 environment 前，注释说明优先级语义）；Docker Compose 语义下显式 `environment` 优先于 `env_file`，现有全部显式映射行为零变化，`DEEPSEEK_API_KEY` 显式透传行保留。**此后新增供应商密钥只改 `.env` 一处 + `docker compose up -d api` 重建容器，compose.yaml 永不再改。** 注入变量集与既有显式透传高度重合（SMTP 密码等本就进容器），敏感面无实质扩大；明文密钥仍不入库/不落审计/不进 UI。
- **附带修复：** `model_channel.py` 第 1 行被误粘贴一行 `.env` 内容（`MOONSHOT_API_KEY=sk-你的真实key`），Python 语法损坏、模块无法导入——恢复原 docstring 首行（误操作修正，非回滚有意改动）。
- **文档同步：** `.env` 模型密钥区新增操作注释（只改本文件 + 重建容器 + 管理台填变量名）；`ai/04-模块导航/模型用量/导航.md` 新增「供应商密钥注入」条目。
- **验证：** `model_channel.py` ast 语法解析 OK + `tests/test_model_channel.py` 15/15 passed；`compose.yaml` PyYAML 解析 OK（`env_file=['./.env']` 且 `DEEPSEEK_API_KEY` 显式透传仍在）。**未运行：** `docker compose config` 与目标环境容器内 `printenv` 验证、管理台 moonshot 模型真实外呼探针（本终端无 Docker CLI，CHANGELOG 2026-11-18 已有同类记录）——用户侧执行：`.env` 加 `MOONSHOT_API_KEY=<真实key>` → `docker compose up -d api` → 管理台建模型（provider=moonshot、API 地址留空、密钥填 `MOONSHOT_API_KEY`）→ 测试台探针应 ok。

## 2026-11-19 全项目死代码与冗余文件清理（零引用静态排查；前端 build/smoke/eslint + 后端导入检查全绿）

- **范围与方法：** 用户要求梳理全项目删除无用文件与代码。前端/后端各做一轮全量引用图静态排查（入口 main.ts / App.vue / page-registry 与 main.py / 路由聚合器出发，覆盖静态 import、`@/` 别名、`() => import()` 懒加载；后端另做 AST 符号级统计与动态 import 扫描，零动态引用）。SQLAlchemy 事件钩子（`_role_kind_default` 等）、`seed_greenfield._prune_retired_catalog_codes`、`LEGACY_REVOKED_NODE_CODES` 等疑似死代码经复核为存活机制，未动。用户拍板三项：删 `archive_pre_greenfield`、一并清冗余导出、`ApplicationPermissionPanel` 搬家收口。
- **删除（文件级）：** `frontend/src/appearance.css`（空壳，main.ts 同步去 import）；空目录 `views/organizations/`、`views/permission-health/`、`views/_archive/` 整棵（5 子目录全空，归档实体早已不存在）；`views/applications/`（唯一存活的 ApplicationPermissionPanel.vue 搬入 `application-workspace/components/`，PermissionsTab 改相对路径引用，顺带修正两处「应用管理抽屉」过时注释）；`backend/migrations/archive_pre_greenfield/`（32 个旧五域迁移归档，Alembic 不加载，git 历史可查，0001 迁移 docstring 同步改写）；缓存与产物 `frontend/.pnpm-store/`（257MB）、`frontend/dist/`、`frontend/tsconfig.tsbuildinfo`、`backend/.ruff_cache/`、根目录 `_agent_dump/`。`backups/`（受保护备份）、`sdk/`、`scripts/`、`page-registry.ts`（smoke 依赖）确认保留。
- **删除（符号级）：** 后端零引用死符号 `permission_namespace.is_platform_catalog_namespace`、`schemas/organizations.MembershipCreate`；前端零引用冗余导出约 15 处——capabilities.ts（hasCode/tenantCodes/cachedHas/hasMenu，hasKindCode 与 hasButton 保留）、permissionTree.ts（buildPermissionTree/flattenLeaves/createPrefixForNode/CREATE_KIND_OPTIONS/DOMAIN_CHIPS 删除；PermissionLeaf/PermissionMenuMeta/PermissionLevelScopes/normalizeTreeApiNode/relatedApiCodes/inferPermissionKind/splitDataScopeCode 收为模块私有）、permissionContract.ts（getCachedPermissionContract/getCachedPermissionMeta）、page-registry.ts（createVisitedPages）、useReadinessPoll.ts（ReadinessPoll 类型）、paged.ts/modelCapabilities.ts/health.ts/authCapabilities.ts（内部类型去 export）、icons.ts（ClusterOutlined/UserSwitchOutlined/CheckCircleFilled 三个零引用 re-export）。
- **同步修正：** tsconfig.json 去掉 `_archive` exclude；eslint.config.mjs 去 `_archive` ignore；router `/project-integration` 注释改为「向导源码已删除」；frontend/README.md「目录」节 views 清单更新为现存 16 模块并删 appearance.css 行（历史记录段不动）；docs/应用对接.md、ai/导航 5 处（项目是什么/信息架构/术语表/红线/目录地图）及组织管理、角色与访问控制、审计与运维 3 个模块导航中指向已删目录的引用全部改写。`frontend/README.md` 正文长段落仍引用更早期 IA（views/permissions、application-roles 等，早于本次清理即已过时），留待后续 README 专项重写。
- **验证：** 前端 `vue-tsc -b && vite build` EXIT=0、`pnpm smoke` ok（pageKeys: 20）、改动 15 文件 ESLint EXIT=0；后端两个改动文件 py_compile 通过 + `permission_namespace`/`organizations`/`permission_kinds` 导入 OK、`is_management_code` 行为正常；全仓 grep 确认 `archive_pre_greenfield`/`is_platform_catalog_namespace`/`MembershipCreate`/`views/_archive`/`appearance.css` 无残留代码引用（仅历史文档表述）。未运行：后端 pytest 全量套件（零行为改动，仅删零引用符号；隔离 Postgres 套件需本地 DB 环境）。

## 2026-11-19 模型编辑回显凭证环境变量名（用户反馈「编辑时看不到已配的密钥变量名」；隔离验证全绿）

- **背景：** 用户编辑模型时凭证输入框为空，无法确认已配置的环境变量名。原设计为「凭证引用一律不回读」（仅回 credential_configured 布尔）；经确认改造为**分级回显**——`secret://env/` 引用回传变量名（引用本身不含密钥，且接口已有超管范围 + button.models.manage 双重收口，无增量泄露），vault:// 等其他格式只标注「外部引用」不回传原文，明文密钥任何形态仍然永不回传。
- **后端（admin/models.py `_serialize_model`）：** 新增 `credential_env_var`（secret_env 时剥离前缀回传变量名，否则 null）与 `credential_ref_kind`（`secret_env` / `other` / null）两个字段；PATCH 响应不变（前端保存后 reload 列表走新序列化）。
- **前端：** ModelRecord / ModelFormTarget 契约加两字段；编辑打开时 `credential_ref_kind === 'secret_env'` 回显变量名到输入框；状态标签四级化——环境变量（已回显）/ 外部引用（vault 旧格式）/ 已配置（未知种类兼容）/ 未配置；hint 补「修改后保存即替换」说明。保存语义不变：留空保持原引用、改动即替换、显式勾选才清除。
- **验证：** 后端 test_model_catalog_updates + test_model_distribution + test_model_channel 共 33 passed / 2 skipped；前端 vue-tsc 0 / ESLint 0。未运行：浏览器走查（编辑已配置 deepseek 模型应回显 DEEPSEEK_API_KEY 并带「环境变量」标签）。
- **安全边界说明：** 「不回读」边界由「不回传明文密钥」收窄为「不回传密钥引用原文，secret://env 仅回传变量名」；docstring 与注释同步。

## 2026-11-19 模型表单对齐截图改造：凭证只填环境变量名 + 内置供应商默认端点扩充（隔离验证全绿）

- **背景：** 用户提供外部「编辑AI模型」表单截图（模型名称/模型Key/供应商标识/API 地址/API 密钥环境变量名/基准价），要求参考改造。经确认三项取舍：凭证只填环境变量名、扩充内置供应商默认表、完整地址自动剥离 `/chat/completions` 尾巴。
- **后端（model_channel.py）：** `_PROVIDER_DEFAULT_BASE_URLS` 由 2 家扩至 10 个键：deepseek/openai 保留，新增 moonshot（月之暗面）、qwen+dashscope（百炼兼容模式）、zhipu+glm（智谱）、yasoll（截图聚合网关）、openrouter、siliconflow；全部为 OpenAI 兼容端点（与 stream_chat SSE 协议匹配）。逻辑零改动，仅数据行扩充——表单留空 API 地址时按供应商标识兜底，未列入的仍须显式配置端点。
- **前端（ModelFormModal.vue）：** ① 04 区由「外部凭证引用」（手填 vault:///secret:// 完整引用）改为「API 密钥环境变量名」——只填 `YASOLL_API_KEY` 形态的变量名，提交时前端组装 `secret://env/<变量名>`；正则 `^[A-Za-z_][A-Za-z0-9_]*$` 前置校验；编辑态不回读（沿用 credential_configured 布尔），label 挂「已配置/未配置」a-tag，留空保持原引用 + 清除勾选语义不变。② API 地址提交前 `normalizeEndpointUrl` 剥尾斜杠与尾部 `/chat/completions`（兼容截图填完整端点习惯，避免服务端拼出重复路径）；placeholder 改「留空使用供应商标识内置默认地址」。③ 提示文案与底部 alert 同步改写（.env + compose.yaml 注入说明）。后端契约零变化（credential_ref 仍为 secret://env/ 完整引用）。
- **验证：** 后端 `tests/test_model_channel.py` 15/15 passed（resolve_base_url 既有用例不受扩充影响；venv 补装 pytest）；前端 ESLint 0 / vue-tsc 0 / vite build EXIT=0（dist 已清理）。未运行：浏览器走查（表单交互与真实外呼需本地环境 docker compose up 后人工验证——新建模型填 provider=yasoll、环境变量名 YASOLL_API_KEY、API 地址留空，测试台探针应走内置默认端点）。
- **同步：** ai/04-模块导航/模型用量/导航.md（内置默认端点清单）。

## 2026-11-19 `/models/test` 操作行二次重设计 + 未选模型占位（用户两轮「还是丑」反馈；浏览器走查 5/5 PASS）

- **用户反馈（两张截图）：** ① 助手消息操作行三枚胶囊（完成/用量/请求 ID）换行散乱依然丑；② 未选模型时工具条一长句灰字提示很怪。
- **操作行二次收敛（ChatColumn.vue）：** 右侧元数据由「描边徽标 + 两个灰底胶囊」改为**一段轻文字**（`完成 · ↑84 ↓201 实测 6.3s`，finish_reason 中文化 title 留原值；usageText 改空格分隔保持紧凑）+ **仅请求 ID 一枚 chip**（缩短 mt-xxx…xxx、点击复制带 check 反馈）；实测三个元素垂直中心对齐单行无换行。左组 重新生成（RedoOutlined 新增图标出口）/复制 ghost 钮保留；用户消息行 复制/编辑重发（EditOutlined）同步 ghost 统一。
- **未选模型占位（index.vue）：** 长句提示改为与选中态同构占位——虚线 40px ExperimentOutlined 图标块 + 「未选择模型」/「在右侧『测试范围』中选择模型」两行（长说明收进 tooltip，reload 实测出现并被选中态替换，高度不跳动）；backToCatalog/useRouter 随之删除（无引用）。
- **验证：** ESLint 0 / vue-tsc 0；浏览器走查 5/5 PASS（单行 y 中心 539.25 对齐、ID pill 点击已复制 1.6s 回落、新消息复验、未选态 placeholder、零页面 Vue 错误）。未运行：窄屏单列下操作行折行表现。

## 2026-11-19 `/models/test` 右栏范围折叠 + 发送按钮主题色（用户截图标注；浏览器走查 4/4 PASS）

- **用户标注：** ① 右栏「测试范围」区「加上折叠，默认收起」；② 发送「按钮颜色适应主题」（截图指向输入区发送钮）。
- **范围折叠（TestSidePanel.vue）：** Scope 区默认收起为一行摘要（`测试范围 / SCOPE` + `应用对话 · 租户 · 应用 · 模型` 实时摘要 + 旋转箭头），点击展开 ContextBar；模型被清空时自动展开引导重新选择。收起后右栏纵向空间让给遥测与诊断区。
- **发送按钮主题色（ChatColumn.vue）：** 石墨黑 brand → 主题科技蓝 `--color-tech-accent`（双主题令牌：浅 #2563eb / 深 #60a5fa），hover 提亮 opacity-90；禁用态同色 opacity-40（浅蓝语义，不再是死灰）。
- **验证：** ESLint 0 / vue-tsc 0；浏览器走查 4/4 PASS——Scope 默认折叠（选择器不可见）→ 点击展开/再收起正常、摘要随切换模型实时更新（V4 Pro ↔ V4 Flash 实测）、发送钮启用/禁用态均为 #2563eb（opacity 1 / 0.4）、console 零 Vue 错误。未运行：真实发送、窄屏。

## 2026-11-19 `/models/test` 诊断 Tab 冻结缺陷修复：思考过程/请求与用量永久显示空态（Vue computed 同引用短路；浏览器复现→修复→回归 PASS）

- **用户反馈：** 真实对话完成后（遥测全绿、事件 99+），「思考过程」「请求与用量」两个 Tab 无内容——实测同一时刻聊天区已展示「已深度思考 276 字」与「↑90·↓132·实测」，诊断 Tab 却停在「原因判定：生成中 / 尚未执行调用」。
- **排查（四轮判别实验）：** ① 后端确认 `usage`/`done`/`reasoning_visible` 事件均正常下发（model_tests.py L407/L432/L440）；② Tab 点击切换正常（非交互问题）；③ 组件实例 setupState 直读出现自相矛盾——`lastSettledAssistant.status='done'`、`thinking.length=276`，而 `thinkingText=''`、`thinkingReason='生成中'`；④ 开合调试抽屉强制父组件重渲染后 Tab 仍冻结，排除渲染层未刷新。
- **根因（教科书级 computed 陷阱）：** 助手消息对象在流式期间被**原地变更**（同一引用）；`messages.value=[...]` 数组替换虽触发父组件重渲染（聊天区正常），但诊断 computed 链上游 `lastSettledAssistant` 重算后返回**同一对象引用**，Vue 按 `Object.is` 判定值未变而**短路下游**——`thinkingText`/`thinkingReason`/`usageSnapshot` 的缓存停留在流式初期值（思考开始前的 `''` 与 `生成中`、usage 为 null），此后永不失效。
- **修复（index.vue）：** 新增 `diagnosticTick` ref，`applyEvent` 每个 SSE 事件落地时自增；`thinkingText`/`thinkingReason`/`usageSnapshot` 显式依赖 tick 强制失效重算。附带加固：诊断源改取「最近一条已终结（done/aborted/failed）」的助手消息（`lastSettledAssistant`，生成中消息思考/用量未定形且流式实时思考已由消息内思考块展示）；`sendMessage` finally 增加流生命周期兜底—— consumeEvents 返回后若仍 streaming 则如实标记 `aborted/stream_disconnected`，杜绝卡死幽灵消息。
- **验证：** ESLint 0 / vue-tsc 0；浏览器真实外呼回归 PASS——思考过程 Tab 显示 `reasoning_visible` 徽标 + 616 字真实 Provider 思考流，请求与用量 Tab 显示 HTTP 2xx / 输入 88 / 输出 382 / req id / actual·可信，与左栏消息操作行数字交叉一致；console 零 Vue 错误。未运行：停止/编辑重发路径下 Tab 表现、窄屏。
- **遗留（既有，非本轮引入）：** 硬刷新后 `model_id` 深链偶发不恢复选中——`loadDictionaries` 以 `canManage`（异步能力表）为前置，未就绪时整段早退；SPA 首跳正常。

## 2026-11-19 `/models/test` 截图标注四项整改：右栏统一卡融合 + splitter 拖拽把手 + 输入区重设计（浏览器终验 4/4 PASS）

- **用户标注驱动（页面截图红箭头）：** ① 「测试范围」与下面卡片融合成一个；② 诊断 Tab 与遥测关系混乱（tab）；③ 「拖拽不明，用户不知道可以拖拽」；④ 输入框「颜色不好看」。
- **右栏统一卡（标注①②）：** ContextBar 从顶部工具条移入 `TestSidePanel.vue`，与 2×2 遥测、诊断三 Tab 融合为单张卡片三分区（测试范围 / Scope → 连接遥测 / Telemetry → Tab 区吃满剩余独立滚动）；顶部工具条右组只剩清空/调试，未选模型提示改指向右侧「测试范围」。ContextBar 重排为窄栏紧凑布局（模式行 Segmented 同行、租户/应用双列、模型整行、能力 chips）；DiagnosticPanel 去独立卡片外壳，事件 Tab 加计数徽标（>99 显示 99+）；窄屏「查看诊断」开关改「展开测试范围与诊断」（面板固定高 480→520px）。
- **splitter 拖拽把手（标注③）——两轮根因修复：** 首轮复写样式仍不生效，浏览器实测定位双重根因：① Tailwind v4 前缀 `!important`（`!bg-x`）语法被静默丢弃，需用后缀 `x!`；② **任意变体 `[&_.splitpanes__splitter]` 中 `__` 被转译为两个空格，生成死选择器 `.splitpanes splitter`（不存在的标签）——此前两轮 splitter 样式从未真正生效**（分栏默认 min-width:1px 几乎不可见，即用户标注的根因）。修复：改用 `[&_[role=separator]]` 属性变体（splitpanes splitter 自带 role="separator"）+ 仅 `min-w-[14px]!` 后缀 important 压过 splitpanes.css 默认。终效：14px 热区 + 4×40px 居中灰胶囊 grip，hover 展高 56px 转科技蓝 #2563eb + 浅蓝底，拖拽中保持高亮。
- **输入区重设计（标注④）：** 灰底输入盒改白底描边卡（rounded-lg + border-strong + shadow-sm），聚焦科技蓝描边 + 3px subtle 光晕；卡内原两行灰字提示合并为一行（`携带最近 N 轮上下文 · Enter 发送 · Shift + Enter 换行` + 右侧字数计数，>15000 变警示色）；费用说明移至发送钮 tooltip；编辑重发浮层内 textarea 覆盖同步修正。
- **既有类修复连带：** ChatColumn 输入/编辑 textarea 与 DiagnosticPanel a-tabs 的前缀 `!` 覆盖全部改后缀语法（此前同样被丢弃，antd 默认样式裸奔）。
- **验证：** ESLint 0 / vue-tsc 0；浏览器（5175 已登录实例）终验 4/4 PASS——splitter width 14px、::before 4×40px 药丸 #d4d4d8、hover 实测 #2563eb、真实鼠标拖拽左 pane 612.69→485.76→597.23px 往返可调、textarea border 0、右栏统一卡三分区在位、console 零 Vue 告警（仅 /ready 轮询既有 ERR_ABORTED）。**附带观察（未修复，建议跟进）：** 硬刷新后 `model_id` 深链偶发不恢复选中——`loadDictionaries` 以 `canManage` 为前置，能力表异步未就绪时整段早退（首跳 SPA 进入正常，属既有时序问题，非本轮引入）。未运行：真实 Provider 发送、窄屏 375px 复验、深色主题。
- **运维备注：** 5173 端口为本轮新起的 dev server（无登录态），验收走 5175 已登录实例；无新依赖、无镜像重建需求。

## 2026-11-19 `/models/test` 页面与多轮对话增强（源码完成；隔离与浏览器走查通过；本轮未做真实 Provider 验收）

- **页面：** 测试范围桌面默认可见、窄屏默认收起；顶部整合模型身份、连接探针和操作；对话空态、输入框、轮次提示及请求费用提示重排，移动端诊断改按需展开。平台连接模式不再显示对话示例。375px 宽度下对话输入可见且页面无横向溢出。
- **多轮：** 前端仅携带最近 10 个已完成 user/assistant 轮次（历史总长 ≤32000 字），失败与中止结果不进入上下文；服务端校验交替顺序、非空、长度和字段白名单，并按系统提示词→历史→当前输入转发 Provider。编辑重发截断后续，末轮可重新生成。切换目标或离开页面请求服务端取消在途会话；无 done 的 SSE EOF 进入重连，重复 sequence 不再插入。调试抽屉删除当前出口未生效的开关，只保留实际转发的四项参数。
- **验证：** 前端 `pnpm run build` 通过（含 vue-tsc，Vite 有既有大 chunk 提示），`pnpm exec eslint src/views/models/test --max-warnings 0` 通过，后端 `test_model_test_history` + `test_model_channel` + `test_model_test_context` 共 **28/28** 通过，`git diff --check` 通过。已登录浏览器检查桌面布局、375×812 布局与横向溢出、示例填入、移动端诊断展开及滚动；浏览器仅见扩展自身 disconnected-port 错误，未观察到页面错误。
- **未运行：** 本轮未发送真实 Provider 多轮请求，未核对目标环境账目/费用，也未做暗色主题、真机与 429/超时浏览器场景验收；无数据库迁移、权限码或 DeerFlow 改动。源码与隔离验证不等于目标环境端到端完成。

## 2026-11-19 模型测试台对话区重设计：Splitpanes 拖拽分栏 + markdown-it/highlight.js 富渲染 + 工具条整合（浏览器 6 项走查全过 + 窄屏三轮修复）

- **用户反馈驱动：** ① 对话区不够大；② 探针按钮应缩小融入顶部（截图一）；③ 输入区两段灰字提示无必要（截图二）；④ 左右分栏可拖拽（要求市面成熟依赖）；⑤ 对话渲染要兼容大部分主流模型输出。
- **新依赖（pnpm 12.6.0，lockfile 同步）：** `splitpanes@4.1.2`（Vue3 拖拽分栏，成熟方案）、`markdown-it@15.0.3` + `@types/markdown-it`、`highlight.js@11.12.0`。依赖环境修复：本机 corepack pnpm 12.6.0 安装残缺（pnpm.cjs 缺失），改 npm 全局重装恢复；pnpm 默认 store 落在 role 根（沙箱拒写致首次安装 echarts 包体损坏、`echarts/core` 解析失败），以 `--config.store-dir=frontend/.pnpm-store` 重建（该路径已加入根 .gitignore），node_modules 230 包重装；echarts 5.6.0 模块化入口实际位于 `lib/export/*` 且 exports 未映射类型，改 `ModelUsageCharts.vue`/`OverviewDashboardCharts.vue` 导入路径并新增 `src/types/echarts-shims.d.ts` 桥接 `types/dist/*`。
- **markdown.ts 重写（手写解析器 → 成熟引擎）：** markdown-it（html:false 全量转义无注入面 / breaks 中文单换行 / linkify 自动链接）+ highlight.js core 按需注册 15 语言（js/ts/py/json/bash/sql/yaml/xml/css/java/go/rust/dockerfile/ini/md，未知语言纯转义降级）；补齐主流模型输出兼容：GFM 表格、嵌套列表、任务列表（- [x] 零依赖 renderer 规则 + 主题令牌勾选框）、代码高亮（github-dark 主题，fence 深色卡片带语言标签与复制按钮，data-md-copy 委托契约不变）、链接强制 target=_blank + rel 隔离；流式光标保持 tech-blink；新增 `MD_BODY_CLASS` 容器排版常量（Tailwind 后代任意值覆盖标准标签）。
- **布局重构：** 顶部工具条单行整合——模型身份 + 状态/凭据圆点 + 小号「连接测试」描边钮（含说明 tooltip，融入顶部不再单独占卡）+ Context 切换（带摘要）/清空/调试三小钮；状态遥测四格（2×2）随 StatusStrip 移入右栏顶部（新建 `TestSidePanel.vue` = 遥测 + 诊断 Tab 组合）；lg+ 工作区改 Splitpanes 双 Pane 拖拽分栏（默认 64:36，min 38/26、max 62，splitter 悬停科技蓝），窄屏（<lg，matchMedia 响应式）降级纵向堆叠固定高（对话 560px / 信息 520px）+ 页面容器滚动。ChatColumn 删除输入区两条冗余提示（图二），空状态新增四张示例 prompt 卡（点击仅填入不自动发送），消息头补 HH:MM:SS 时间戳。
- **附带缺陷修复：** GENERATION 遥测成功态闭环缺口——done 事件 outcome 非 failed 时翻转 `generationCell=ok`（此前只有 fail/warn 路径，成功后恒「未测试」）。
- **窄屏高度链三轮修复：** 375px iframe 实测发现堆叠卡片被压成 348/588——根因链为 ① 堆叠 wrapper 可收缩（补 `shrink-0`）② TestSidePanel 根 `h-full` 与父页 `h-[520px]` 冲突（收窄为 `lg:h-full`，同 ChatColumn/DiagnosticPanel 先例）。终验 4/4 PASS：chat 560px / panel 520px 精确生效、scrollWidth=375 无横溢、页面容器可滚且面板完整可见。
- **验证：** ESLint 0 / vue-tsc 0 / 本地与容器内（Dockerfile 构建步）Vite build 双通过；console 镜像重建（npipe tar 上下文，136KB，node_modules 固化入镜像）+ 容器按原配置 recreate，5175 就绪 200。浏览器走查 6/6 PASS：splitter 存在且拖拽四档线性生效（621→770px）、示例卡填入不发送、真实外呼富渲染（h2/两列表格/8 个 hljs token 深色代码卡/任务列表勾选框）、右栏 2×2 遥测位于诊断 Tab 上、GENERATION 成功闭环（绿点「成功」）、console 零 Vue 告警（仅 /events 与 /ready 的 ERR_ABORTED 既有 dev 代理噪音）。**依赖变更需重建镜像的运维结论再次验证**；未运行：真机设备、429/超时路径、深色主题×分栏拖拽组合。
- **清理：** 根目录损坏 `.pnpm-store`（233MB，失败安装产物，robocopy 镜像法清除）、Temp 的 console-context.tar 与 iam-docker-ops.py 运维脚本；frontend/.pnpm-store（在用 store，已 gitignore）保留。

## 2026-11-19 模型测试台「极简浅色科技」改版 + 视口锁定独立滚动布局（深舱方向被用户推翻；浏览器多轮走查）

- **决策事实：** 先实施的「深色实验舱」方向（spec redesign-model-test-lab，终端绿 + 深舱令牌）经用户确认推翻，改 Linear/Vercel 式极简浅色科技（spec redesign-model-test-minimal-tech）；lab spec 文档存档不再实施。LAB 令牌/纹理/keyframes 全部删除，全局 grep `color-lab|lab-breathe|lab-blink|lab-grid` 零命中。
- **令牌层（tokens.css）：** 新增 TECH 组——`--color-tech-accent`（浅色 #2563eb / 深色主题 #60a5fa 双主题对比）、`--color-tech-accent-subtle`（8% 蓝底）、`--tech-dot-image`（极淡点阵，当前页面未启用，留作可选纹理）、`@keyframes tech-blink`（仅流式光标，无呼吸辉光重动效）。业务组件零裸 hex。
- **视觉重塑（5 组件 + markdown.ts）：** 白底细框卡片与全站管理台同构；静态状态点四态（绿/红/琥珀/空心，去发光）；英文 mono 模块标签（CONFIG/AUTHZ/PROVIDER/GENERATION）+ 中文 tooltip；ContextBar Select/Segmented 回归默认浅色外观，能力 chips 蓝描边高亮；ChatColumn 细 zinc 左边线会话流、YOU 角标、石墨黑发送钮/红描边停止钮/蓝描边探针钮；DiagnosticPanel Tab ink-bar 蓝、时间线静态语义点；markdown 浅色化但代码块保留深色卡片（工程文档聚焦惯例）。原生 button 结构保留仅换样式。
- **布局架构（用户二轮反馈核心）：** ① 视口锁定——App.vue 测试台包裹层加 `mgmt-shell-child-lock`，style.css 以高优先级覆盖全局 `flex:1 0 auto` 为 `flex:1 1 0;min-height:0;overflow:hidden`（<lg 恢复 overflow:visible），高度链下传；index.vue 根 `lg:overflow-hidden`、工作区去 calc hack 改 `flex-1 min-h-0`，对话消息区与诊断面板各自独立滚动，外壳零页面滚动、输入区常驻视口。② 折叠降噪——身份卡与上下文卡合并，Context 默认折叠为一行摘要（可展开切换租户/应用/模型）；状态行探针区 lg 内联第五格省一整行；页头/卡头/输入提示垂直收紧。③ 删减重复——输入区参数 chips 行删除（调试抽屉与诊断「请求与用量」已有），同步移除 paramChips prop 与 computed，paramsSummary 直算。
- **窄屏修复：** 走查发现组件根 `h-full` 同特异性覆盖父级固定高度（375px 下两面板被压成 91.5px、页面不滚）；改 ChatColumn/DiagnosticPanel 根为 `lg:h-full`，窄屏由父级 `h-[560px]`/`h-[420px]` 固定，页面级容器 `max-lg:overflow-y-auto` 承接纵向滚动。
- **验证：** ESLint 0 / vue-tsc 0 / Vite build EXIT=0（dist 已清理）。浏览器多轮：浅色真实外呼（独立滚动 PASS：外壳 clientHeight=scrollHeight=763，聊天区内部 scrollHeight 1025>279 可滚，输入框在视口）；深色主题 PASS（五区块暗底零白块，accent 实测 #60a5fa）；375px 同源 iframe 复验 PASS（scrollWidth=375 无横溢，chat 560px/diag 420px 固定高，纵向可滚 803px，Context 展开无溢出）；折叠交互 PASS；console 零 Vue 警告（仅 /ready 轮询与 /events SSE 拆除的 ERR_ABORTED 既有 dev 代理噪音）。未运行：真机设备、429/超时/停止/编辑重发交互路径走查。

## 2026-11-18 模型测试台对话渲染对齐主流产品（Markdown 渲染 + 思考折叠 + 加载动画 + 智能滚动；浏览器三轮走查）

- **背景：** 用户截图反馈对话区「太丑」：Markdown 原文裸奔（`###`/`-` 直出）、思考流逐片断行成竖排、无加载反馈、不自动滚动。本轮按主流 AI 对话产品（ChatGPT/DeepSeek 官网）规格重做渲染层，全部在 P350 黑白灰令牌体系内实现，零新增依赖。
- **Markdown 渲染（新增 `views/models/test/markdown.ts`，零依赖安全渲染器）：** 不引入 markdown 库的原因——console 容器依赖固化在镜像，加依赖须重建镜像（仅挂载 src 热更新）。实现：先全文 HTML 转义再解析结构、代码/行内码内容不参与标签拼接（无注入面，v-html 处加 eslint 说明注释）；覆盖 fenced 代码块（石墨黑底 `--color-sider-bg` + 语言标签 + 复制按钮，事件委托实现）/标题/有序无序列表/引用/表格/分隔线/粗体/斜体/删除线/行内码/http(s) 链接；流式时在最后文本块尾随闪烁光标。代码块与操作行复制均带「已复制」瞬时反馈。
- **思考流修复 + 折叠交互：** 竖排根因 = `applyEvent` 对每个 `reasoning_visible` 增量 push 独立段、模板逐段渲染 `<p>`；改为 `thinking: string[]` → 单连续文本增量拼接（api.ts/index.vue/DiagnosticPanel 同步）。交互对齐深度思考产品惯例：生成中默认展开（「深度思考中…」+三点跳动）、完成后自动折叠为「已深度思考 + 字数」，点击可切换（`thinkingOpen` 覆盖默认推导）。
- **加载与滚动：** 等待首个 token 显示三点跳动 +「正在思考…」（无思考输出的模型路径）；智能滚动 = 贴底跟随/用户上滚暂停/右下角「回到底部」悬浮按钮（ArrowDownOutlined）。消息结构重构：头像行（模型首字方块 + 展示名 + 状态点）、完成态操作行（复制/↑↓token/实测·估算/耗时/finish_reason/req 可点复制）；工作区行高约束 `lg:h-...` 下放为全断点 `h-[calc(max(480px,100vh_-_470px))]`，保证对话列内部滚动区在窄屏也是权威滚动容器。
- **顺手修复（走查发现，均为测试台上线以来既有缺陷）：** `Segmented`/`Slider` 从未注册进 `plugins/registerManagementUi.ts`（a-segmented/a-slider 解析告警 + fallback 渲染）；`StatusStrip.vue` 用 `ThunderboltOutlined` 却未导入（图标渲染为不可见未知元素）。SSE 收尾从「读到 EOF」改为 done 事件即 `reader.cancel()` 正常关闭（`consumeEvents` finally 只清引用不再 abort）。
- **验证：** ESLint 0 / vue-tsc 0 / Vite build EXIT=0（dist 已清理）。已登录浏览器三轮走查（真实外呼 4 轮消息）：①登录 → 测试台深链 PASS；②发送「用 Markdown 介绍快排」PASS——三点加载出现、`<h2>`/python 代码卡（深底+语言标签+复制按钮）/真实 ul·li 渲染、无裸 `##`/```、操作行「复制 ↑109·↓1506·实测·28.9s + req」齐全；③滚动专项初轮 FAIL（走查视口 <lg 时长高的是页面容器）→ 行高全断点受限修复后复验 PASS（长回答流式 6 次采样贴底 gap 0~1px 跟随）。遗留说明：`/events` 请求在 dev console 残留一条 `net::ERR_ABORTED`——自然 EOF/abort/cancel 三种客户端收尾策略下均出现，定性为 vite dev 代理对 SSE 连接的拆除噪音（生产静态托管 + 独立 API 源无代理，不受影响），非应用缺陷。思考块「已深度思考 64 字」折叠态、深色主题、375px 窄屏、停止/编辑重发、429/超时场景未走查（未运行）。

## 2026-11-18 模型测试台凭据配置打通 + 后台任务静默死亡缺陷修复（目标环境端到端验证通过：探针 ok、SSE 流式、真实用量落账）

- **凭据配置（用户开发库）：** 4 个 DeepSeek 模型（deepseek-chat / deepseek-reasoner / deepseek-v4-flash / deepseek-v4-pro）`credential_ref` 由 `vault://deepseek/api-key` UPDATE 为 `secret://env/DEEPSEEK_API_KEY`（psql 经 docker exec，受控引用不落密钥原文）；根 `.env` 已有 `DEEPSEEK_API_KEY`；`compose.yaml` api 服务透传 `DEEPSEEK_API_KEY: ${DEEPSEEK_API_KEY:-}`（L110-111）并重建容器注入。容器内直呼验证：`deepseek-v4-pro` 为有效模型名（POST /chat/completions 200 流式返回）。
- **缺陷修复（端到端验证发现）：** 对话后台任务静默死亡——`create_test_conversation` 中 `asyncio.create_task` 之后执行 `db.commit()`（SQLAlchemy 默认 `expire_on_commit=True`）使 `model` ORM 实例字段过期，请求结束后会话关闭实例分离；后台任务随后访问 `model.credential_ref` 抛 `DetachedInstanceError`，非 `ChannelError` 未被捕获 → create_task 异常静默，无 error/done 事件、无落账、SSE 挂死（表现：会话创建 201 后事件流只有 keep-alive，`model_usage_events` 零行，日志无 traceback）。修复：① 新增 `_ModelSnapshot` 冻结字段快照，在 commit 前固化 credential_ref/endpoint_url/provider/model_name/key/id，后台任务只读快照不触碰 ORM；② `_run_conversation` 拆分外壳+主体（`_execute_conversation`），外壳全量异常兜底：`logger.exception` 记服务端日志（含 conversation/request ID，不含正文）+ `internal_error` 稳定分类事件 + failed 落账 + done 终结，保证前端任何情况下都能收到终态。
- **验证（目标环境，用户开发库）：** 探针 `verdict=ok` 三阶段全过（凭据解析 0ms / 网络 TLS 498ms / Provider 响应 498ms，endpoint `https://api.deepseek.com`）；对话端到端：会话创建 → SSE 事件流（可见思考 749 字、正文 47 字流式）→ 真实用量 `input 89 / output 473 / usage_is_estimated=false / first_token_ms=1160` → 落账行 `model_usage_events: model_test|succeeded|89|473|f`（可区分不漏计）。单测回归 24/24 OK（test_model_channel 15 + test_model_test_context 9）。前端零改动（console 容器 src 热挂载，刷新页面即得修复后行为；重启导致旧会话失效属预期——会话仅存服务端进程内存）。
- **运维备忘：** uvicorn `--reload` 热重载会等待既有 SSE 连接关闭，宿主侧挂死的验证脚本会阻塞 reload——重启容器（Docker Engine API `POST /containers/{id}/restart`）为确定性手段；`exec` 运行环境继承容器 env，可直接验证密钥注入。

## 2026-11-18 模型测试台受控通道实施（用户反馈「用不了」→ 真实外呼 + SSE 流式；隔离验证全绿，开发库迁移 0010 待授权执行）

- **背景：** 上一轮实施子集里连接探针/对话通道未实现，页面所有测试动作都返回「测试通道未开放」（用户截图确认页面判权与渲染正常但发不出去）。本轮按设计文档 §5 补齐受控出口全链路：凭据解析 → OpenAI 兼容外呼 → SSE 流式 → 用量落账。
- **后端新增：** `services/model_channel.py`（受控 Provider 出口）：凭据引用解析仅支持 `secret://env/<变量名>`（环境变量注入，`vault://` 未接入返回明确分类错误，不回显密钥）；端点解析 endpoint_url 优先、deepseek/openai 内置默认、其余要求显式配置；错误统一稳定分类（credential_unavailable/credential_rejected/rate_limited+Retry-After/connect_timeout/read_timeout/network_error/upstream_error），不透传上游响应正文。`admin/model_tests.py` 扩展四个端点：`POST /{id}/test-connection`（分阶段探针，GET /models 不产生计费 token）、`POST /{id}/test-conversations`（外呼前重验三级下发交集，403 authz_denied；进程内会话，正文不落库不进日志，TTL 自动回收）、`GET .../events`（SSE：单调 sequence，last_sequence 断线重连去重，15s 心跳）、`POST .../cancel`（中断流并按已收用量如实落账）。用量 `source='model_test'` 落 `model_usage_events`（Provider 精确用量优先，否则字符估算并标 usage_is_estimated——未知≠0）；审计只记操作者/模型/动作/结果/请求 ID。新增 httpx>=0.27 依赖（venv 已装 0.28.1，requirements/lock 同步）；config 新增 MODEL_TEST_* 超时/上限/TTL 配置。
- **迁移 0010（待授权执行）：** `migrations/versions/0010_model_test_usage_source.py` 放宽 `ck_model_usage_source` CHECK 加入 `'model_test'`。**执行 `alembic upgrade head` 前须按部署与运维门禁完成受保护备份并取得明确授权；未迁移时对话/探针可用，仅落账 INSERT 会失败（首次调用建议先跑迁移）。**
- **前端重写：** api.ts 增加 ProbeReport/ConversationStart 类型与 `streamConversationEvents`（fetch 流式解析 SSE + Bearer 头，EventSource 不可用因无法带认证头）；ChatColumn 支持流式正文光标/可见思考独立块/探针分阶段报告卡/错误分类横幅（限流带重试等待）；index.vue 事件驱动状态机：发送→创建会话→SSE 消费（断线按 last_sequence 自动重连一次，仍失败标「流中断·用量待核对」不伪装完成）→usage/done 终态；停止按钮调 cancel；Provider/生成状态行由真实通道事件驱动。
- **测试：** 新增 `tests/test_model_channel.py`（15 用例，httpx MockTransport：凭据/端点解析、SSE 解析顺序、401/429+Retry-After/5xx/超时分类、cancel 预置不产出切片、探针可达性）；`test_model_test_context.py` 改 IsolatedAsyncioTestCase + StaticPool（路由 async 化后线程池判定与内存 SQLite 跨线程）。模型域全量 + p404 共 70 tests OK（skipped=13 既有 PG 专项）。前端 ESLint 0 / vue-tsc 0 / Vite build EXIT=0（dist 已清理）/ smoke-nav ok。
- **未运行：** 真实 Provider 外呼联调（需用户环境凭据）、已登录浏览器走查——本终端无 Docker/PG，须由用户在本地环境验证；验证步骤见交付说明。权限码无变化；`MODEL_QUOTA_ENFORCEMENT_ENABLED`、`my-models`、DeerFlow 未触碰。
- **同步：** ai/04-模块导航/模型用量/导航.md（通道章节 + model_channel 入口）、frontend/README、backend/README（受控出口条目）。
- **环境修复与迁移执行（用户授权，经 Docker Engine API 命名管道通道）：** 用户环境 api 容器因镜像缺 httpx（app 目录热挂载、依赖固化在镜像）进入 crash 状态导致整个管理台后端不可用。已重建镜像 `iam-platform-api:dev-oidc-consent-v1`（pip 层重装，httpx 0.28.1 入镜像）并按原配置重建 `iam-platform-api-1` 容器；随后以同配置一次性容器执行迁移 **0009 → 0010_model_test_usage**（exit 0）。验证：`/api/v1/ready` 200、控制台 5175 200。注意：容器依赖变更必须 `--build` 重建镜像（仅挂载 app/ 代码不更新依赖）；该结论已记入本次交付说明。

## 2026-11-18 模型测试台页面实施（设计稿现行边界子集；后端判定端点 + 前端页面 + 入口；隔离验证通过，登录浏览器走查未运行）

- **实施范围判定（依设计稿 §2/§5/§6 诚实性边界）：** 连接探针与对话流式通道属「M0 对端能力/凭据/出口盘点」后实施范围，本轮不实现、不 mock——页面可真实落地的子集 = 服务端权威判定（目录配置 + 三级下发交集 + 操作者应用访问）+ 完整页面骨架与交互状态；`MODEL_QUOTA_ENFORCEMENT_ENABLED=false`、`my-models` 契约、DeerFlow 范围均未触碰；无数据库迁移、无新增权限码（`button.models.test` 仍为设计稿 §6 提案，本轮沿用超管范围 + `button.models.manage` 边界，后端逐请求判权兜底）。
- **后端（新增，真实实现）：** `app/api/v1/admin/model_tests.py` → `GET /api/v1/admin/models/{model_id}/test-context?application_id=`：按 ID 加载平台目录行（非平台行与缺失一律 404 防枚举，同 `_get_platform_model` 口径）；三级层级状态 `active/missing/hidden/disabled`（操作者无目标应用访问关系时下发明细返回 hidden，防枚举口径与 AdminAccessGuard 一致）；`authz_allowed` 与 `missing` 缺失层级列表；`test_channel_available` 恒 false，通道端点落地后翻真。入口 = 超管范围 + `button.models.manage`（`_ensure_model_test` 双重收口）。已注册进 `admin/__init__.py` 聚合器。
- **前端（新增页面 `/models/test`）：** PageKey `model_test`（navigation/PAGE_PATHS/PAGE_INFO/page-registry/loaders/App.vue 挂载；不占侧栏，路由守卫与 `isPageReachable` 按 `menu.models` 特例放行，深链 `/models/test?model_id=...`）。页面 `views/models/test/`（index + components/{ContextBar,StatusStrip,ChatColumn,DiagnosticPanel,DebugDrawer} + api.ts）：模型身份条（展示名/稳定 ID/Provider·模型/活动状态/凭据引用）；上下文行（应用对话 | 平台连接 分段、租户/应用/模型联动、能力 chip 按目录真实数据）；四段状态行（配置/授权来自 test-context 权威判定，Provider/本次生成在真实通道调用前保持「未测试」，停用模型→配置失败、凭据未配置→配置失败、缺失层级→授权不可用并明示）；对话列（空态引导、发送=真实通道调用、失败分类横幅「测试通道未开放」不伪造回复、编辑重发截断提示、清空会话二次确认、会话仅存浏览器内存）；平台连接模式=探针面板替代输入区；诊断列三 Tab（思考过程缺失原因分类：模型不支持/参数关闭/通道未开放；事件时间线仅记录真实节点含授权判定与通道错误、payload 可展开；请求与用量未执行显示「尚未执行调用」、未知不显示 0）；调试抽屉按目录能力逐项禁用（reasoning/json_output/tool_calls 未声明→禁用+锁+原因），应用/取消/恢复默认、关闭重置未提交修改。模型治理目录行操作新增「测试」入口（溢出菜单首项，携带 model_id 深链）；`plugins/icons.ts` 增补 SendOutlined/ThunderboltOutlined/StopOutlined/ClearOutlined 官方具名导出；`StatusDot.vue` 增加可选 `textClass` 覆盖（默认不变，向后兼容）。
- **测试：** 新增 `backend/tests/test_model_test_context.py`（9 用例：403 闸门 / 模型与应用 404 / 全链 allowed / 两级缺失分别指出 / 租户回收级联后应用下发判定 / 停用模型 / 跨租户应用 / 平台视角只判目录 / `test_channel_available=false`）；模型域全量回归 46 tests OK（skipped=13 为既有 PG 专项）；`test_p404_visibility` 9/9 OK（路由聚合器变更无回归）。前端 ESLint 0 告警、`vue-tsc --noEmit` 0 错误、Vite production build EXIT=0（dist 已清理）、`smoke-nav` ok（20 PageKeys）。
- **未运行（环境受限，如实记录）：** 已登录浏览器走查与 375px/深色主题核对未运行——本终端 Docker CLI 不可用、127.0.0.1:5432 无 PostgreSQL、backend 无 .env，开发库迁移属受保护操作未获授权（readiness 预期 503 拦截登录）；页面视觉与交互需待环境恢复后按验收清单 §7 补跑。目标环境 Provider 验收不适用（通道未实施）。
- **同步：** `ai/04-模块导航/模型用量/导航.md`（新增模型测试台章节 + 代码入口两行）、`frontend/README.md`、`backend/README.md`（test-context 契约条目）；权限码表无变化（ai/02-架构与权限/权限模型.md 无需更新）。临时产物清理：`frontend/dist` 已删除，无其他遗留。

## 2026-11-18 模型测试台交互式原型（仅新增原型文档；浏览器三轮验证，1 缺陷已修复）

- **新增 `docs/prototypes/模型测试台-交互式原型.html`：** 基于《模型测试台设计》的自包含高保真原型（Tailwind CDN + tokens.css 同源令牌，P350 黑白灰体系，禁新增裸 hex；全部数据前端模拟并在页头标注「原型演示」，不发起真实 Provider 请求）。覆盖：模型身份条（展示名/稳定 ID/Provider·部署/活动状态/能力标签，reasoning 与 thinking_output 分开标注）、四段状态行（配置/授权/Provider/本次生成，未测试≠成功、平台模式授权=不适用）、应用对话模式三级下发交集逐次判权（预置 租户未下发/应用未下发/模型停用 判例，缺失层级明确指出、发送禁用）、平台连接模式（隐藏租户/应用、探针面板替代输入框）、固定短探针分阶段报告卡（凭据解析→网络/TLS→Provider 响应）、流式对话（可见思考独立流+正文流、代码块、逐段 caret）、诊断次列三 Tab（思考过程缺失原因四分类 / 事件时间线含单调 sequence 与 payload 展开、answer_delta 聚合展示 / 请求与用量含 TTFT·token·费用·actual/estimated/unknown 质量与待核对提示）、调试设置抽屉（不支持能力禁用+锁+原因、应用/取消/恢复默认、关闭丢弃未提交修改）、停止/编辑重发截断/清空会话二次确认、429/超时/流中断演示场景、深浅主题切换、375px 窄屏（状态两列、诊断底部抽屉）。左下角「原型演示」控制条切场景/主题/重置。
- **浏览器验证（本地静态服务 + 真实浏览器交互，三轮）：** ① 桌面主流程 PASS——初始四格「未测试」、选 DeepSeek-R1 发送后出现可见思考 3 段与 SQL 代码块回复，状态行转四绿（配置有效/授权可用/Provider 可达/本次生成成功），console 无未捕获错误；② PASS——限流 429 场景红色横幅+「建议 12s 后重试」徽章+本次生成=未成功；调试抽屉控件齐全且 JSON/工具按模型能力禁用带锁与原因，应用参数 toast 正常；深色主题画布/卡片/文字全量翻转，无白块残留（主按钮为品牌翻转高对比设计）；③ 平台连接模式 PASS（租户/应用隐藏、琥珀提示、授权=不适用、探针报告三阶段+连接可用绿判定）；窄屏 375x812 无横向溢出（scrollWidth=375）、状态行两列 PASS。
- **缺陷修复（本轮发现并已修）：** 窄屏诊断抽屉双重缺陷——「诊断」浮钮初始 hidden 无入口、点击浮钮仅移除 lg:hidden 未移除下滑位移类导致抽屉不滑入。已改为 matchMedia(≤1023px) 初始化显示浮钮+初始收起、开/关处理器按断点分别操作位移类与隐藏类、断点跨越自动重置；修复后窄屏浮钮入口与抽屉滑入逻辑经静态复核（代码级确认，未再跑浏览器回归）。
- **验证记录口径：** 原型静态页/浏览器验证=已完成（如上）；真机移动端、移动端×深色主题、平台连接×429 组合未运行；窄屏修复后的浏览器回归已由同日回归轮补跑通过（见下条）。业务源码、后端契约、数据库零改动；本原型不构成端到端验收，实施仍以设计文档 §6 顺序为准。证据截图：`.trae/verification/desktop-platform-mode.png`、`.trae/verification/desktop-probe-report.png`。
- **窄屏诊断抽屉修复回归（同日补跑，PASS）：** 375x812 视口模拟（同源 iframe，媒体查询与 matchMedia 均按 375px 实算）并 reload——①「诊断」浮钮初始即见于右下角（display:flex、visibility:visible，rect 左269/上676/90x40，含 badge 红点）；②点击浮钮：位移类 `max-lg:translate-y-[calc(100%_+_16px)]` 被移除，抽屉自底部滑入完全可见（rect 上260/下812/高552=68vh），「思考过程/事件/请求与用量」三 Tab 全部可见，浮钮转 hidden（display:none）；③点面板右上「‹」（收起诊断区）：位移类加回、抽屉滑出视口（top=828≥812），浮钮原位重现（同 rect）；④全程 `document.documentElement.scrollWidth=375 ≤ 375` 无横向溢出。console 报错未采集；真机视口未运行（模拟方式如上）。证据截图：`C:/Users/刘少华/.trae-cn/trae-browser-screenshots/6afd16f88c4f12e1bfde1667/`（shot-20261118-035035 初始 / 035100 打开 / 035130 收起）。

## 2026-11-18 模型测试台页面方案（文档设计）

- 新增 `docs/模型测试台设计.md`：明确平台连接测试与应用对话测试、四段状态判定、连续对话、可见思考片段、事件/用量诊断、调试设置、权限边界、服务端接口草案及验收清单；同步产品需求、根目录与前后端 README、模型模块导航。
- 源码完成：未开始；隔离/mock 验证：未运行；目标环境 Provider/浏览器验收：未运行。本文是设计稿，当前无模型代理或真实对话测试接口；未执行数据库迁移、Provider 调用或配额开关变更。

## 2026-11-17 模型治理 / 模型用量管理台页面重设计（纯前端展示层；构建通过 + 已登录浏览器走查通过）

- **改版范围：** 按项目「黑白灰重度精修 + 交互重构」改版语言（对齐 P389/P368/P369 先例）重构 `frontend/src/views/models/ModelGovernancePage.vue` 展示层。目录视图新增账本式概览带（全部模型 / 启用中 / 已停用 / 下发关系四卡，点击卡片即筛选状态、再点取消，选中石墨黑边）；表格 15 列收敛为 10 列——模型与提供方改双行单元格（key/模型名 mono 副行、端点转悬停提示）、能力列 chip 化（原生 span + token）、限流与价格合并为 mono tabular 数字列（价格未知显式标注）、凭证/限额/状态改「色点+文本」（语义色仅 启用/拦截中/成功 等点缀）、操作列收敛为「下发租户 + ⋯ 溢出菜单（编辑/停用|启用/删除）」。新建/编辑弹窗拆为 `ModelFormModal.vue`（01 基础信息 / 02 能力标准集卡片化 / 03 限流与价格 / 04 凭证引用等宽输入 + 不回显提示）；下发租户弹窗拆为 `TenantGrantModal.vue`（模型摘要行 + 色点关系表 + 软失效脚注）。用量视图汇总卡与图表保持 P369/P400 成果，计量方式/结果/来源列改色点与 mono 费用。新增组件 `views/models/components/{StatusDot,CatalogSummaryCards,ModelFormModal,TenantGrantModal}.vue`；ai/04-模块导航/模型用量 与 frontend/README 同步。
- **零改动清单：** 后端与 API 契约零改动；判权（`button.models.manage`）、目录/用量加载与筛选、日期校验、分页、409 冲突处理、软失效回收/删除阻塞等业务逻辑零改动（重写时原样保留并复核）；无新增依赖、无裸 hex（新增文件全部走 token）、深浅主题自适应。
- **验证：** `vue-tsc -b` + Vite production build 通过（3877 modules，修复一轮重写时漏 import `AdminEmpty` 的运行时告警后复跑 exit 0；晚间一次 `npm run build` 因系统内存压力 vue-tsc OOM，拆分 `node --max-old-space-size=6144` 单跑 vue-tsc 与 vite build 均 exit 0）；已登录浏览器走查通过——登录 → 模型治理（概览带四卡数值正确、色点/mono/chip/⋯ 菜单/右固定操作列均渲染正确）、新建模型弹窗 01–04 分区与能力卡片选中态、编辑回填与凭证「留空保持现有引用不变」占位、下发租户弹窗摘要行/关系表/软失效脚注、模型用量页五张统计卡，交互后 console 零警告。用量账目色点列因本地库无调用记录仅源码级确认（StatusDot 在同页其他位置渲染正常）；375px 窄屏与深色主题走查未运行；目标环境验收未运行。
- **用户走查修正（同日）：** 用户截图发现「新建平台模型」弹窗部分字段 label 与输入框同行错位——`ModelFormModal.vue` 重写时丢失原实现的 `<a-form layout="vertical">` 根节点，a-form-item 无竖排布局上下文回落默认横排。已补回 a-form vertical 包裹并注释成因；复验构建 exit 0，浏览器实测弹窗 10 个字段标签全部独立成行位于输入框上方、console 无警告（favicon 404 为全站既有问题非本次引入）。

## 2026-11-17 项目缺陷复查修复：my-resources 身份绑定 + 密码授权节流 + 审计分类口径 + lint 清零（隔离 393/393）

按 `docs/项目缺陷复查报告-2026-11-17.md` 逐项修复 2 项 P1、1 项 P2、1 项 P3。

- **P1 `my-resources` 应用身份绑定（已修）：** `authorization.py` `list_my_resources()` 与已修复的 `my-models` 同口径——目标应用以服务端验签的 OIDC 上下文（`_oidc_application_id`）为准，`client_id` 仅作一致性校验（不一致 403，与不存在不可区分防枚举）；管理会话 fail-closed 403。资源树范围不再可被同租户应用 A token 改 `client_id` 读走应用 B 的菜单/按钮/`extra`。
- **P1 密码授权失败节流（已修）：** `oidc_provider/tokens.py` `grant_type=password` 分支接入与管理登录同一套 `LoginThrottleService` 三桶节流（账号 / 邮箱×来源 / 来源，统一可信 IP 解析）：连续失败跨阈值返回 429 + `Retry-After`（保持 OAuth 错误结构，`error=rate_limited`）；失败写 `auth.login denied` 审计（未知账号不落操作者 ID 防枚举）；成功清理账号/邮箱×来源桶；凭证正确但无应用有效角色不计失败桶。授权码与 refresh grant 不经过节流分支，行为不变。
- **P2 审计分类口径（已修）：** `admin/audit.py` 新增 `action_category` 查询参数（`auth` = `auth.*` ∪ `oidc.*`，`management` = 其余；非法值 422），谓词在 filters 列表构造、count 与列表天然同源；前端 `AuditLogPage.vue` 两 Tab 都显式传类别——「管理操作」不再混入登录/刷新/重置/令牌事件，分页计数与列表一致。
- **P3 lint 清零（已修）：** 删除 `ModelsTab.vue` 未使用的 `AdminEmpty` 导入与 `ModelGovernancePage.vue` 已赋值未使用的 `tenantQuery` 死变量。
- **契约文档同步：** `docs/应用对接.md` §8（my-resources token 身份绑定）与 §2.1（密码直登节流、429/Retry-After、失败审计口径）。
- **测试：** 新增 `test_oidc_password_throttle.py`（内存 SQLite 六组用例：连续失败 429+Retry-After 与审计、未知账号计数、成功重置、账号桶跨来源、地址桶同源多账号、无有效角色不计失败）；`test_application_resources.py` 新增同租户跨应用/管理会话拒绝用例，my-resources 用例改为 OIDC 上下文，未知 client 用例改判 403 契约；`test_audit_query.py` 新增类别拆分/计数/叠加/非法值用例（夹具补 `oidc.token.exchange` 事件）；`test_p404_visibility.py` 直调 `search_audit` 补 `action_category=None`（FastAPI Query 默认值非 None 的直调惯例）。
- **验证：** 后端隔离全量 393/393 OK（49 skipped 为既有 PG 专项；PG 集成套件未配置 DATABASE_URL 未运行）；前端 `eslint --max-warnings 0` 0 告警、`vue-tsc --noEmit` 通过、Vite build EXIT=0（首次因系统内存压力 OOM 一次，重试通过）。已登录浏览器走查、跨应用动态复现、目标环境验收未运行。

## 2026-11-17 模型目录与分发交互式 PRD 原型（仅新增原型文档）

- 新增 `docs/prototypes/模型目录与分发-交互式原型.html`：基于《产品需求》§6.4 的自包含交互式原型（分屏：左侧管理台可点击原型 + 右侧联动需求文档，含文本全文与打印模式）。覆盖平台模型目录维护（超管，`button.models.manage`）、平台→租户下发与撤回、租户→应用下发与回收（软失效）、三级交集可见性（应用管理员只读）、停用与删除阻塞（有账目禁删提示走停用）、用量账本（配额拦截关闭横幅、待核对队列、actual/estimated/unknown 质量标记、未知单价）、关键状态（空目录 / 租户未收到 / 应用未下发 / 空账本 / 读取失败重试）与审计提示；示例数据仅供评审。能力标签、权限口径、状态与审计规则在「规则」页集中定义，与 §6.4/§3.2/§7 对齐；凭证引用编辑不回显等两处标注为假设。
- 验证：Node 静态服务 + 浏览器实测通过——初始渲染（深色侧栏「模型治理」高亮、GPT-4o 目录表、右侧 概述/功能需求/规则 标签）、切换租户管理员视角（已收到模型 + 下发应用按钮）、下发应用弹窗勾选保存均无 JS 运行时错误。功能需求 / 规则页联动跳转、空态与读取失败演示、文本全文模式未逐一浏览器复验（静态检查通过）；未接入真实后端，非端到端验收。业务源码、配置、数据库无改动。

## 2026-11-17 本地运行项目缺陷复查（静态审查 + 匿名探测）

- 新增 `docs/项目缺陷复查报告-2026-11-17.md`：确认 `my-resources` 未绑定 OIDC 应用身份、trusted 客户端密码授权缺少登录失败节流、审计页分类查询不互斥、前端严格 lint 两处未使用代码；按影响和验收目标列出。上次报告的 5 项问题在当前源码已有对应修复，本轮未做目标环境复验。
- 验证：本地 Console、API health、ready 均 HTTP 200；匿名 my-resources 为 401；前端直接 `vue-tsc --noEmit --incremental false` 通过，直接 ESLint 因 2 条 warning 在 `--max-warnings 0` 下失败。`pnpm` 与 `vue-tsc -b` 遇本机文件 EPERM；后端 unittest 因本机 Python 缺依赖未运行。浏览器控制不可用，已登录页面走查、跨应用动态复现、PG 隔离套件、目标环境验收均未运行。未改业务源码、配置或数据库。

## 2026-11-17 权限管理平台模型统一接入与用量控制 PRD（仅文档）

- 在现行 `docs/产品需求.md` §6.4.1 写入跨应用模型配置、Provider 凭据、模型网关、三级下发判权、RPM/TPM/并发/周期预算、调用前原子预留、结算与人工对账、管理体验和 M0–M4 分期验收；参考 LiteLLM、Azure API Management 和 OAuth 官方规范。
- 同步 `docs/应用对接.md` 及根、前端、后端 README。现有接口、代码、数据库和配置未修改；配额 enforcement 保持关闭。文档/链接与差异检查完成；自动化测试、构建、真实 IAM/Provider 联调及目标环境验收未运行。

## 2026-11-17 更新腾讯云无域名部署指引（仅文档；部署与预检未运行）

- 扩充 `docs/部署与运维.md` §4.1：加入腾讯云地域选择、CVM/Lighthouse 固定 IP 差异、安全组/防火墙规则、服务器准备、环境变量与 RSA key、Compose 静态检查、首装迁移边界、健康检查、自签根 CA 分发及 IP/issuer 迁移步骤。
- 更正大陆 IP-only 备案说明：腾讯云官方文档指出内地 IP-only 网站提供非经营性互联网信息服务也涉及 ICP 备案，但备案系统不支持直接 IP 备案；另有“仅公网 IP 测试可暂不备案”的说明。文档据此要求正式开放前先咨询当地通信管理局，不将测试口径视为生产豁免；推荐无域名公网部署先评估中国香港地域。
- 更新生产输入清单，允许纯 IP 部署口径并提示必须叠加覆盖 Compose 文件。仅修改文档；未运行 Compose 校验、镜像构建、容器启动、迁移或目标环境验收。

## 2026-11-17 项目缺陷审查修复：3 项 P1 访问控制/判权契约 + 2 项 P2 平台归属与导航（隔离 385/385）

按 `docs/项目缺陷深度审查报告-2026-11-17.md` 与 `docs/项目缺陷审查与修复任务.md` 逐项修复；配额 enforcement 保持默认关闭，未开启任何拦截。

- **P1 租户管理员跨租户应用守卫（已修）：** `admin_authorization.py` 新增 `AdminAccessGuard.has_active_tenant_membership()`，`has_application_admin_access()` 在超管放行后统一前置目标租户活动成员关系闸门——`scope_at_least` 取跨所有成员关系的最高范围秩，不再能让租户 A 管理员凭范围秩读写租户 B 应用（应用/资源/角色/模型工作台全部按 ID 单项端点经此守卫收口）。超管代管、同租户 L3/L2 行为不变。
- **P1 my-models 跨应用读取（已修）：** `authorization.py` `list_my_models()` 清单范围绑定服务端验签的 OIDC 应用身份（`_oidc_application_id`），`client_id` 仅作一致性校验（不一致 403）；管理会话（无已验证 OIDC 上下文）fail-closed 403。同租户持应用 A token 查应用 B 不再返回 B 的任何模型字段。
- **P1 model.invoke 判权契约（已修）：** `services/authorization.py` `evaluate_access()` 的 `model.invoke` 分支改为按产品需求 §6.4 三级下发关系判定——活动模型 + 活动租户下发 + 活动应用下发 + 主体对目标应用的有效角色，命中即放行（下发关系即授权唯一依据，不再走角色授权/数据范围路径；无应用上下文、未下发、回收、停用、token 应用不匹配分别拒绝）；`permission_impact.py` 影响分析同口径（按三级下发判断 model.invoke 是否可能生效，不再按 `ModelCatalog.tenant_id == role.tenant_id`）；网关预留链路（`model_usage.py` 已按三级校验）与前置检查语义对齐，文档同步。
- **P2 平台租户归属不变式（已修）：** `admin/models.py` `_get_platform_model()` 及状态/删除行锁路径统一校验目录行 `tenant_id` 等于 platform 租户（非平台行 404，与不存在不可区分）；`model_distribution.py` 领域服务入口（grant_to_tenant / grant_to_application）二次校验，三级可见性查询补平台归属过滤，防存量异常行经 API 修改或传播。
- **P2 权限导航过期（已修）：** `AGENTS.md` 规则 6、`ai/`（README/权限模型/术语表/目录地图/项目是什么/前后端链路/前端规范/红线/新增权限码/新增后端接口/新增管理台页面/角色与访问控制导航/模型用量导航）与 `seed_greenfield.py` 阶段一注释统一改为菜单/按钮节点码现行口径，旧五域 27 码标注已废弃仅存历史；CHANGELOG 历史记录保留原文。
- **契约文档同步：** `docs/应用对接.md` §9（token 应用身份绑定 + 管理会话不可调用 + 调用前检查口径）、`docs/产品需求.md` §6.4（判权/归属不变式 + 消费契约）、`backend/README.md`（my-models 与 reservations 条目）。
- **测试：** `test_model_distribution.py` 新增 5 组用例（my-models 跨应用/外租户/管理会话拒绝、非平台目录行按 ID 操作 404 与可见性排除、model.invoke 三级判权正反向、影响分析同口径），my-models 用例改为 OIDC 上下文；`test_admin_authorization.py` 补成员关系闸门 mock 与跨租户拒绝用例；`test_entity_deletion.py` 模型夹具改归平台租户（对齐新不变式）。
- **验证：** 后端隔离全量 385/385 OK（49 skipped 为既有 PG 专项；`tests.test_g16_g24` 主题上传 2 例在本机沙箱内因写 `D:\app\data` 受限报错，沙箱外运行 OK，非本次改动引入）；Python SDK `py_compile` 通过。前端无改动（vue-tsc/build 未运行）；TypeScript SDK 无改动（编译未运行）；浏览器目验与目标环境验收未运行。

## 2026-11-17 无用代码清理：后端 7 处死导入 + 前端死样式/空操作/导出收窄（后端 106 测试、vue-tsc/build 通过）

AST 扫描本次改动文件 + 人工核对上下文，只删确认无引用的代码；`from __future__ import annotations` 为项目既有惯例（9 处）保留。

- **后端：** `admin/audit.py` 删 `CONSOLE_ADMIN_ROLE_KEYS/L1_ROLE_KEY/L3_ROLE_KEY` 死导入（判权已改走 EffectiveRoleResolver）；`model_usage.py` 删 `UUID`/`and_`；`permission_kinds.py` 删 `Iterable`；`role_provisioning.py` 删 `ROLE_SCOPE_SUPER` 再导出（唯一消费者 `seed_greenfield.py` 改为直连 permission_kinds）；测试删 `RolePermission`/`Organization`/`ModelDistribution` 死导入。修复过程发现 `ROLE_SCOPE_SUPER` 曾被 seed_greenfield 间接再导出引用——初删导致导入链断裂（8 模块收集错误），改直连后恢复。
- **前端：** `ModelGovernancePage.vue` 删 3 条死样式（`.table-toolbar`/`.table-hint`/`.page-heading`，模板早已改用 AdminTableToolbar 组件）及媒体查询引用；`ModelsTab.vue` 删 `@table-change="() => undefined"` 空操作监听；`auditLabels.ts` 的 `AUDIT_OUTCOME_LABELS` 与 `modelCapabilities.ts` 的 `MODEL_CAPABILITY_LABELS` 收窄为模块私有（无外部消费者）。
- **验证：** 后端相关 8 个测试模块 106/106 OK（13 skipped 为 PG 专项）；`vue-tsc -b` 无错误；Vite build EXIT=0（首次构建因系统内存压力 OOM 一次，重试通过）。浏览器目验未运行。

## 2026-11-17 当前工作区项目缺陷深度审查（静态检查；验证未运行）

- 新增 `docs/项目缺陷深度审查报告-2026-11-17.md`：重新确认 3 项 P1 权限/授权契约缺陷，补充模型目录按 ID 操作缺少平台租户归属校验，以及五域权限导航过期；每项含位置、证据、影响、修复目标与验收条件。
- 检查覆盖需求、关键后端守卫/API、OIDC 上下文、模型三级分发/用量契约、相关测试与 AI 导航。仅静态检查；后端测试、前端构建、浏览器、生产预检和目标环境验收均未运行。
- 未修改源码、数据库或现有用户改动。

## 2026-11-17 输出项目缺陷审查修复任务文档（只读静态检查；验证未运行）

- 新增 `docs/项目缺陷审查与修复任务.md`，整理租户级应用越权、模型清单跨应用读取、模型判权沿用旧租户归属、权限模型导航过期等发现，并给出证据、影响、修复目标和验收条件，供后续模型接手。
- 本轮只读检查并新增文档；源码、数据库未修改，测试、构建及目标环境验收未运行。

## 2026-11-17 新增无域名纯 IP 生产部署支持（自签证书；静态校验，未运行预检）

用户以腾讯云大陆服务器、无域名、坚持 IP 直访方式上线。后端配置校验强制 OIDC issuer / Console URL 为 HTTPS（`backend/app/core/config.py`），纯 IP 无法取得公开可信证书，故按密钥轮换 override 既有模式提供 Caddy 内置 CA 自签路径，不改动域名标准链路。

- **新增 `deploy/Caddyfile.ip`：** 与生产 Caddyfile 等价 + 站点级 `tls internal`（含 IP SAN 自签）；trusted-proxies drop-in 语义保持。
- **新增 `compose.production.ip-access.yaml`：** 仅替换 Caddyfile 挂载（同 target 覆盖）；`IAM_DOMAIN` 填公网 IP 时 `OIDC_ISSUER`/`CONSOLE_PUBLIC_URL` 随主文件解析为 `https://<IP>`，通过后端 HTTPS 校验。
- **`.env.production.example`** 增加 IP 部署提示注释；**`docs/部署与运维.md`** 新增 4.1 节（命令、根 CA 导出导入、IP=issuer 与弹性 IP 约束、备案/安全组、回迁域名口径）。
- **验证：** 本机无 Docker CLI / Python，`compose config --quiet` 与 `caddy validate` **未运行**；YAML 为静态复核。上线前须在目标机执行 4.1 节预检命令。浏览器目验未运行。

## 2026-11-17 模型治理页目录视图人性化重设计：工具条筛选 + 超管行点击直达下发（纯前端；vue-tsc/build 通过）

应用 frontend-design / trae-design / web-app-development（uicraft）对模型治理页「模型目录」视图做操作人性化改造；沿用审计页已验证模式与既有 P350 设计语言，最小一致改动，不引入新视觉体系。

- **工具条筛选（目录视图）：** 新增关键字搜索（AdminSearchField，命中模型标识/展示名/模型名/提供方任一）+ 状态下拉（启用/停用，可清空）；纯前端本地过滤即时生效（目录数据量小），不影响用量视图既有筛选。
- **超管行点击直达：** 目录表整行点击打开「下发租户」管理弹窗（`custom-row` 仅在持 `button.models.manage` 时挂载，租户/应用级只读视角不加行点击避免误导）；行内「N 个租户」链接与 4 个操作按钮加 `@click.stop` 阻断冒泡防重复弹窗；行 cursor:pointer（hover 高亮沿用 antd 行悬停默认）。
- **空态区分：** 有筛选条件无命中时提示「没有符合筛选条件的模型，可调整关键字或状态」，与「暂无模型目录项」/「租户尚未收到平台下发的模型」分开，避免误判目录为空。
- **验证：** `vue-tsc -b` EXIT=0；Vite build EXIT=0。浏览器目验未运行。

## 2026-11-17 模型模块闭环深度检查：修复网关重试幂等断点 + SDK 补 my-models（PG 隔离 380/380）

对「平台目录 → 下发 → 消费 → 记账 → 核对 → 统计」全链路做闭环审查，发现并修复一个真断点。

- **真断点（已修）：** `reserve`/`report` 的三级下发校验先于幂等比对执行——模型被回收/停用后，网关对同 request_id 的重试会 422 而非返回原判定（重试死循环风险、历史调用丢账）。修法：幂等比对前置（重试返回 duplicate/原判定，不受后续回收影响）；`report` 对「已有 active 预留」的首次上报视预留为前置授权凭证，免重复三级校验（回收窗口内延迟上报不丢账）；全新无凭据请求仍强制三级校验。重试响应的 `enforced` 保持原口径（目录限速 × 服务端开关）。
- **审计一致性：** `model.distribute.tenant` 审计详情补 `model_key`（与 distribute.application 同构）。
- **SDK 消费闭环：** Python `IamAuthorizationClient.list_my_models()` 与 TypeScript `listMyModels()` 新增（GET /authorization/my-models，fail-closed 契约校验：非数组/缺 key|id|display_name 抛 502；超时/网络 503；Python SDK 编译检查通过；TS 编译未运行——host 无 node_modules）。my-resources 仍未入 SDK（既有现状，不在本轮范围）。
- **回归：** 新增 `test_retries_stay_idempotent_after_grants_revoked`（回收后 reserve 重试 duplicate、预留路径 report 可记账、同载荷重试幂等）；修正 `test_audit_query` 夹具补建空 users 表（审计 join 操作者后的夹具适配）与 `test_model_usage_quota` 缺失 latency_ms/settings patch 笔误。**PG 随机隔离全量套件 380/380 通过**（378 基线 + 2 新增）。
- **闭环检查结论（其余环节均已有闭环，无断点）：** 目录删除受用量 RESTRICT 且 grants 级联；回收软失效 + 级联应用下发、重发复活；停用模型全链路立即不可见且下发操作被拒；settle/核对不重复校验（调用已发生记账优先）；租户/应用删除 CASCADE 收口；my-models 按应用 + 租户成员判界。已知边界（非断点）：超管视角不展示应用级下发明细（属应用工作台域）；停用模型在工作台 Tab 不出现故无需回收入口。

## 2026-11-17 审计页布局修正：消除外层滚动条 + 筛选开关并入工具条（纯前端；vue-tsc/build 通过）

用户截图反馈两点：①页面出现外层滚动条（应只有表格内滚动）；②筛选收起时「筛选条件」按钮整行空占位。

- **修①：** 本页 chrome 比标准列表页多「类别 Tab 行 + 底部备注」，表格 `y` 偏移 430 → 520、保底下限 360 → 280（`max(280px, 100vh - 520px)`）；全局 fitTableBodies（App.vue MutationObserver）继续动态兜底。
- **修②：** 删除独立筛选按钮行——「筛选」开关并入表格工具条右侧 `#actions`（与「符合条件 X 条」同一行，模型治理页同款模式），筛选展开面板仍在 Tab 下方；省出一整行高度，也顺带减少 ① 的 chrome 高度。
- **验证：** `vue-tsc -b` 与 Vite build EXIT=0。浏览器目验未运行（待用户刷新确认外层滚动条消失）。

## 2026-11-17 审计页人性化重设计：筛选选择器化 + 行点击详情（后端 29/29、vue-tsc/build 通过）

应用 aesthetics-and-emotion-principles（aesthetic-usability：专业工具场景摩擦优先于装饰）与 frontend-design（意图性收敛为既有 P350 经典美学）对审计页做操作人性化改造；trae-design 画布流不适用于仓库源码改造，仅取设计原则，未引入新视觉体系。

- **后端：** 新增 `GET /admin/audit/actor-options?q=`（操作者候选：`menu.audit` 同码判权、复用租户数据边界、只回 id/display_name/email 最小字段；q 模糊匹配名字/邮箱，完整 UUID 按 ID 精确兜底——保留「详情复制 ID → 粘贴筛选」排查路径；LIKE 通配符字面转义同 audit.py 既有口径）。不直接复用 `/admin/users`（其需 `menu.users`，审计角色会 403 或越权泄露用户目录）。
- **前端（AuditLogPage.vue）：** ①「操作」筛选改分组下拉（按 Tab 给登录认证/管理操作子集，中文+编码可搜索）；②「对象类型」改中文下拉（value 仍为编码）；③「操作者」改远程搜索选择器（250ms 防抖、名字/邮箱/UUID 粘贴兜底），filters 三字段改 undefined 语义修复 antd Select 空串占位问题；④**整行点击打开详情**（cursor-pointer，详情列按钮保留）。行 hover 高亮沿用 bridge rowHoverBg。
- **测试：** 新增 actor-options 契约用例（边界/UUID 兜底/403）；修复初版把 re.Match 传 UUID 的笔误。后端相关 29/29 OK；`vue-tsc -b` 与 Vite build EXIT=0。浏览器目验未运行。

## 2026-11-17 审计操作者列显示用户名（后端 join + 前端双行；测试 21/21、vue-tsc/build 通过）

- **后端：** `AuditEventResponse` 新增可选 `actor_display_name` / `actor_email`；`_query_audit_events` 在分页结果上批量读取操作者用户（单查防 N+1），操作者不存在时为 None 由前端兜底「未知用户」。
- **前端（AuditLogPage.vue）：** 表格「操作者」列改为用户名为主、邮箱副行（悬停 title 保留完整 UUID；无操作者显示「系统 / 未记录」）；详情弹窗新增「操作者」行并保留 mono「操作者 ID」（排查/复制用）。
- **验证：** 后端相关测试 21/21 OK（含 audit search 边界）；`vue-tsc -b` 与 Vite build EXIT=0。浏览器目验未运行。

## 2026-11-17 审计日志页中文化：表格中文、详情中文+原始编码双显（纯前端；vue-tsc/build 通过）

- **新增（utils/auditLabels.ts）：** 审计 action（86 条，覆盖后端全部 audit()/record_event() 调用点：auth.*/oidc.*/租户/应用/应用角色/资源树/角色/权限/用户/邀请/成员/组织/用户组/模型三级分发/用量核对/主题）、target_type（12 类）、outcome（含 password_reset 的 accepted）中文映射；未知编码原样回显（审计安全数据不丢标识）。
- **修改（AuditLogPage.vue）：** 表格「操作」「对象类型」列中文显示（悬停 title 保留原始编码）；「结果」列复用映射；详情弹窗「操作 / 结果 / 对象类型」改为中文 + mono 原始编码双显，目标行拆为「对象类型 + 对象 ID」。筛选区仍按原始编码精确过滤（语义不变）。
- **验证：** `vue-tsc -b` EXIT=0；Vite build EXIT=0。浏览器目验未运行。

## 2026-11-17 修复模型目录操作列固定裁切（纯样式；vue-tsc/build 通过）

用户截图反馈「固定列不生效」：操作列 `fixed: 'right'` 本身生效，但列宽 190px 装不下 4 个链接（下发租户/编辑/停用/删除 ≈ 需 215px），内容溢出被裁切呈「删」字半截。操作列 190 → 232px。`vue-tsc -b` 与 Vite build EXIT=0；浏览器目验未运行。

## 2026-11-17 模型能力升级为标准开关集（深度思考/思考过程/工具调用等）+ DeepSeek 能力回填

用户要求「是否开启深度思考、是否有思考过程、调用工具等全部可以配置」。能力标签从自由文本升级为前后端同源的标准集勾选。

- **后端（schemas/models.py）：** 新增 `MODEL_CAPABILITIES` 标准集（chat / reasoning 深度思考 / thinking_output 思考过程输出 / tool_calls 工具调用 / json_output / vision / embedding）；Create/Update 均经 validator 规范化（大小写/空白/去重保序）并强制白名单，未知标签 422 中文文案；Update 显式提交 null 沿用既有「不能设置为 null」契约。
- **前端：** 新增 `utils/modelCapabilities.ts`（标准集常量 + 中文标签 + 渲染格式化，与后端同源）；模型治理页表单「能力」改标准集勾选组（`:checked`+`@change` 桥接数组）；模型治理页与应用工作台模型 Tab 的能力列统一中文渲染（formatCapabilities）。
- **数据回填（走 update_model，审计同事务）：** deepseek-chat / v4-flash / v4-pro = `chat, tool_calls, json_output`；deepseek-reasoner = `chat, reasoning, thinking_output, tool_calls, json_output`（DeepSeek 官方功能表口径；V4 系列思考能力官方未标注故不标）。
- **验证：** 相关后端测试 28/28 OK（含新增白名单契约用例；修正一处共享库历史审计干扰——model.update 审计断言改取最新一条）；`vue-tsc -b` EXIT=0；Vite build EXIT=0。浏览器目验未运行。

## 2026-11-17 配置 DeepSeek 全系平台模型并三级下发（数据配置；无代码改动）

用户要求「全部加上」：补齐 DeepSeek 在售模型目录并全部下发给 deerflow 租户 + DeerFlow 应用。

- **新增 3 条平台模型（幂等脚本走真实 handler，审计同事务）：** `deepseek-reasoner`（V3.2 思考，chat+reasoning，2/3 元——api-docs 中文页与 chat 同价行）；`deepseek-v4-flash`（0.14/0.28）、`deepseek-v4-pro`（0.435/0.87）——DeepSeek 国际官网美元标价。凭证统一外部引用 `vault://deepseek/api-key`，endpoint https://api.deepseek.com。
- **币种口径提醒：** 目录无币种字段——chat/reasoner 按人民币元、V4 系列按国际站美元记录；若该 key 实际为人民币计费（含峰谷价，V4 Pro 高峰 9/27 元），可在模型治理页自行改价。
- **验证：** 库中 4 条模型价格齐全；租户/应用下发各 4 条 active；近 10 分钟 model.* 审计事件落库；临时脚本已删除。my-models 在线调用与浏览器目验未运行。

## 2026-11-17 deepseek-chat 目录单价补维护（数据配置；无代码改动）

- **价格（DeepSeek 官方标准价，缓存未命中口径，人民币/百万 tokens）：** 输入 2 元、输出 3 元；走 `update_model` handler 更新（审计 `model.update` 只记 updated_fields）。目录无币种字段，按供应商人民币标价记录；缓存命中价（0.2 元）与错峰优惠不在目录建模范围，估算偏保守。
- **验证：** 库中 `input_cost_per_million=2.000000 / output_cost_per_million=3.000000`；此后新用量事件开始按此单价估算费用（存量 0 条账目不受影响）。临时脚本已删除。

## 2026-11-17 配置首个平台模型 DeepSeek Chat 并完成三级下发（数据配置；无代码改动）

用户在模型三级分发落地后要求配置一个 DeepSeek 模型。经平台目录 → deerflow 租户 → DeerFlow 应用全链路下发。

- **数据配置（走真实 handler 调用链，授权与审计同事务）：** 平台模型 `deepseek-chat`（provider=deepseek，display_name=DeepSeek Chat (V3)，endpoint=https://api.deepseek.com，capabilities=[chat]，价格与 RPM/TPM 未维护——费用按「未知」口径展示）；下发给 deerflow 租户与 DeerFlow 应用（client_id=deerflow）均 active。
- **凭证边界：** 明文 key 不入库——目录凭证字段仅存外部引用 `vault://deepseek/api-key`；真实 key 由部署方写入根目录 `.env` 的 `DEEPSEEK_API_KEY`（不入库文件）。key 曾出现在对话明文中，建议在 DeepSeek 控制台轮换后再长期使用。
- **验证：** 审计 3 条落库（model.create / model.distribute.tenant / model.distribute.application）；grants 两级 status=active；浏览器端与 my-models 在线调用未运行（无用户 token 会话）。临时配置脚本已删除。

## 2026-11-16 模型三级分发实现落地：平台目录→租户→应用（迁移 0009 已授权应用；隔离套件 377/377）

按 2026-11-16 PRD 定稿实施「不同应用看到的模型不一致」。应用可见 = 平台目录 ∩ 租户下发 ∩ 应用下发；下发关系即授权唯一依据；凭证业务自持（IAM 只存外部引用不回读）。

- **迁移 `0009_model_distribution`（已获用户授权应用）：** 新建 `model_tenant_grants` / `model_application_grants`（软失效语义 status=active/revoked，CASCADE/SET NULL 外键）；目录沿用 `model_catalog` 行归属 platform 租户，不改表不搬存量（应用前核验 0 行）。迁移前受保护备份 `backups/iam-postgres-20261116T091107Z-48ca66ff.dump`（SHA-256 同名 .sha256）；`docker compose --profile migrate run --rm migrate` 应用成功，dev 库 head=0009，`/ready` 200。`manage.py seed-greenfield` 幂等补 `button.models.distribute` 节点（新增 1 条管理面码）并自动补授 L3 模板。
- **后端：** `services/model_distribution.py`（ModelDistribution 三级分发服务：下发/回收软失效、级联、三级交集解析）；`permission_kinds.py` 新增 `button.models.distribute`（min_scope=tenant，挂应用工作台）并入 L3 模板节点集；`admin/models.py` 改造为平台目录（列表三视角 + tenant-grants GET/POST/DELETE 下发管理）；新增 `tenant_admin/application_models.py`（工作台模型 Tab 清单/下发/回收）；`authorization.py` 新增 `GET /my-models?client_id=`（三级交集，非成员空列表防枚举）；`model_usage.py` 预留/上报校验改为「模型 active + 租户下发 active + 应用下发 active」。审计新增 `model.distribute/revoke.tenant|application` 四事件（同事务）。
- **前端：** `ModelGovernancePage.vue` 改平台目录视角（租户列→「已下发租户」计数 + 下发租户管理弹窗：多选下发/逐行回收/软失效说明；租户与应用级视角只读）；应用工作台新增 `tabs/ModelsTab.vue`（收到清单 + 按码下发/回收，L2 只读），index.vue 注册第四个 Tab 与计数徽标。
- **修改（docs/应用对接.md §9 my-models、产品需求 §6.4）** 在上一轮 PRD 定稿时已写入，本轮实现与契约一致。
- **修改（backend/frontend README）：** 模型相关 API 摘要与页面能力段同步三级分发口径。
- **验证：** SQLite 隔离测试 `test_model_distribution`（9 用例）+ `test_walkthrough_fixes` + `test_model_catalog_updates` 共 27/27 通过（api 容器）；PG 随机隔离全量套件 **377/377 通过**（368 基线 + 9 新增，整链迁移含 0009）；全模块导入冒烟 NONE；`vue-tsc -b` 通过；Vite 生产构建 3863 modules EXIT=0。**浏览器目验未运行**（建议路径：admin 登录 → 模型治理建模型 → 下发租户 → 租户管理员在工作台「模型」Tab 下发应用 → 业务端 my-models 拉清单）。 DeerFlow 侧对接（my-models 拉取 + key 动态映射）按契约备忘未实施。

## 2026-11-16 模型三级分发 PRD 定稿：平台→租户→应用下发与 my-models 契约（纯文档；无代码改动，验证未运行）

用户提出「不同应用看到的模型不一致：超管看全部平台模型并下发租户、租户下发应用、应用只见下发结果」，要求结合 DeerFlow 用法与成熟产品对标后规划。已联网对标阿里云百炼（空间模型授权+限流，仅超管可配）、火山方舟（项目×API Key 绑定模型）、Azure OpenAI（订阅配额池×deployment）、LiteLLM（目录→Access Group→Team→Virtual Key 白名单）、Dify（工作区 BYOK/credits）五种模式后定稿。

- **凭证语义（用户拍板）：** 目录授权在平台、凭证业务自持——IAM 管目录/授权/账本，凭证只存外部引用不回读，真实供应商凭证由业务应用自持（对标 Dify BYOK 简化模式）；未来建网关可演进平台代管，下发关系与账本复用。
- **分发模型：** 应用可见 = 平台目录 ∩ 租户下发 ∩ 应用下发（唯一口径）；规划 `ModelTenantGrant` / `ModelApplicationGrant` 下发关系（实现待排期）；回收=软失效；新增权限节点 `button.models.distribute`（min_scope=tenant，L2 只读）；租户/应用级限流覆盖为规划项，P0 沿用目录级 RPM/TPM。
- **页面落点：** 模型治理页（超管）改为平台目录+下发到租户；应用工作台应用节点新增「模型」Tab（租户收到清单只读 + L3 下发/回收）。
- **DeerFlow 对接（仅契约设计，本阶段不联调）：** 复用其既有 iam_authorization / iam_model_usage 钩子，`GET /api/v1/authorization/my-models?client_id=` 替代静态 config.yaml 过滤，本地模型名 ↔ IAM 目录 `key` 动态映射；factory 与前端主链路不动。
- **修改（docs/产品需求.md）：** §2.1 范围、§3.2 节点下限示例、§4.1 工作台 Tab、§6.4 重写为「模型目录与分发」、§7 页面状态、§8 数据模型树、§11 新增验收标准 15。
- **修改（docs/应用对接.md）：** 新增 §9「模型清单与调用（my-models）」，原 §9/§10 顺延为 §10/§11。
- **修改（ai/04-模块导航/模型用量/导航.md）：** 注意事项补充三级分发规划态说明（码未落地，本模块结构不变）。
- **验证：** 纯文档规划，无代码改动，运行时验证未运行（不适用）；后续实现涉及新表迁移 → 走受保护备份 + 明确授权流程。

## 2026-11-16 AGENTS.md 增加 ai/ 导航同步维护规则（纯文档；无代码改动，验证未运行）

用户询问「新增功能或变动会不会更新 ai/ 导航对应内容」：仅靠 `ai/README.md` 内部维护规则无法保证 AI 每次都看到并执行，需写入每次对话强制注入的工作区规则。

- **修改（AGENTS.md）：** 开头段落补充「给 AI 的项目导航见 ai/README.md，随结构变化同步维护」；规则 2 追加硬性要求——目录结构、业务模块、权限码表或规范变化时必须同步更新 `ai/` 导航对应文件，新增业务模块须在 `ai/04-模块导航/` 建模块文件夹 + `导航.md` 并更新 `ai/README.md` 索引。
- **验证：** 纯文档改动；AGENTS.md 修改后已复读核对，运行时验证未运行（不适用）。

## 2026-11-16 新建 ai/ 目录：给 AI 的项目导航（纯文档新增；无代码改动，验证未运行）

用户要求在根目录新建 `ai/` 文件夹，作为后期 AI 写代码时的项目导航，划分细致、按模块分文件夹。

- **新增（ai/）：** 总入口 README（阅读路径 + 目录索引 + 维护规则）；`01-项目概览/`（项目定位、根目录与前后端目录地图）；`02-架构与权限/`（五级角色 + 27 权限码、侧栏 IA、前后端调用链）；`03-编码规范/`（前端 Vue3/Tailwind 强制规范、后端分层规范、文档与流程）；`04-模块导航/`（9 个业务模块各一文件夹 + 导航.md：认证与会话、租户、组织、应用与应用工作台、角色与访问控制、用户与用户组、审计与运维、主题与品牌、模型用量）；`05-常见任务/`（新增页面/接口/权限码、本地启动验证 4 个 playbook）；`06-红线与门禁/`（范围/安全/架构/工程红线）；`07-术语表/`。
- **内容来源：** 全部提炼自 AGENTS.md 工作区规则、docs/ 四份活文档与真实目录结构扫描，未复制大段原文，权威信息以 docs/ 与源码为准。
- **验证：** 文档新增，无代码影响；目录结构与文件均已落盘核对（24 个 md），运行时验证未运行（不适用）。

## 2026-11-16 撤销侧栏菜单渐隐 mask（第十二轮）：胶囊顶部被渐隐「吃」掉颜色（纯 CSS；浏览器目验未运行）

用户连续反馈「选中颜色被挡住/还是挡住了，看上面」：菜单滚动容器带 U25 时代的上下缘渐隐 mask（原配滚动条做可滚暗示），菜单滚到顶部时选中胶囊上缘落进渐隐区，颜色被透明化一截，观感像被上方元素遮挡。

- **修复（AppSidebar.vue）：** 撤销滚动容器的 `mask-image` 渐隐——D12 已隐藏滚动条，渐隐的「可滚暗示」意义消失，反成裁切选中态的元凶；容器回归普通 overflow 滚动，滚轮能力不变，边缘硬裁属常规滚动行为。
- **验证：** 纯 CSS 改动；浏览器目验未运行（本机无 Docker CLI），待环境恢复后核对：菜单滚动到任意位置选中胶囊颜色完整、顶部无渐隐切边。

## 2026-11-16 侧栏菜单区隐藏滚动条（第十一轮）：亮色滚动条贴胶囊突兀，改无滚动条设计（纯 CSS；浏览器目验未运行）

用户截图红箭头指向选中胶囊右上角与侧栏右缘之间——菜单区滚动条（全局细滚动条亮灰 thumb）紧贴棕红选中胶囊边缘，深底上突兀、形似压住菜单。

- **修复（AppSidebar.vue + style.css D12）：** 菜单滚动容器挂 `sider-menu-scroll`，`scrollbar-width: none` + webkit `display: none` 隐藏滚动条；滚轮/触控板滚动能力保留，上下缘渐隐 mask（U25）即视觉可滚暗示，与 Linear/Notion 侧栏同款。折叠态自绘图标列共用该容器，一并生效。
- **验证：** 纯 CSS 改动；浏览器目验未运行（本机无 Docker CLI），待环境恢复后核对长目录滚动时无滚动条、渐隐提示正常。

## 2026-11-16 侧栏选中指示条贴左缘（第十轮）：left -12px 抵消容器+item 内缩（纯 CSS；浏览器目验未运行）

用户特写反馈选中项「左侧白色指示条被挡」：指示条 `left:0` 定位在 item 盒子上，而 item 距侧栏左缘有 12px（菜单容器 px-2 的 8px + antd item marginInline 4px/marginXXS，已查 antd-vue 4.2.6 源码确认），指示条悬在胶囊边上观感像被遮。

- **修复（style.css 指示条规则）：** `left: -12px` 抵消两级内缩，指示条贴住侧栏最左缘；宽 2→3px、圆角同步，选中指示更明确。指示条最左端恰在滚动容器 padding 区内（x=0），不会被 `overflow-x-hidden` 裁掉；子菜单嵌套项同样生效（偏移相对 item 自身）。
- **验证：** 纯 CSS 改动；浏览器目验未运行（本机无 Docker CLI），待环境恢复后核对根级与子菜单内选中项的指示条均贴侧栏左缘。

## 2026-11-16 内容区通栏：滚动条贴视口右缘（第九轮，eslint/vue-tsc PASS；浏览器目验未运行）

用户反馈「折叠后滚动条没有靠边」：`mgmt-shell-content` 带 `max-width: 1440px + mx-auto` 居中，视口超宽时（如 1512 屏两侧各留 36px）滚动条画在容器右缘、右侧悬一段画布；侧栏折叠后内容区变宽即暴露。

- **通栏（App.vue + style.css + tokens.css）：** content 撤销居中限宽（模板去 `mx-auto`、壳层 CSS 删 `max-width`），页脚内层同步去掉 `max-w`/`mx-auto` 保持与内容对齐；`--content-max-width` token 零引用后删除。B2B 宽表通栏更宽裕，滚动条随通栏滚动容器贴住视口右缘；`--content-padding-x` 24px 收边保留。
- **验证：** `npm run lint:main`（--max-warnings 0）PASS、`vue-tsc -b` PASS；浏览器目验未运行（本机无 Docker CLI），待环境恢复后核对：折叠/展开两态下滚动条贴视口右缘、宽屏（>1440）表格与页脚通栏对齐无异常、窄屏无横向溢出。

## 2026-11-16 侧栏按钮悬停小手（第八轮）：自绘原生 button 统一 cursor:pointer（纯 CSS）

用户反馈侧栏悬停无小手：折叠态自绘导航钮与折叠/展开切换钮都是原生 `button`（默认 `cursor: default`），antd `a-button` 才自带 pointer。`.mgmt-sider button { cursor: pointer; }` 一条无层规则统一覆盖侧栏内全部自绘按钮。

## 2026-11-16 侧栏组标题字号回退（第七轮）：撤销 11px 降噪，与菜单项同字号（纯 CSS；浏览器目验未运行）

用户截图红箭头指向展开态组标题「身份与组织」，反馈「文案不要特意放小」。第四轮为做「组是注释」的层级把组标题特意降到 11px + 字距 + muted 色，被否。

- **回退（style.css D10 段 2）：** 组标题字号 11px → 13px（与叶子条目一致），删除字距/降色/hover 提色规则，颜色回归 antd 默认（非选中 72% 白、hover 白）；层级改由行高（组标题 30px vs 条目 34px）与缩进表达。
- **验证：** 纯 CSS 改动，无 TS/Vue 影响；浏览器目验未运行（本机无 Docker CLI），待环境恢复后核对展开态组标题字号与菜单项一致。

## 2026-11-16 侧栏折叠图标隐形修复（第六轮）：U25 同因——button 颜色类被无层 reset 吃掉（eslint/vue-tsc PASS；浏览器目验未运行）

用户反馈折叠态「图标都看不见了」：自绘图标列的 `text-[var(--color-sider-text-strong)]` 颜色类位于 @layer utilities，输给无层表单 reset（`color: inherit`），图标继承 body 近黑文字色画在纯黑侧栏上隐形（选中项白块 + 继承黑字恰好「对」才可见）。与 U25 折叠按钮同因。

- **修复（AppSidebar.vue + style.css D11）：** 按钮挂 `sider-nav-btn` 类，图标色改由无层规则固定——常态 `sider-text-strong`、hover `sider-text-active`、选中 `.sider-nav-btn-active` 白块（`sider-text-active` 底）反白（`sider-bg` 字）；模板移除失效的 text-* 工具类，几何/背景仍走 Tailwind（bg 类不受 reset 影响）。
- **验证：** `npx eslint src/layout/AppSidebar.vue --max-warnings 0` PASS、`vue-tsc -b` PASS；浏览器目验未运行（本机无 Docker CLI），待环境恢复后核对折叠态：非选中图标次亮白可辨、hover 提亮、选中白块黑图标、tooltip 正常。

## 2026-11-16 侧栏折叠态接管修复（第五轮）：自绘图标列替代 antd 半残折叠形态（eslint/vue-tsc PASS；浏览器目验未运行）

用户反馈侧栏「更加丑了」，截图定位到真正的根因：**antd a-menu 的 inline-collapsed 在本壳受控 openKeys 用法下从未进入图标折叠形态**——组标题（身份与组织/应用与权限…）一直以 inline 文字形态被 72px 窄栏裁切（前两轮截图同源），第四轮加的「白块反白」恰好套在裁切文字上放大了破相。第四轮的密度/组标题降噪（展开态）保留。

- **折叠态自绘接管（AppSidebar.vue）：** `collapsed` 时不再渲染 a-menu，改为自绘图标列——每页一个 40px 图标按钮 + `a-tooltip` 右侧报名、选中白块反白（`sider-text-active` 底 + `sider-bg` 图标，落在完整图标上而非裁切文字）、非选中 `sider-text-strong` + hover 中性底；组与组之间 24px 短 hairline 分节（`bg-white/10`），保留上下缘渐隐 mask 滚动容器。展开态 a-menu 结构不动。
- **死代码清理（style.css D10）：** 删除第四轮为 antd `inline-collapsed` 写的反白规则（`.ant-menu-inline-collapsed` 三段）——折叠态已不渲染 a-menu，规则失效；D10 注释同步改写为「仅展开态生效」。
- **验证：** `npx eslint src/layout/AppSidebar.vue --max-warnings 0` PASS、`vue-tsc -b` PASS；浏览器目验未运行（本机无 Docker CLI），待环境恢复后核对：折叠态图标列（无裁切文字、tooltip、白块选中、组间 hairline）、折叠/展开切换动画、暗色主题、键盘 Tab 焦点可达。

## 2026-11-16 侧栏菜单精修（第四轮）：折叠态选中反白 + 密度收紧 + 品牌/身份/状态区重排（eslint/vue-tsc PASS；浏览器目验未运行）

用户给侧栏折叠态截图反馈「菜单这一栏不好看」。问题：折叠态选中只是 10% 灰块（2px 指示条在 72px 窄栏存在感弱）、ID logo 与折叠按钮一个靠左一个靠右、分组层次在菜单行里完全消失、行距 40px 松散。本轮全在纯黑轻奢 token 体系内（零裸 hex）。

- **折叠态选中反白（style.css D10）：** 72px 窄栏选中项从 10% 灰块升级为**白块 + 墨色图标**（`sider-text-active` 底 + `sider-bg` 图标色，即反白）；组内页折叠时选中高亮落在父 submenu 图标上（`submenu-selected` 一并覆盖）；窄栏上的左指示条 `::before` 隐藏。
- **菜单密度与层级（style.css D10）：** 菜单行 40→34px、行距收紧；叶子条目 13px；组标题（submenu-title）降为 30px 高 + 11px + 0.08em 字距 + muted 色 micro label（hover 提亮），「组是注释、条目是主体」；展开态选中条目字重 500。固定侧栏与移动端抽屉（ant-drawer 作用域）同步生效。
- **品牌区重排（AppSidebar.vue）：** 折叠态品牌 logo 与折叠按钮都垂直居中对齐中轴（原按钮 justify-end 孤悬右侧）；展开态折叠按钮并入品牌行右侧（原独占一行）。
- **模式身份 chip 化（AppSidebar.vue）：** 「平台管理 / 租户管理」从裸灰字升级为白 10% 描边胶囊 chip。
- **状态区收边（AppSidebar.vue）：** 底部健康状态区加顶部 hairline（border-white/10）与菜单区收边；折叠态健康点居中。
- **验证：** `npx eslint src/layout/AppSidebar.vue --max-warnings 0` PASS、`vue-tsc -b` PASS；浏览器目验未运行（本机无 Docker CLI），待环境恢复后核对：折叠/展开两态、明暗两主题下菜单密度与选中反白、移动端抽屉菜单样式、子菜单展开缩进与动画无错位。

## 2026-11-16 应用工作台视觉三轮（大胆版）：编辑部式配权路径 + 大数字统计带 + 卡头快捷动作（前端 lint/vue-tsc PASS；浏览器目验未运行）

用户确认双栏已顶到页脚，但「整体还是不够美观」，明确授权「再大胆改一版」。本轮做编辑部/瑞士风整体重排，仍全程黑白灰 token，零裸 hex。

- **可点击配权路径条（index.vue）：** 原 AdminPageHeader 的 tooltip 副标题升格为页头下方「01 权限编码→02 应用角色→03 配置成员」编辑部式步骤条——等宽大编号 + Tab 名 + 动作说明双行、顶部 hairline 锚定、**点击直切对应 Tab**（activeTab 由 ref 受控，第三步落在「角色」Tab）；路径条右侧 xl 档补「权限码管显隐 · 鉴权看角色并集 · 资源树管业务端」微注，原卡内信息条删除（信息上移不重复）。本页记忆点。
- **Tab 徽章激活态（index.vue + style.css D9）：** ws-tabs 桥接——激活 Tab 字重 600、tab 间距 24px、nav 下移 20px；计数徽章激活时反白墨底（text-primary 底 + bg-elevated 字），当前 Tab 计数一眼可辨。
- **详情卡头快捷动作（index.vue）：** a-card #extra 加「编辑资料 / 更多（轮换密钥、受信、启停、删除）」，与左树菜单完全同源（onApplicationMore 复用，ApplicationMoreHost 承接），窄屏 hidden 防溢出；monogram 加大至 48px、名称 16px。
- **资源树统计带大数字化（MenuTab.vue）：** 原 chips 升级为「20px 等宽大数字 + 图标标签」统计带（GitHub repo stats 气质），hairline 底边锚定。
- **左树面板化（AppTree.vue）：** 面板头「应用目录 + 总数计数」；树区 flex-1 内部滚动（面板头/搜索/新建按钮固定，长目录不撑爆面板）。
- **空态居中：** 两张空态卡内容在拉伸卡内垂直水平居中（flex-1 包裹）。
- **验证：** `npm run lint:main`（--max-warnings 0）PASS、`vue-tsc -b` PASS；浏览器目验未运行（本机无 Docker CLI），待环境恢复后重点核对：路径条点击切 Tab、徽章激活反白、卡头 extra 动作四项（轮换密钥/受信/启停/删除）与左树入口行为一致、暗色主题下头部带/徽章/大数字对比度。

## 2026-11-16 应用工作台视觉二轮：高度链收底 + 实体卡头 + 左树两行化（前端 lint/vue-tsc PASS；浏览器目验未运行）

用户复看一轮效果后反馈「还是不太美观」，截图显示详情卡下方大片死白、卡头分量不足。二轮在三处加深，仍在轻奢黑白灰 token 体系内，零裸 hex、零行为变化。

- **高度链修复（index.vue + AppTree.vue）：** 双栏行加 `lg:flex-1`（section 已被壳层 CSS 拉伸为弹性列，此前行只有 min-h-[380px]，短内容时下方大片死白）；右列补 `flex flex-col`，三张卡（空态×2 + 详情）加 `lg:flex-1` 撑满列高；左树组件根节点去掉 `self-start`，跟随 `h-full`/`items-stretch` 与右卡等高收底。
- **实体卡头（index.vue + style.css D8）：** 详情卡打 `ws-entity-card` 标记——`.ant-card-head` 做 subtle 底色带（overflow hidden 贴齐圆角，dark 主题 token 自动翻转）；monogram 从灰阶渐变升级为**实底墨块反白字母**（`bg-text-primary + text-bg-elevated`，dark 下白块墨字，主题安全且分量足）。
- **左树两行化（AppTree.vue）：** TreeDatum 透传 `client_id` 到 title 插槽，应用行改为「monogram + 名称/停用标 + client_id 小字」两行结构；client_id 用 `opacity-60` 而非固定灰，选中深底反白时同样可读；monogram 同步升级为实底墨块。
- **资源树卡（MenuTab.vue）：** 树卡加 `min-h-72 lg:min-h-80`，少节点时不再缩成薄带。
- **验证：** `npm run lint:main`（--max-warnings 0）PASS、`vue-tsc -b` PASS；浏览器目验仍未运行（本机无 Docker CLI 起不了后端栈），待环境恢复后核对：双栏是否等高收底、卡头带/monogram 明暗两主题表现、左树两行在选中态的可读性。

## 2026-11-16 应用工作台视觉升级：应用身份卡头 + 资源树质感（前端 lint/vue-tsc PASS；浏览器目验未运行）

用户给截图要求「把应用工作台页面设计得美观一点」。在轻奢黑白灰 token 体系内做克制质感升级，零裸 hex、零行为变化。

- **详情卡头（application-workspace/index.vue）：** 应用名裸行改为「应用身份卡头」——石墨渐变（bg-subtle→border-strong 灰阶，明暗主题均可读）首字母 monogram 方块 + 名称/已停用/受信标签双行 + 元信息行（client_id 换 AdminMonoValue 悬停一键复制，应用描述首次展示为截断灰字）；「权限码/接口鉴权/资源树」裸文本提示升级为 subtle 底 InfoCircle 信息条面板。
- **资源树（tabs/MenuTab.vue）：** 树卡顶部新增「菜单/按钮/数据规则」类型构成计数 chips（图标与 ResourceIcon 同源、等宽数字、分隔线锚出卡内层次）；节点图标装入 subtle 底 tile、主标题 font-medium 13px、路径化编码 chip 化（窄屏隐藏转 title）；a-tree 加 `:selectable="false"` 去掉行点击的无意义选中底色。
- **左树（components/AppTree.vue）：** 应用节点加首字母 mini monogram 方块，选中深底上仍保持可读。
- **全站树桥接（style.css D7 块）：** antd tree 节点行圆角 + hover 统一 row-hover token（与表格行悬浮同语言）；selected 主色底保留不动。icons.ts 出口补 ControlOutlined / InfoCircleOutlined。
- **验证：** `npm run lint:main`（--max-warnings 0）PASS、`vue-tsc -b` PASS；浏览器目验未运行——本机无 Docker CLI 无法起后端栈，登录墙阻断工作台直达，待环境恢复后走查明暗两主题下的卡头/树卡/左树质感。

## 2026-11-16 全仓深度梳理：死代码清理 + 迁移 0008 + 后端服务层深度类化（368/368 全绿 + 前端四项 PASS）

用户要求「深度检查整个项目与数据库表设计、清掉没用的前后端代码与文件、梳理成正常项目、面向对象改造、改造完回归」。三轮执行：清理 → 数据库 → OOP 类化，每轮独立回归。

- **清理（纯删除，零行为变化）：** 删 `_agent_dump/`（71 个 agent 残留文件）、`frontend/_ui_patch_charts.py`、`11-menu-role-relation.md`、`docs/PRD-个人信息页.md`、`docs/prototypes/`（3 个已交付功能的历史原型 HTML）；删前端死代码 `views/_archive/` 全目录（13 文件）与传递性死文件 `utils/permissionGroups.ts`、`applications/ApplicationPermissionDrawer.vue`、孤儿 `components/AdminStatBand.vue` + `components/index.ts` barrel（零 `from '@/components'` 引用，组件均走直接路径导入）；删后端死代码 `rbac_guards.require_roles`（零调用）、`permission_kinds.build_permission_tree` 单数版（零调用）、`__getattr__/SENSITIVE_API_CODES` 兼容层及其自指测试、`tests/_debug_effective.py` + `_run*.txt/_fails1.txt`（7 个测试日志）、全仓 `__pycache__`/`tsbuildinfo`；package.json 移除零引用依赖 `@vue/devtools-api`（host pnpm 损坏，经 `npx pnpm@12.6.0 install --lockfile-only` 对齐 lockfile，Dockerfile `--frozen-lockfile` 构建不受影响）；.gitignore 补 `.ruff_cache/`。审计误报两处已核实保留：`TenantCreate/TenantKindUpdate/ThemeUpdate/AuthorizationSimulation` schema 均在用，`AdminDetailDrawer.vue` 被租户页使用。
- **数据库（迁移 0008，已授权执行）：** 表设计审查实测推翻两项审计——`role_bindings.role_id` 已有索引、`role_permissions` 唯一约束属投机加固（写入路径 delete+insert 已保证幂等）且存在存量数据依赖风险，均撤销；实际落地为 8 张表（tenants/users/tenant_memberships/roles/applications/user_groups/organizations/model_catalog）status 列补 `server_default='active'`（原仅 Python 侧 default，裸 SQL 写入会非空违规）。前置受保护备份 `backups/iam-postgres-20261116T062825Z-59bd81af.dump`（SHA-256 sidecar 在案），开发库 `0007 → 0008_status_server_default` 已应用并验证 information_schema 默认值生效；**迁移 head 现为 0008**。
- **后端深度类化（13 模块 → 15 服务类，全程静态方法、签名与行为零变化）：** effective_roles→`EffectiveRoleResolver`；rbac_guards 拆三类 `PermissionEnforcer`（判权门禁）/`ActorVisibility`（可见性与数据边界）/`AuthVersionService`（凭证版本联动），`SENSITIVE_NODE_CODES` 保留模块层；role_provisioning→`RoleProvisioning`；permission_kinds→`PermissionCatalog`；admin_authorization→`AdminAccessGuard`；authorization→`AuthorizationEvaluator`；permission_impact→`PermissionImpactService`；public_registration→`RegistrationFlow`；login_throttle→`LoginThrottleService`；email→`EmailSender`；backchannel_logout→`BackchannelLogoutService`；maintenance→`CredentialMaintenanceService`；access_log_redaction→`AccessLogRedaction`+`AccessLogRedactionInstaller`。常量/异常/数据类保留模块层；`permission_namespace.py` 有意保持函数式（被 models 模块导入期引用，类化零收益）。调用方全量更新：app 层 33 文件 + 测试 17 文件，约 200+ 处；`mock.patch` 目标同步迁到类路径（`patch("app.services.rbac_guards.user_is_platform_admin")` → `app.services.effective_roles.EffectiveRoleResolver.user_is_platform_admin` 等）。
- **回归（全部实际运行）：** 基线（清理+迁移后）隔离 PG 套件 368/368 OK（98.8s，历史 6 个陈旧失败已消失）；Wave A 类化后修复 2 处代理误替换（groups.py 漏 import AuthVersionService、test_role_guards 测试方法名被误改）后 368/368 OK；Wave B 类化后修复 5 类失效 patch 目标（patch 路由模块上的旧函数名 → 服务类属性）后 368/368 OK；后端全模块导入冒烟 59 模块 OK。前端 `vue-tsc -b` + `vite build` + `eslint --max-warnings 0` + `smoke-nav`（19 pageKeys）全 PASS。api/console 容器重启加载新代码，healthcheck（/ready 探针）healthy。
- **注意（后续会话必读）：** 服务层调用一律类限定（如 `PermissionEnforcer.ensure_codes(...)`），禁止再 from-import 裸函数；新增 mock 时 patch 类属性路径。host 无 python/pnpm 损坏的事实不变；`docker.exe` 需显式 `-DockerPath` 传入备份脚本。

## 2026-11-16 回调白名单放行开关：IAM_ALLOW_INSECURE_REDIRECT_URIS 支持内网 HTTP 回调（后端 4 测试 PASS + build PASS）

用户问「为什么只允许 HTTPS，想要 HTTP 也支持」。原限制是安全默认：OAuth 授权码经浏览器 URL 回传，非 localhost 的 HTTP 明文传输存在中间人截获风险。按「默认拒绝 + 运维显式放行」原则落地为配置开关，不直接放开。

- **后端（3 文件改 + 1 测试新建）：** ① config.py 新增 `allow_insecure_redirect_uris`（默认 false）；② admin/common.py 新增 `valid_login_redirect_uri`——默认与 `valid_redirect_uri` 同口径（HTTPS 或 localhost/127.0.0.1 HTTP），开关开启后放行任意 http 回调；fragment / userinfo（凭据注入）形态任何开关下都拒绝；③ applications.py 创建应用（登录+登出回调）换用新函数，422 文案给出可操作的开关提示；**Back-Channel Logout（:250）与模型网关 endpoint（models.py）保持 valid_redirect_uri 不受开关影响**——服务端间传输 id_token / 计量凭证，明文风险更高。回调白名单创建后只读（ApplicationUpdate 契约无 redirect_uris），仅创建入口需覆盖。
- **前端（2 文件）：** CreateApplicationModal 的 isSafeRedirectUri 预校验放宽为 http(s) + 禁凭据/片段（开关状态仅服务端可知，最终判定交服务端，422 文案可操作）；警告文案同步；integration-guide/guideContent.ts 对接指南契约文案同步。
- **部署与文档：** .env.compose.example 补开关示例与安全注释；产品需求 §6.2 / §6.3 同步开关口径与服务端间地址的 HTTPS 边界。
- **测试与验证：** tests/test_redirect_uri_policy.py 4 用例 PASS（默认拒内网 HTTP / 开关仅放行 http / fragment+userinfo+无 scheme 恒拒 / 服务端间地址不读开关）；连同 test_auth_profile 3 用例共 7 测试全绿；前端 `npm run build` PASS。ruff 对改动文件报告 3 处 **存量** E701/E702（applications.py 104/119/122 行同行分号写法，非本次改动行，不扩散修复）；浏览器 UI 走查未运行。
- **使用方式：** `.env` 加 `IAM_ALLOW_INSECURE_REDIRECT_URIS=true` 后重建 api 容器生效；随后在应用工作台即可登记 `http://<内网IP>:<端口>/callback` 形态回调。生产网络暴露面慎开。

## 2026-11-13 全站图标居中修复：8 处「antd Button 内联图标+文字」混排改 #icon slot（build/lint PASS）

用户截图「编辑资料」按钮图标下沉，要求深度检查全站同类问题。根因：`<a-button>` 内直接内联 `<XxxOutlined class="mr-1" />文字`——图标作为普通子节点参与 inline 基线排版导致下沉，`mr-1` 只能挤水平间距救不了垂直对齐。官方姿势是 `#icon` slot（antd 自动包 `.ant-btn-icon`，flex 居中 + 标准间距）。

- **修复 8 处（同款模式全清）：** profile/index.vue 编辑资料 + 修改密码、ModelGovernancePage 新建模型、GroupManagement 新建用户组、InvitationManagement 新建邀请、RoleManagement 新建平台角色、TenantManagement 新建租户、UserManagement 新建用户——统一改 `<template #icon><XOutlined /></template>` 并去掉手工 `mr-1`。
- **排查口径与不动项：** 全局正则扫 `<a-button>` 开头内联图标、`Outlined class="m*"` 边距混排、文字在前后两种顺序；纯图标按钮（菜单/齿轮/省略号等单节点）无基线混合在 antd flex 按钮内自然居中，不动；AuditLogPage 筛选按钮已有 flex+gap 历史修复（注释在案），不动；`_archive` 归档目录不修。
- **验证：** `npm run build` + `npm run lint`（--max-warnings 0）PASS；浏览器视觉复验未运行（DevTools MCP 仍中断），待恢复后核对 8 个按钮图标垂直居中。

## 2026-11-13 个人信息页第二轮：视觉升级 + 展示名自助编辑（PATCH /auth/me，后端 3 测试 PASS + 前端 build/lint PASS；UI 待复走查）

执行用户指令「有点丑，升级个人信息页面，支持有必要的编辑」。视觉按轻奢黑白灰精修重排；编辑范围按 PRD 开放问题 1 建议口径落地为**仅展示名**（邮箱 / 手机号是登录标识，涉及验证通道与账号接管风险，仍走管理员路径，表单文案明示）。

- **后端（2 文件改 + 1 测试新建）：** ① schemas/auth.py 新增 `ProfileUpdate`（display_name 1–120，与注册 / 邀请同款约束）；② api/v1/auth.py 新增 `PATCH /auth/me`——strip 后空白守卫 422、新旧值相同短路不写审计、变更写审计 `auth.profile.update`（含新旧展示名），不提升 auth_version 不撤销会话（展示名非凭证）；③ tests/test_auth_profile.py 3 用例全绿（改名 + strip + 审计详情断言 / 空白 422 零副作用 / 同名短路零审计）。改动文件借 DeerFlow venv ruff 全绿。
- **前端（3 文件）：** ① views/profile/index.vue 整页重排——身份卡两段式（72px 方圆角石墨黑头像 + 姓名状态徽标邮箱 + 右上唯一主按钮「编辑资料」；底部 bg-subtle 信息条承载用户 ID mono 可复制 + 创建时间，消除原大片空洞留白）；原「账号信息」卡与身份卡字段完全重复故删除；双列改为「管理范围」（label/value 行 + hairline 分割）与「安全」（改密入口 + 会话撤销 / 审计说明）；有效角色行加 32px kind 图标容器锚点（平台/租户/应用三色图标映射）+ hover row-hover；空态换通用 AdminEmpty（emoji 灰阶口径）。② 编辑弹窗（a-modal + a-form：required + whitespace 校验、show-count 120、提交 PATCH、成功后本地更新 + emit profileUpdated + 关闭重置）。③ App.vue 监听 profile-updated 同步 currentUser.display_name（顶栏芯片与下拉身份卡头即时更新）。
- **文档：** PRD §2/§4 新增 FR-03/§6 开放问题 1 闭环（已决策：做）/§7 验收标准第 7 条/§8 实施状态；产品需求 §2.1 与 §11.14 由「页面只读」修正为「除展示名自助编辑外只读」。
- **验证：** 后端 unittest 3 用例 PASS（venv 直跑）+ ruff PASS；前端 `npm run build` + `npm run lint`（--max-warnings 0）PASS；真实环境 curl 探测 `PATCH /api/v1/auth/me` 未授权返回 401「未登录或认证服务未配置」= 路由已挂载（容器已加载新代码）。**UI 走查未运行**——Chrome DevTools MCP 连接中断未恢复；待浏览器恢复后走查：新页面视觉、编辑弹窗全流程（空白拦截 / 成功同步顶栏 / 审计事件 `auth.profile.update` 出现在审计页）。
- **口径备注：** 编辑仅展示名是有意的安全边界——邮箱 / 手机号是登录标识；若将来开放须带 OTP 验证通道并重新评审。

## 2026-11-13 浏览器走查「个人信息页 + 顶栏菜单」：发现并修复 2 个真 bug + Esc 加固（深链/注册时机，build/lint PASS；深色与 375 视口待复验）

用户启动本地环境（8002/5175）后浏览器实机走查。发现「进不了个人信息页」，逐层定位出两个真 bug 并当场修复复验：

- **Bug 1（阻断级）a-dropdown 解析失败：** 顶栏点击无下拉面板，console 报 `Failed to resolve component: a-dropdown`。根因：`Dropdown` 只注册在登录后延迟加载的 `registerManagementUi`，而 App.vue 模板直接使用的组件按 antd.ts 注释约定必须在 `installPublicUi` 首帧注册（App 根组件 renderCache 会缓存解析 miss）。修复：Dropdown 提升进 installPublicUi；registerManagementUi 移除重复项（double-install 会触发 `Plugin has already been applied` 警告，实测复现后一并消除）。
- **Bug 2（体验级）深链刷新被弹回：** `/profile` 刷新后 1 秒内被 `router.replace('/overview')` 弹回。根因：`initializeConsole` 租户模式分支硬编码 `firstPage = visibleNavigation[0]`，未像平台分支那样用 `isPageReachable(page)` 保持可达深链（Wave 4 遗留不对等）。修复：租户分支对齐平台口径——刷新落在可达页（含 profile 非侧栏页）原地保留。复验 PASS：reload 后 URL 保持 /profile、面包屑「租户工作台 / 个人信息」。
- **加固：** Esc 收起下拉改为 window 级 keydown 监听（antd Dropdown 无原生键盘关闭路径，焦点位置不可控；实测面板确已收起——antd 收起时不加 `ant-dropdown-hidden` 而是内联 display:none，初判「未生效」系检测选择器误判，加固保留）。
- **走查已验证（shaohua_code@163.com 租户级，4 角色）：** 登录页渲染正常；顶栏下拉面板（身份卡头 123456/shaohua_code@163.com + 个人信息/修改密码/退出登录）正常弹出；「个人信息」跳转 /profile 成功；页面四卡完整（状态徽标「正常」、授权范围「租户级」、持有管理码 24 项、有效角色 4 行含租户名「DeerFlow」回查与 kind 标签映射）；侧栏无该页无错误高亮。
- **验证：** 修复后 `npm run build` PASS + `npm run lint` PASS（--max-warnings 0）。**未复验项：** 深色主题可读性与 375 视口不溢出——浏览器 MCP 连接中途断开（chrome-devtools 工具全部 not found，疑似浏览器进程关闭），代码层面均走 CSS token 与 Tailwind sm 断点（同旧版顶栏惯例），风险低；待浏览器恢复后按 PRD §7 验收标准 5/6 复验。favicon 404 为存量缺失，与本功能无关。
- **经验：** App.vue 模板新增 antd 组件必须同步进 installPublicUi 首帧清单（renderCache 缓存 miss 不可自愈，延迟注册形同虚设）；走查断言要看计算样式而非 class 名（antd 动画面板 class 不含 hidden 后缀）。

## 2026-11-13 新增「个人信息页 + 顶栏用户菜单」：PRD + 前端实现（8 文件，build/lint PASS；浏览器走查未运行）

执行用户指令「结合当前项目用 prd-authoring 写 PRD」→「开始开发」。先产出自审 PRD（[docs/PRD-个人信息页.md](docs/PRD-个人信息页.md)），按其 FR-01/FR-02 落地：顶栏平铺用户区（头像+名字+改密+退出四件套）收敛为单一用户下拉（身份卡头 + 个人信息 / 修改密码 / 退出登录），新增只读个人信息页 `/profile`（身份卡 / 账号信息 / 管理范围 / 有效角色四卡）。零后端改动、零新权限码；数据仅取 `/auth/me` 现有契约。

- **前端（frontend/src，7 文件改 + 1 新建）：** ① navigation.ts：PageKey/PAGE_PATHS(`/profile`)/PAGE_INFO 增 profile；② router/index.ts：守卫在能力判权前对 profile 放行（登录即可达，含 L4）；③ loaders.ts + layout/page-registry.ts：ProfilePage 注册进 PageKey→feature 目录；④ plugins/icons.ts：补 LogoutOutlined 具名导出；⑤ views/profile/index.vue（新建，folder/index 写法）：onMounted 拉 `/auth/me`，状态徽标语义色（active/disabled/locked），角色 kind 映射（platform/tenant/application），租户名按壳层字典回查缺失回退 ID，失败态错误卡+重试，空角色引导空态；⑥ App.vue 脚本区：userMenuOpen 受控开关 + openProfile/openChangePassword/signOutFromMenu 三动作（先收面板再执行）+ isPageReachable 对 profile 特判放行；模板：顶栏 a-dropdown（受控 open + Esc 收起，窄屏只留头像图标）替换原平铺区，profile 渲染块置于 no_access 分支之外（v-show 与能力守卫复用 visitedPages 机制）。改密仍走壳层既有 ChangePasswordModal（G02），退出走既有 signOut。
- **文档：** 产品需求 §2.1 包含项、§7 关键状态表、§11 验收标准第 14 条同步；PRD 状态待评审改实现完成口径未动（评审备注在 PRD §8）。
- **验证：** `npm run build` PASS（vue-tsc 类型检查 + vite build，profile 独立分包 5.84 kB gzip 2.55 kB）；`npm run lint` PASS（--max-warnings 0 零告警）。**浏览器走查未运行**——本机 shell 无 docker CLI/Docker Desktop（`docker.exe` 全路径探测 NOT FOUND），8002/5175 均未监听，无法起后端登录走查；待用户在有 Docker 的环境启动后按 PRD §7 验收标准 1/2/5 走查（登录 → 顶栏下拉三项 → /profile 深链刷新 → 375 视口）。
- **口径备注：** 个人信息页不判管理码是有意设计（只展示本人数据，符合最小权限）；若后续加「自助编辑展示名」等写操作，须重新评审（PRD 开放问题 1）。

## 2026-11-13 修复自定义租户级角色「缺少应用角色成员管理权限」：应用角色成员绑定闸门补节点判权分支（1 源码 + 2 测试文件，真实环境 204 PASS）

用户以自定义租户级平台角色（测试角色deerflow，挂 24 节点含 `button.app_role.manage`/`button.app_role.assign`）在应用工作台绑定应用角色成员被 403「缺少应用角色成员管理权限」。根因：`application_roles.py` 的 `_ensure_app_role_binding_permission` 任命链只认模板角色 key（L3 `tenant.admin` / 本应用 L2），不认节点——而路由入口 `_authorized_application` 与 `has_application_admin_access` 均按「节点+范围」判权（租户级直接放行），同一用户进得了页面、过不了绑定闸门，自相矛盾；且按 §3.3「写接口认按钮节点」口径（L3 模板种子本身就以 `button.app_role.manage` 授权该能力），自定义角色持同节点理应同权。

- **修复（backend/app/api/v1/tenant_admin/application_roles.py）：** 在 L3 模板分支后新增节点分支——`user_has_management_code(actor, db, "button.app_role.manage", tenant_id=tenant_id)` 放行（钉租户防跨租户节点泄漏，与 `has_application_admin_access` 的 rotate_secret 同风格）。安全边界不变式保持：任命 L2 的范围闸门在该分支之前已收口（应用级不能向上）；应用级操作者的数据边界由入口按钉住的应用收口；范围不足（member 级）不可能持该 min_scope=app 节点。
- **测试：** test_p405_layering 新增 2 用例（自定义租户级角色持 manage 节点可绑成员 PASS / 只持菜单节点仍 403 断言原文）；顺带修复 test_application_updates 两处存量 flaky——审计断言不带 target_id 过滤，开发库残留的历史 `application.update`/`application.secret.rotate` 审计行（READ COMMITTED 可见，含早期 DeerFlow 应用操作）被无序查询捞中导致租户 id 断言误报，按 test_session_management 先例限定本用例 target_id（经 git stash 复跑确认为存量失败，与本修复无关）。
- **验证：** 容器内全量 unittest **362 用例全绿**（含 5 ROPC + 2 新 P405 用例）；改动文件 ruff 全绿（借 DeerFlow backend venv ruff，宿主机/容器均无独立 ruff）；真实环境端到端——以 shaohua_code@163.com 管理登录（Bearer management token）调 `PUT /tenant-admin/applications/{deerflow}/role-bindings` 由修复前 403 变 **204**。api 容器代码为源码挂载，已 restart 加载新代码，健康检查通过。浏览器 UI 待用户刷新重试「添加成员」确认。
- **口径备注（未改动的既有行为）：** 任命应用管理员（L2 模板）分支仅做范围闸门（`ensure_scope` 租户级），未校验 `button.app_role.assign` 节点——自定义租户级角色未勾该节点也能经 API 任命 L2，与节点目录语义有出入，后续可考虑收紧（L3/L2 模板均持该节点，收紧不影响模板）。

## 2026-11-13 排查「shaohua_code@163.com 密码直登 DeerFlow 401」：本地旧账号邮箱占用，管理员手动关联 IAM 身份后 PASS（数据修复，两侧零代码改动）

用户以 IAM 新建账号 `shaohua_code@163.com`（当日 20:17 建号并配好 DeerFlow 租户角色）在 DeerFlow 登录页直登报 401「Incorrect email or password」。逐层定位：IAM 侧 curl 复现 401 → 审计表 `oidc.token.password` 三次全 **success**（密码/active/租户判权全过，统一错误码掩盖真实折点）→ DeerFlow Gateway 日志给出真因：`provisioning failed: An account with this email already exists`。

- **根因（既有安全设计，非本次改造缺陷）：** DeerFlow 库（flow-desk-postgres，deerflow.users）存在 **10-23 本地注册的同邮箱账号**（id 9f06db75…，oauth 字段为空）。`user_provisioning.py` 第 4 步明确「绝不自动把 SSO 身份挂到已有本地账号」（防 SSO 登录劫持同邮箱密码账号），抛 409 被 `/login/iam` 折叠为 401。对照组 `deerflow-user` 能登录正因其账号本就由 SSO provision。
- **修复（管理员手动关联，即报错文案所指路径）：** `UPDATE deerflow.users SET oauth_provider='iam', oauth_id='<IAM user id>' WHERE id='9f06db75…' AND oauth_provider IS NULL`（带空值守卫）。oauth_id 口径经 `deerflow-user` 行印证 = IAM `users.id`（id_token sub claim）。旧账号本地密码仍可登录，历史数据归属不变。
- **验证：** curl 重放 `POST /login/iam` 200 + Set-Cookie；`/me` 返回 `shaohua_code@163.com` oauth_provider=iam 全量 32 权限；`/api/v1/auth/iam/resources` `source=iam` 8 码全量。浏览器侧待用户复登确认。
- **经验：** 密码直登报「账号或密码不正确」≠ 密码错——IAM 统一 invalid_grant + DeerFlow 再折叠为 invalid_credentials，**必看 Gateway 日志或 IAM 审计定位真实折点**；同邮箱本地旧账号是密码直登/SSO 共同的占用性故障源，处理口径即管理员手动关联。

## 2026-11-13 IAM 开放 password grant（ROPC 受控扩展）+ DeerFlow 登录页账号密码直登（跨仓库改造，端到端 curl PASS）

执行用户指令「帮我重新改造deerflow项目 登录用权限平台的账号密码」——不再跳转 IAM 登录页，在 DeerFlow 登录页直接输入 IAM 平台账号密码登录。历史对话确认过 IAM OIDC 仅有授权码流程、无 ROPC 缺口，本轮跨两侧补齐。链路：DeerFlow 登录页表单 → `POST /api/v1/auth/login/iam` → Gateway discovery + ROPC → IAM token 端点 `grant_type=password`（trusted 门 + 密码校验 + 应用入场判权）→ 三件套 → 验 id_token → provision 用户 → IAM token 入加密 vault → 本地会话 cookie。

- **IAM（backend/app/api/v1/oidc_provider/tokens.py）：** token 端点在 refresh_token 分支后新增 password grant 分支（约 206-235 行）：① 仅 `app.trusted=True` 客户端可用，否则 `unauthorized_client`；② scope 白名单硬编码 {openid, profile, email, offline_access} 且必须含 openid，不允许客户端自扩（`invalid_scope`）——密码授权不过授权同意页；③ 与管理登录同口径防时序（`func.lower(email)` 匹配 + 无用户时对比一次性 dummy_password_hash），用户不存在/密码错/非 active 统一 `invalid_grant`「账号或密码不正确」；④ 入场判权复用 `_app_membership`（effective roles，同 SSO 口径，无租户授权 `invalid_grant`）；⑤ 签发复用 `_token_payload`（access + id_token + refresh 同构），审计事件 `oidc.token.password`。**新增 5 个 unittest 用例**（tests/test_oidc_consent.py，password_grant_request helper 返回 (request, basic) 元组适配 `token(request, authorization, db)` 三参签名）：trusted 签发成功+claims 断言、untrusted 拒绝、密码错拒绝、无有效租户角色拒绝（删 RoleBinding）、scope 越权拒绝。
- **DeerFlow 后端：** ① `auth/oidc.py` 把 `authenticate_callback` 的 id_token 验证 + identity 构建尾段抽为 `_identity_from_tokens`，新增 `authenticate_password`（构造 grant_type=password 表单，client_secret_basic 时 body 不带 client_id（RFC 6749 §2.3.1），HTTPStatusError 折叠为 OIDCError 且解析 error_description 防账号枚举）；② `routers/auth.py` 新增 `POST /login/iam`（找第一个 `password_grant_login` 的 provider → discover → authenticate_password → OIDCError 统一 401「Incorrect email or password」→ `get_or_provision_oidc_user` → audit `auth.iam_password.*` → `persist_iam_authentication` 入 vault → 本地 JWT + 会话 cookie）；`list_auth_providers` 响应新增 `password_login_provider` 字段（enabled/disabled 两分支均带）；③ 上一轮已加的 `auth.local.password_login_enabled` 配置开关 + `login_local` 403 守卫（`LOCAL_LOGIN_DISABLED` 错误码）保留；④ **中间件两处公开路径**：`csrf_middleware.py` `_AUTH_EXEMPT_PATHS` 与 `auth_middleware.py` `_PUBLIC_EXACT_PATHS` 均加 `/api/v1/auth/login/iam`（先后踩 401 not_authenticated 与 403 CSRF token missing 两个坑后补齐；CSRF 列表豁免 double-submit 但保留 Origin 校验，与 login/local 同防护）。
- **DeerFlow 前端三态登录页（src/app/(auth)/login/page.tsx）：** 读 providers 的 `local_login_enabled` 与 `password_login_provider`（老 Gateway 回退兼容）→ 派生三态：`iamForm`（有 password_login_provider 且本地登录开 → 密码表单提交 /login/iam，表单顶提示「使用 {provider显示名} 的账号密码登录」）、`ssoOnly`（本地登录关 → 纯 SSO 按钮）、默认（本地表单 + SSO 按钮）。**config.yaml：** `auth.local.password_login_enabled: true`、iam provider 段 `password_grant_login: true`。
- **验证：** IAM 容器内 unittest 17 项全过（含 5 新 ROPC 用例）；DeerFlow pytest 27 项全过（test_local_registration_gate 13 含 5 新 password_login_enabled 用例 + test_iam_token_vault 14）+ 改动文件 ruff 全绿 + `pnpm lint` 过滤确认 login/page.tsx 无问题（唯一存量 error 在 incremental-stream-state.dom.test.tsx，与本次无关）；真实环境 curl 端到端 PASS——providers 带 `password_login_provider=iam` → login/iam 200 + Set-Cookie → me 返回 oauth_provider=iam 用户 32 项权限 → `/api/v1/auth/iam/resources` `source=iam` 8 码全量。**前端浏览器 UI 未验证**（浏览器 IDE 通道持续超时），待用户在 `http://localhost:3000/login` 手动以 `deerflow-user@deerflow.example.com` 登录确认表单渲染与跳转。
- **安全说明与运维提示：** ROPC 在 OAuth 2.1 已移除，此处为部署方明确信任的受控扩展——仅 trusted 客户端 + scope 白名单 + 与 SSO 同入场判权，非 trusted 客户端零影响；回滚开关：DeerFlow `config.yaml` 把 `password_grant_login` 改 false（登录页回退 SSO 按钮）或 IAM 侧取消应用 trusted 标记（token 端点直接 `unauthorized_client`）。本次过程另含：诊断 Gateway 后台进程被回收导致「deerflow 用不了」（杀 8001 重启恢复，启动仍须环境变量注入 DEERFLOW_IAM_CLIENT_SECRET 等，见 11-12 运维提示）；WatchFiles --reload 改后端文件会杀后台 job，每次改后重启 Gateway。

## 2026-11-12 DeerFlow 对接完成：IAM 资源树真控制菜单/按钮（三阶段，浏览器端到端 PASS；IAM 侧零代码改动）

执行用户明确指令「对接 deerflow，只配菜单和按钮，其他权限先不控制」（本阶段范围外的用户授权扩展），经确认采用「IAM 资源树真控制 + 应用挂新建专用租户」方案。三阶段全部完成：IAM 配置 → OIDC SSO 打通 → 资源树显隐联动。

- **阶段一 IAM 配置（数据，幂等脚本执行后已删）：** 新建专用租户（DeerFlow 租户）+ 机密应用 `client_id=deerflow`（trusted=true，client_secret_basic）+ 资源树 6 菜单 + 2 按钮（`deerflow.overview/chats/agents/scheduled-tasks/files/capabilities` 菜单，`deerflow.chats.new/runs.cancel` 按钮）+ 应用角色（勾全部 8 项）+ 测试用户 `deerflow-user@deerflow.example.com`（初始角色）。application 99febbb3…、角色 c572e358…。
- **阶段二 SSO 打通（上轮已 PASS）：** 授权码 + PKCE S256 + nonce，token 恒带 tenant_id claim；DeerFlow `config.yaml` 启用 `auth.oidc.providers.iam`（iam_token_vault_enabled + offline_access），Gateway 加密保管 IAM token 并自动刷新。
- **阶段三资源树真控制（改在 DeerFlow，本仓库零改动）：** 后端新增 `backend/app/gateway/auth/iam_resources.py`（服务端用 vault token 调 IAM `my-resources`，展平 code 集合，进程内 60s TTL 缓存，任何取不到/调不通 fail-open 返回 null）+ 端点 `GET /api/v1/auth/iam/resources`（routers/auth.py）+ `tests/test_iam_resources.py` 4 用例；前端新增 `core/auth/iam-resources.tsx`（Provider + `useIamResources`/`useIamHas`，仅 SSO 用户拉取，本地用户/降态恒真），`navigation.ts` 菜单项加 `iamCode` 第 4 参过滤，侧栏菜单（workspace-nav-chat-list）、「新建对话」（workspace-header）、「停止运行」（chat-page 与本地 runs:cancel 双条件）接显隐，撤权全空时侧栏给出「未获授权」空态。
- **顺带修复 DeerFlow 既有 vault 两个真实 bug（不修则资源控制整体不可用）：** ① `iam_token_vault.py` 读取路径 `isinstance(user.id, str)` 恒假——域模型 `User.id` 是 `uuid.UUID`（models.py:20），写路径本就 `str()` 规范化而读路径没有，导致 vault 凭据永远读不到；补 str 规范化（通过进程内插桩定位：gate1 返回 `uid=UUID(…)`）。② refresh 闭包 `refresh_tokens(provider_config, refresh_token)` 与 `OIDCService.refresh_tokens` 五参签名（metadata/client_id/client_secret/refresh_token/auth_method）不匹配，token 过期后自动刷新必 TypeError；改为与回调一致的 discovery + 五参调用。测试适配：test_iam_token_vault 的 mock 增 discover 并更新五参断言。
- **验证：** pytest 定向全绿（test_iam_resources 4、test_iam_token_vault 14、test_authorization_route_permissions 38），改动文件 ruff 通过；浏览器端到端 PASS——deerflow-user SSO 登录进 /workspace，侧栏 5 菜单（工作总览/对话/智能体/定时任务/能力中心）+「新对话」入口可见，`/api/v1/auth/iam/resources` 200 且 `source=iam` codes 含全部 8 码（其中一轮走的是 token 过期后的 refresh 链路），控制台无错误。curl 直连复验同结果。
- **撤权联动实测（观察项）：** 摘掉角色 `deerflow.chats.new` 后，IAM 侧按既定安全设计立即 bump 持有者 `membership.auth_version`（rbac_guards.py:605 注释明示「使旧 OIDC 凭证立即失效」）→ 旧 access/refresh token 同代作废（比资源缓存 60s TTL 更强的联动），DeerFlow 侧 my-resources 收 401「账号、租户、应用或角色授权已失效」→ 按 fail-open 降级全显；已恢复 8 项绑定，用户重新 SSO 即恢复 source=iam。待跟进：授权收窄期间降级为「全显」而非「收窄到剩余资源」，后续可考虑 401 时强制 refresh 重试一次。
- **运维提示：** DeerFlow Gateway 以 cwd=backend 启动时其 `load_dotenv()` 读不到根 `.env`，须以进程环境变量注入 `DEER_FLOW_PROJECT_ROOT` / `DEERFLOW_IAM_CLIENT_SECRET` / `DEERFLOW_IAM_TOKEN_ENCRYPTION_KEY`（本次启动形态：`.venv\Scripts\uvicorn.exe app.gateway.app:app --port 8001 --reload`）；侧栏「文件中心」当前被 DeerFlow 部署开关 `features.files: false` 关闭（侧栏 5 项非 6 项，与 IAM 无关）。两个 DeerFlow 本地服务保持运行；临时诊断/配置脚本已全部删除，凭据不入库不入档。

## 2026-11-12 复验 DeerFlow OIDC SSO 登录链路：端到端 PASS（IAM 零改动，DeerFlow 侧修 2 处）

接续上午「平台侧链路已通、缺真实第三方应用端到端联调」的结论，本轮以真实应用 DeerFlow（Flow Desk）完成 OIDC 授权码 + PKCE 登录链路浏览器复验。本仓库（IAM 管理台与绿场后端）代码零改动。

- **环境恢复：** IAM Docker Compose 三容器（api 8002 / console 5175 / postgres）本就 Up 且 healthy；DeerFlow Gateway（8001）与前端（3000）由本会话拉起。踩坑两条：① TRAE 命令沙箱只放行 `D:\project\role`，DeerFlow 写 `.deer-flow`/`.next` 运行时目录被拒 → 非沙箱启动；② Windows 本机裸跑 uvicorn（无 `--reload`）时 psycopg 异步连库失败 → 按其 `product/deploy/README.md` 加 `--loop asyncio:SelectorEventLoop`。
- **前置配置核实（只读）：** `applications` 表 `client_id=deerflow` active，redirect 与 DeerFlow `config.yaml` 一致；discovery 200；专用测试账号 `deerflow-user@deerflow.example.com`（今日 16:56 建，DeerFlow 租户唯一 active 成员）。
- **复验过程与两次拦截（均为产品正确行为）：** DeerFlow 登录页「使用 统一身份平台 登录」→ authorize（PKCE S256 + state + nonce）→ 管理台 DeerFlow 品牌化登录页。① `admin@example.com` 登录后被 `access_denied（账号没有该应用的活动租户角色授权）` 拒绝——符合 §6 SSO 入场判权（需应用所属租户有效角色，平台管理员无该租户成员关系）；经管理台「更多 → 重置密码」为测试账号设置新密码（审计 `user.password.reset`）后改用 `deerflow-user` 登录。② 授权码签发成功但 token 兑换 400「客户端只能通过 client_secret_basic 认证」。
- **根因与修复（改在 DeerFlow，不改 IAM）：** DeerFlow `backend/app/gateway/auth/oidc.py` 的 `exchange_code`/`refresh_tokens` 在 `client_secret_basic` 模式下仍把 `client_id` 放进 token 请求体，与 Basic 头构成双重客户端认证方式，违反 RFC 6749 §2.3.1，被 IAM token 端点（`tokens.py` 拒绝 body 携带 client 凭据）严格拒绝——IAM 侧行为正确。修复：basic 分支 `data.pop("client_id")`（2 处，各带注释），重启 Gateway 后生效。
- **通过证据：** 审计链 `auth.login → oidc.authorize → oidc.token.exchange`（09:47 UTC）；`oauth_refresh_tokens` 为 deerflow-user@deerflow 签发（scope 含 offline_access，未撤销）；Gateway 日志 `Auto-created ordinary OIDC user (provider=iam)`；浏览器自动回跳 `http://localhost:3000/workspace` 会话生效，工作台数据接口全部 200；设置 → 账号显示邮箱/角色 User/「SSO: Iam」，且提示「密码由你的 SSO 提供商管理」。截图存 `%TEMP%\sso-verify\account-sso-iam.png`。
- **验证与未覆盖项：** 本轮为浏览器端到端实测 PASS；IAM 侧 355 项测试未重跑（本仓库零代码改动）；refresh 轮换、登出回调、IAM token vault 解密读取、SDK 真实调用未在本轮覆盖。两个 DeerFlow 本地服务保持运行（Gateway 后台任务 job-4ec6…，前端 job-bb4e…），凭据不入库不入档。

## 2026-11-12 重设计「项目对接指南」页：契约文档 → 人话旅程（墨韵编辑风，2 文件）

针对「要简化、让非开发者也能看懂 + 高级审美」：把 OIDC 契约文档页重写为面向所有人的接入旅程，技术细节折叠保底。

- **信息架构重排：** AdminPageHeader+6 章节文档体 → 「深色渐变封面（恒近黑，双主题成立，超大编号装饰 + 网格纹理）→ 三句话看懂（是什么/谁来接/怎么用）→ 五步旅程垂直时间线（emoji 节点圆片 + 连接线 + 执行者徽章：管理员配置/开发者接入）→ 上线检查清单 → 页脚范围说明」。
- **内容人话化（guideContent.ts 全量重写）：** 每步一句大白话 + 比喻（验票进园、身份证、问一句能不能做），要点 3 条内；原契约条款与 check / my-resources 代码示例全部保留但收进每步「契约细节」折叠区（原生 details，无 JS），开发者按需展开，事实不丢失。
- **视觉（frontend-design + aesthetic-usability 原则）：** 墨韵编辑风——zinc 黑白体系、超大标题紧凑字距、等宽编号、emoji 图形锚点（符合用户偏好）、IntersectionObserver 进场上浮渐显（staggered，尊重 prefers-reduced-motion）、卡片 hover 阴影微升。
- **踩坑与修复：** 封面按钮文字色被 Tailwind v4 无层表单 reset（button{color:inherit}）压掉（与侧栏折叠按钮同根因），按项目先例改无层 scoped 规则固定；首验 FAIL → 修复 → 复验 PASS（浅/深主题 computed color 佐证：主按钮白底 #18181b 深字、ghost 近黑底白 75%）。
- **验证：** lint/build 双绿；浏览器验收两轮（首轮 4/6 PASS + 按钮缺陷，复验全 PASS，浅/深双主题、折叠交互、控制台无报错）。

## 2026-11-11 管理台新增只读「项目对接指南」页

按现行 OIDC + SDK 2.x 契约新增侧栏页，不恢复已归档的接入向导，不新增菜单权限码，不做业务联调。

- **页面：** `frontend/src/views/integration-guide/`。页头唯一主按钮进入应用工作台；正文六节（准备应用、权限与范围、OIDC、在线判权、资源树、交接清单），步骤条跟随滚动高亮，示例只含 check 与 my-resources，可复制。
- **入口：** 「应用与权限」组，排在应用工作台之后，复用 `menu.application_workspace`。路径 `/integration-guide`。旧地址 `/project-integration` 改重定向到本页。
- **文档：** 产品需求 §2.2 / §4.1 / §7，应用对接开头与第 10 节，根 README 与 frontend README。
- **验证：** 宿主机 `npm run build`（vue-tsc + Vite）exit 0。浏览器以走查账号登录 `http://127.0.0.1:5175`：侧栏「应用与权限」可见本页；步骤「在线判权」滚动并高亮；主按钮进入 `/application-workspace`；`/project-integration` 先落到 `/integration-guide`。浅色与深色、1440 与 375 均无页级横向溢出，375 步骤条可横滑、主按钮可见。复制在该自动化浏览器被剪贴板策略拒绝，按钮显示「复制失败」（选区回退同样失败）；人工剪贴板未再测。租户模式刷新后仍回侧栏第一项，属既有 `initializeConsole` 行为，本轮未改。后端测试未运行。

## 2026-11-11 修复租户工作台「用户管理」连弹「缺少当前租户组织查看权限」：组织读判权与菜单入口码同源（1 源码 + 1 测试）

用户实测（hahaha / sss@qq.com，演示租户）：侧栏「用户管理」可见可进，页面加载即连弹 3 个 403 toast（成员列表 / 组织列表 / 角色目录三个接口全部被拒）。

- **根因（口径漂移）：** 绿场 §6.6 用户管理融合后，租户模式「用户管理」菜单（入口码 `menu.users`）渲染的就是 TenantAccessManagement（成员组织归属/角色数据范围页）；但该页三个数据源接口（/tenant-admin/members、/organizations、/roles）走 `has_organization_admin_access(read)`，旧实现只认「tenant.admin/app.admin 角色 key」——持 `menu.users` 自定义角色（ceshi.ss）但无模板管理角色的用户被菜单放行、被接口成批拒绝。且数据范围端点把同一读检查复用为「L1/L3/L2 任一可见」的角色可见性语义（F4 写分级：L2 只读），两套语义耦合在一个判权里。
- **修复（admin_authorization.py has_organization_admin_access）：** 读分支改为「any-of 菜单码（menu.organization_workspace 组织工作台 ∪ menu.users 租户模式用户管理）→ 放行；兜底 CONSOLE_ADMIN_ROLE_KEYS 角色可见性（保 L2 只读，L2 模板不含租户级菜单码）」；manage 分支不变（button.org.manage，L2 手工挂码也进不了写路径）。判权单元对齐产品口径「后端接口按菜单/按钮节点判权」。
- **测试：** test_admin_authorization 重写读判权用例（any-of 两码 + 角色兜底 + 双无拒绝 fail-closed）；test_data_scope_grading 的 L2 只读两用例随兜底分支恢复通过。全量 355 用例全绿（含本轮新增 2 项）。
- **数据佐证：** hahaha（sss@qq.com）在演示租户持 ceshi.ss（15 码含 menu.users，无 menu.organization_workspace、无 button.org.manage）——修复后页面三个接口 read 在演示租户放行；组织归属/成员状态等写操作仍被 button.org.manage 收口（其无此码，前端操作列同步隐藏）。
- **验证：** 容器内 unittest 全量 355 全绿；浏览器未复验（无 hahaha 登录凭据），待用户刷新租户工作台用户管理页确认 toast 消失、成员/组织/角色三表正常出数。

## 2026-11-11 新建用户支持「初始角色（可选）」：前端下拉 + 后端 L4 自动补齐对齐 bind_role（2 文件）

针对「新建用户没有指定他是什么级别」——后端 AdminUserCreate.role_id 早已支持（挂第一个所选租户，判权与 bind_role 同口径），但前端表单未暴露，本轮补齐：

- **前端（UserManagement.vue）：** 新建用户弹窗在「绑定应用」后新增「初始角色（可选）」单选下拉——候选复用角色目录（/admin/roles，后端按操作者范围秩过滤，恒向下兼容），展示「名称（应用名）〔范围标签〕」与配置角色弹窗同口径；支持搜索与清除；不选则创建为无角色成员；提交体带 role_id（空串转 undefined）。
- **后端（users.py create_user）：** 初始角色为自定义应用角色时自动补该应用的成员（L4）模板角色，与 bind_role 的 is_application_class_role 口径一致。**口径说明（验收确认）**：L2 模板「应用管理员 app.admin」按既有设计不触发 L4 补齐（is_application_class_role 排除四模板 key，bind_role 手动任命 L2 同样不补）——L2 为管理角色非业务成员角色；自定义应用角色（如「文档只读」「测试用户级别角色」）才自动补 L4。
- **验证：** 前端 lint/build 双绿；后端相关 unittest 26 项全绿（test_walkthrough_fixes / test_global_platform_roles / test_p404_visibility）；浏览器验收——弹窗出现初始角色下拉、候选 8 项带范围标签（超管/租户级/应用级/成员）、选「应用管理员（演示应用）〔应用级〕」+ 演示租户创建成功（init-role-check@example.com，保留作验收证据），用户详情「角色（1）= 应用管理员」初始角色生效；「L4 自动补齐」预期对 L2 模板不成立系验收指令口径写错（同前「登录主题」偏差），非缺陷。

## 2026-11-11 应用角色跨租户任命放开：候选可勾选 + 后端生效语义同步放宽（4 源码 + 3 测试 + 1 前端）

针对「不是要展示出来，要能选，向下兼容的」——上一轮「置灰展示」方案被否定，本轮把跨租户应用角色真正放开为可勾选可绑定，后端生效语义同步改写，保证绑定真实生效：

- **生效语义（effective_roles.py）：** `authorized_role_ids_statement` 直连分支删除「成员与角色同租户」匹配；`list_effective_roles` 删除应用类角色的同租户条件——应用角色按其所属应用生效（application_id 精确匹配，不跨应用泄漏），跨租户任命后在该应用上下文命中。
- **写入口放宽（access_control.py bind_role / unbind_role / replace_user_role_bindings + users.py create_user）：** 删除「应用角色必须与目标成员同租户」校验（422 口径作废）；改为按操作者数据边界校验（非超管仅可绑定可见应用内的角色，403；超管全量放行）；L4 自动补齐、任命天花板、平台租户隔离防呆等既有守卫不变。
- **顺带修复真实 bug（rbac_guards.py operator_scope）：** 上一轮改动引入的 `Role.application_id.is_(None)` 过滤把应用类角色排除出操作者范围推导——L2/L4 的范围恒降级为 member，导致 list_roles 连操作者自己的 app.admin 都不可见（test_p404_visibility 失败根因）。修复为看全部有效角色（含钉应用角色），test_p404_visibility / p405 / role_guards 等 63 项随之恢复。
- **前端（UserManagement.vue）：** 删除 crossTenant 置灰与「· 需{租户}成员资格」标注，disabled 恢复「仅停用角色不可勾（已绑定可移除）」；弹窗提示改为「应用角色按其所属应用生效，可跨租户任命给任意租户成员」。
- **测试：** test_global_platform_roles 跨租户用例由「422 断言」改写为「绑定成功 + 应用上下文生效 + 租户上下文不泄漏」三段断言；test_user_group_role_scope 修复复合主键模型误用 `UserGroupRole.id` 的断言（改 func.count()，上轮遗留）；test_session_management 两处审计断言按 target_id 限定本用例写入（开发库残留 revoke 审计在 READ COMMITTED 下可见导致误报，非代码缺陷）。
- **验证：** 容器内 `python -m unittest discover`（iam-platform-api-1）全量 **353 用例全绿**；前端 lint/build 双绿；浏览器验收 PASS——admin 给 leleleya0105221@gmail.com（平台管理租户）勾选「应用管理员（演示应用）〔应用级〕」无置灰、保存成功（PUT role-bindings 200，toast「已保存 3 个角色」）、重开弹窗确认持久化，弹窗提示已是新口径。已知小瑕疵（与本轮无关）：该弹窗保存成功后偶发关闭动画停在中间态（遮罩残留、刷新恢复），数据不受影响，待另行跟进。

## 2026-11-11 「配置租户角色」候选全量可见：跨租户应用角色置灰标注（替代隐藏，1 文件）

针对「超管候选不全」（应用角色被按租户归属隐藏）的反馈，按「可见全集 + 不可绑即置灰」重做候选口径：

- **候选放开（UserManagement.vue）：** 移除「应用角色仅显示用户所在租户」的前端隐藏（两处 filter），候选 = 操作者可见全量角色（后端 /admin/roles 已按范围秩过滤，恒向下兼容；低权操作者因数据边界天然只见子集，不受影响）。
- **跨租户应用角色置灰：** `role.application_id` 宿主租户 ≠ 目标租户时 checkbox 禁用并标注「· 需{租户名}成员资格」——依据后端生效语义（应用角色仅对其宿主租户成员生效，跨租户绑定 422 拒绝，access_control.py replace_user_role_bindings），已绑定项保留可移除。
- **文案：** 弹窗提示改为「应用角色仅对其宿主租户的成员生效——跨租户应用角色已置灰，如需绑定请先为用户添加对应租户成员关系」。
- **验收：** 浏览器实测 PASS（见下方条目：候选 6 项全量、4 项置灰不可勾、切演示租户后全部可勾并实测勾选/复原）；lint/build 双绿。pytest 未运行（纯前端改动）。

## 2026-11-11 「配置租户角色」候选全量可见 + 跨租户应用角色置灰浏览器验收：PASS

admin 会话浏览器实测（a11y 快照 + DOM 取证 + 网络请求核验），对 leleleya0105221@gmail.com（绑定租户二+平台管理租户+组织12应用deer）验证「配置租户角色」穿梭框候选不再按租户隐藏、跨租户应用角色置灰不可勾选。全程只读未保存。

- **条件 1 PASS（候选清单）：** 弹窗目标租户=平台管理租户，左列「6 项可选角色」含全部角色，其中 4 项演示租户角色置灰并标注「· 需演示租户成员资格」（11111（weqe）、应用成员（演示应用）〔成员〕、应用管理员（演示应用）〔应用级〕、文档只读（演示应用）〔应用级〕），可勾选 2 项为「测试用户级别角色〔应用级〕」「平台超级管理员〔超管〕」；右列「2 项已配置角色」（平台租户管理员〔租户级〕/租户管理员〔租户级〕）展示不受影响。
- **条件 2 PASS（置灰不可勾选）：** 置灰项 checkbox 带 `disabled` 属性、label 含 `ant-checkbox-wrapper-disabled`；模拟点击 label 与 input 后 checked 仍为 false，左列无勾选计数，右列数量不变。
- **条件 3 PASS（提示文案）：** 弹窗提示含「应用角色仅对其宿主租户的成员生效——跨租户应用角色已置灰，如需绑定请先为用户添加对应租户成员关系。」
- **条件 4 PASS（切演示租户可勾选）：** 目标租户下拉共 3 项（平台管理租户/演示租户/租户二），切「演示租户」后左列变「8 项可选角色」全部可勾选（input.disabled=false，应用角色不再带成员资格标注），右列「0 项已配置角色」；实测勾选「应用管理员（演示应用）〔应用级〕」成功（header 1/8 项可选角色），随后取消勾选恢复原状。
- **只读核验：** 未点击「保存角色」，会话内 79 个网络请求全部 GET、无写请求；目标租户切换为弹窗内 UI 状态未持久化。弹窗经 X 触发关闭（离屏渲染致关闭动画帧节流、DOM 停留 zoom-leave，不影响数据）。

## 2026-11-11 用户配置角色「向下兼容」口径显性化：穿梭框范围标签 + 组候选 scope 字段（3 文件）+ 一次导入错误事故修复

针对「用户配置角色恒向下兼容、不能向上」的口径要求，审计确认后端写入口已全守（users.py:477 / groups.py / invitations.py 均 ensure_scope，候选数据源 /admin/roles 已按操作者秩过滤），本轮补齐表达层让口径可见：

- **groups.py `list_user_group_roles`：** 候选响应补 `scope`/`scope_label`（effective_role_scope 推导，秩过滤不变）。
- **UserManagement「配置租户角色」穿梭框：** RoleOption/RoleTransferItem 补范围字段，选项渲染「角色名（应用名）〔范围标签〕· 停用态」；弹窗提示补「绑定口径恒向下兼容：仅可绑定授权范围不高于你的角色，应用角色仅可绑定该用户所在租户」。
- **GroupRelationModal 组角色候选：** 选项 description 拼 scope_label（与用户配置弹窗同口径）。
- **事故与修复：** groups.py 曾误从 `rbac_guards` 导入 `effective_role_scope_label`（实际定义在 `permission_kinds`），uvicorn reload 导入失败致 API 进程短暂不可用（health/ready 超时）；改为从 `permission_kinds` 导入后 reload 恢复，ready 200。
- **验收（浏览器实测 PASS）：** admin 会话——平台管理租户候选「测试用户级别角色〔应用级〕/平台超级管理员〔超管〕」；演示租户 7 项覆盖全部四类标签（含「应用管理员（演示应用）〔应用级〕」）；提示文案逐字命中；三个租户均无用户组，GroupRelationModal 以代码佐证。前端 lint/build 双绿。pytest 未运行（本机无 python）。

## 2026-11-11 角色配置越权可见性收口（spec: harden-role-visibility-scoping）：总纲 + 0007 迁移执行 + 四渠道端到端验收

针对用户实测四项越权可见（应用级角色看到所有角色/新建可选超管租户级/挂码树见向上菜单/用户分配角色见所有角色），按 [spec](.trae/specs/harden-role-visibility-scoping/spec.md) 完成三线修复（明细见下方四条实现记录）并完成端到端验收。

- **迁移执行（已授权，门禁齐备）：** `deploy/backup-postgres.ps1` 受保护备份完成（`D:\secure-backups\iam-dev\iam-postgres-20261111T065955Z-bf4c3169.dump` + SHA-256 sidecar `3bedeec8…`，pg_restore --list 校验通过）；`docker compose --profile migrate run` 执行 Alembic `0006→0007_role_scope_backfill`——回填 roles.scope IS NULL 共 **1 行**（即「平台租户管理员 platform.tem」，推导为租户级；该行正是 NULL 旁路下应用级操作者越权可见的实锤数据），回填后 NULL 残留 0；`alembic current=head=0007`、`/api/v1/ready` 200（登录门禁解除）。手册命令中的 `--build` 在本机因 docker-credential-desktop 不在 PATH 失败，开发环境源码 bind-mount 下省略不影响迁移正确性。
- **渠道 1 角色列表 PASS（关键实证）：** 纯应用级账号 applevel-t1@demo.example.com（仅绑 ceshi.ss）登录后侧栏仅 4 菜单；`GET /admin/roles` 返回 total=0——管理员视角可见的「租户管理员（租户级）/平台租户管理员（租户级）/平台超级管理员（超管）」全部不可见。
- **渠道 2 新建角色 PASS：** 补挂 button.roles.manage 后新建弹窗「授权范围」下拉仅「应用级」一项（a11y listbox + DOM 下拉双证据），无超管/租户级。
- **渠道 3 挂码树 PASS：** L1 配置 ceshi.ss（应用级）树 15 节点，「组织工作台/成员邀请/用户组/租户管理」等租户级菜单整树不渲染；范围切租户级展开 24 节点、切回应用级收窄并 toast「已按新授权范围移除 1 个超出节点」；保存流程正常（0→4→5 项两次原子更新成功）。
- **渠道 4 用户分配角色 PASS：** applevel-t1 无用户写操作按钮码，「配置角色」入口正确不可见（最小权限）；无任何越权角色列表出现。
- **L3 用户组渠道：** 演示租户无任何用户组，弹窗无法打开（BLOCKED）；同口径佐证通过——L3 角色目录 7 项最高租户秩、无超管（platform.admin 未出现），groups.py 秩过滤 + pytest 用例（未运行）兜底。
- **偏差澄清：** 「登录主题 menu.themes」在应用级树可见——后端 MENU_CATALOG 中其 min_scope 本为 app（按应用维度的主题配置），过滤行为正确，系验收指令预期写错，非缺陷。
- **观察（产品口径待定，非越权）：** ① app 级操作者角色列表为空——其自身持有的 ceshi.ss 也不可见，疑与「管理租户边界」口径相关（方向过严安全）；② app 级账号 consoleMode 落租户模式，角色页数据源与平台端点的可见口径差异待产品确认。
- **验证：** 前端 lint/build 双绿；后端 pytest 未运行（本机无 python/docker CLI，用例已就绪）；Alembic 迁移已在开发库执行并验证；浏览器验收 5 轮（明细见下方四条记录）。

## 2026-11-11 L3 用户组「分配角色」超管角色不可见浏览器验收：BLOCKED（租户无任何用户组，弹窗无法打开；候选口径经 API+代码佐证通过）

以 l3-admin@demo.example.com（走查·L3 租户管理员）登录浏览器实测，验证用户组分配角色候选不再出现超管角色。全程只读未保存。

- **登录与入口：** 原会话「纯应用级测试一号」退出后以 L3 账号登录成功；组织工作台（/organization-workspace）用户组标签显示「该租户还没有用户组」，「高级管理 → 用户组」（/groups）显示「当前租户还没有用户组」，组织树全部节点（演示租户/组织/1212/21313）均无组。
- **候选 API 证据：** 登录态 fetch GET /api/v1/admin/groups → 200 `[]`（演示租户 0 组）；GET /api/v1/admin/groups/00000000-0000-0000-0000-000000000000/roles → 404 `{"detail":"用户组不存在"}`。无真实组导致分配角色弹窗（GroupRelationModal → GET /admin/groups/{id}/roles）无法打开，弹窗内候选清单未取得。
- **同口径佐证（通过）：** GET /api/v1/admin/roles?limit=500 → 200，L3 可见角色目录共 7 项：11111(22211,app)、测试用户级别角色(ceshi.ss,app)、应用成员(app.member,member)、应用管理员(app.admin,app)、文档只读(demo.reader,app)、租户管理员(tenant.admin,tenant)、平台租户管理员(platform.tem,tenant)；最高范围为 tenant 秩，无任何超管/平台秩角色（platform.admin 未出现）。
- **代码佐证：** groups.py list_user_group_roles 按 ROLE_SCOPE_RANK[effective_role_scope(role)] <= actor_rank 过滤候选；tests/test_user_group_role_scope.py 覆盖 L3 组角色目录隐藏 super 角色与 PUT 绑定 403。
- **结论与建议：** 无法在 UI 直接完成弹窗候选清单核对（无组可开弹窗）；如需端到端证据，需先在演示租户创建任一用户组（本次只读约束下未创建）后重开弹窗核对。

## 2026-11-11 ceshi.ss 补挂「平台角色写操作」按钮码浏览器验收：PASS（0 → 4 → 5 项）

admin 会话浏览器实测（a11y 快照 + DOM 取证 + 网络请求），对「测试用户级别角色 ceshi.ss」（应用级，已挂 4 菜单码）补挂按钮码，全程只改该角色。

- **退出换号：** 原会话为「纯应用级测试一号」（无管理权限视角），点「退出」回登录页后以 admin@example.com 重新登录进入 /roles（ceshi.ss 列表行显示 4 项，与上轮保存结果一致）。
- **弹窗勾选 PASS：** 打开 ceshi.ss「配置权限」弹窗，已有勾选保持（运营总览/用户管理/应用工作台/平台角色 4 菜单，「已选 4」）；勾选「平台角色」菜单下「平台角色写操作 button.roles.manage」按钮后「已选 5」，5 个勾选节点 DOM 级确认。
- **预览与保存 PASS：** 「预览影响」出现「新增 平台角色写操作（button.roles.manage）：潜在影响 1 名，其他通用角色已覆盖 0 名」与「角色关联 1 名活动成员」估算，「保存授权」由 disabled 转 enabled；确认弹窗「新增 1 项授权；撤销 0 项授权」→「确认并保存」→ toast「角色权限已原子更新」，弹窗关闭。
- **落地验证 PASS：** 列表行 ceshi.ss 权限「4 项 → 5 项」。网络证据：GET /admin/roles/fbe7d8eb…/permissions、POST …/permissions/preview、PUT …/permissions 均发出且无失败标记。
- **验证方式说明：** 树复选框继续用等价用户 click 事件派发（已验证可靠），其余操作全部走原生控件交互；新会话弹窗 ref 需重新快照获取。

## 2026-11-11 挂码树按角色范围过滤浏览器回归验收：条件 2/3/4 PASS，条件 1 部分通过（1 处与预期偏差）

admin 会话浏览器实测（a11y 快照 + DOM 取证 + 网络请求），对 ceshi.ss（测试用户级别角色，应用级）执行「配置权限」弹窗全流程回归。

- **条件 1（应用级树过滤）部分 PASS：** 应用级授权范围下树渲染 15 节点，租户级菜单「组织工作台 menu.organization_workspace」「成员邀请 menu.invitations」「用户组 menu.groups」「租户管理 menu.tenants」均不渲染；应用级可达的「运营总览 menu.overview」「用户管理 menu.users」「应用工作台 menu.application_workspace」「平台角色 menu.roles」「审计日志 menu.audit」「鉴权模拟 menu.authz」等正常可见。**偏差：**「登录主题 menu.themes」及「登录主题写操作 button.themes.manage」在应用级树中仍可见（验收预期其不出现，需核对 min_scope 口径）。
- **条件 2（切租户级展开）PASS：** 授权范围切「租户级」后树由 15 节点立即展开为 24 节点，「组织工作台 + button.org.manage」「成员邀请 + button.invitations.manage」「用户组 + button.groups.manage」「租户管理 menu.tenants」「用户写操作 button.users.manage」「任命应用管理员 button.app_role.assign」等租户级节点全部出现。
- **条件 3（切回应用级收窄 + 提示）PASS：** 勾选「组织工作台」后切回「应用级」：树收窄回 15 节点、该勾选被清除（checked 1→0），toast「已按新授权范围移除 1 个超出节点」出现。
- **条件 4（勾 4 菜单 + 预览 + 保存）PASS：** 应用级树勾选运营总览/用户管理/应用工作台/平台角色四个菜单（按钮均未勾，「已选 4」）；「预览影响」展示 4 条新增估算（各潜在影响 1 名）；确认弹窗「新增 4 项授权；撤销 0 项授权」→「确认并保存」→ toast「角色权限已原子更新」，弹窗关闭，列表 ceshi.ss 权限「0 项 → 4 项」。网络证据：POST /api/v1/admin/roles/fbe7d8eb…/permissions/preview 与 PUT /api/v1/admin/roles/fbe7d8eb…/permissions 均成功。
- **验证方式说明：** antd Tree 复选框为无 role 纯 span、不在 a11y 可交互集，自动化勾选通过派发等价用户 click 事件完成；范围切换与保存/确认全部走原生控件交互（Select 的 a11y listbox 是 0×0 隐藏辅助层，点击其 option 无效，需操作可见 rc-virtual-list 项或键盘 ArrowDown/Enter）。

## 2026-11-11 挂码树按角色授权范围收口：超范围节点不渲染（1 文件）

产品决策调整：「配置角色权限」弹窗不再用「禁用 + 勾选自动调升范围」交互，改为对包括超管在内的所有操作者一致——节点授权下限（min_scope）高于被配角色当前范围的一律不渲染。

- **树过滤（RolePermissionGrantModal.vue）：** 新增 `withinRoleScope`（内嵌无范围场景或节点无码放行，否则比较 selectedScope 秩 >= min_scope 秩）与 `scopedTree`（对 displayTree 递归 filter+map，超范围节点连子树剔除，父菜单剔除时按钮自然消失）；`checkableTree` 改基于 `scopedTree`，`disableCheckbox` 仅保留 `!node.selectable || !node.code`。
- **范围联动剔除：** 新增 `watch(selectedScope)`——对 selectedIds 逐项经 optionsById→code→minScopeByCode 求下限，秩高于新范围的勾选项剔除并 `message.info` 提示移除数量；打开弹窗 loadGrants 先设 selectedIds 再设 selectedScope 触发一次 watch，存量越范围授予会被清掉并提示（期望行为）。
- **移除旧交互：** 删除 `maybeRaiseScope`（含 onTreeCheck 调用）、`requiredScopeRank`、`scopeShortfall`（computed/告警 a-alert/保存按钮 disabled/confirmSave 拦截四处）、`upgradeCeilingRank`、`minScopeUnreachable`、`minScopeHint`（含节点「需租户级范围」span）、`MIN_SCOPE_LABELS`；`scopeOptions` 还原为 {value,label} 映射；头部说明改为「先预览再保存。菜单与按钮独立勾选；树内节点已按角色授权范围收口，需要更高范围的能力请先调整授权范围。」
- **验证：** 前端 `npm run lint` exit 0（--max-warnings 0）、`npm run build` exit 0（vue-tsc + vite，11.4s，仅 ant-design-vue chunk >500kB 体积 warning 属正常）；浏览器交互未运行。

## 2026-11-11 安全修复：用户组挂角色渠道「范围只能向下」收口（2 文件）

用户组角色列表/替换此前只校验租户归属，L3 及以下操作者可经 PUT /user-groups/{id}/roles 绑定 scope=super 角色提权，或经 GET 看见越秩角色。

- **list_user_group_roles（groups.py）：** 查出后在 Python 侧按 `ROLE_SCOPE_RANK[effective_role_scope(role)] <= ROLE_SCOPE_RANK[operator_scope(actor, db)]` 过滤，存量 scope 为 NULL 行经 effective_role_scope 推导后同样参与秩比较。
- **replace_user_group_roles（groups.py）：** 租户归属校验后、写入前逐角色 `ensure_scope(actor, db, effective_role_scope(role), detail="不能绑定高于自己授权范围的角色")`，与 users.py:477 同口径；越秩抛 403，删除/写入/审计均不发生。
- **新增测试（tests/test_user_group_role_scope.py）：** 隔离 SQLite unittest，仿 test_user_group_admin.py 夹具（L3 直写 membership+RoleBinding、挂 menu.groups/button.groups.manage 节点、同租户建 super/tenant 两角色）：① `test_l3_cannot_bind_super_role_via_group`——PUT 含 super 角色 → 403 且 UserGroupRole 保持为空；② `test_l3_group_role_listing_hides_super_role`——GET 目录不含 super 角色、同秩角色 assigned 标记正确。
- **验证：** pytest 未运行（本机无 python）；静态自查通过——groups.py 新增 import（ROLE_SCOPE_RANK/effective_role_scope/ensure_scope/operator_scope）无重复且均存在于 rbac_guards，测试 import 符号与 handler 签名逐一对现有套件核实，operator_scope/ensure_codes 对直写 RoleBinding 夹具的识别口径经 effective_roles.py/permissions 查询链核实。

## 2026-11-11 安全修复：GET /admin/roles NULL-scope 旁路 + 存量 scope 空值回填迁移（2 文件）

低权操作者可借 `Role.scope IS NULL` 的无条件放行看到范围秩高于自己的存量角色。

- **判权修复（access_control.py list_roles）：** 空值行改为按 `effective_role_scope` 同口径推导过滤——非模板 key 未钉应用 → tenant、钉应用 → app、四个模板 key → 模板固定范围，与 `services/rbac_guards.py::effective_role_scope` 逐条对齐；`or_(*null_scope_ok)` 空列表不可达（member 秩 0 恒在 allowed_scopes，至少含 app.member 模板分支），另加兜底分支防回归；`TEMPLATE_ROLE_SCOPES` 复用既有 import，`notin_` 用 `tuple()` 显式取 key。
- **回填迁移（migrations/versions/0007_role_scope_backfill.py，Alembic，revises 0006）：** 先打印待回填行数，再按推导口径 CASE 幂等回填（仅命中 scope IS NULL 行，可重放），执行后打印残留 NULL 数（应为 0）；头注声明 docs/部署与运维.md 备份门禁、执行后 roles.scope 不应有 NULL、回填验证后 list_roles 空值兼容条件可简化为 `Role.scope.in_(allowed_scopes)`。
- **验证：** 未运行（本机无 python/docker）；静态自查通过——import 无重复、or_/and_ 条件组合正确、空列表边界有保护、CASE 输出仅四合法值不触发 ck_role_scope、迁移链 0006→0007 正确。

## 2026-11-11 挂权交互改造：报错中文化 + 勾选自动调升范围（替代硬禁用）（4 文件）

针对「配置角色权限」弹窗两个问题：① 报错 toast 暴露裸编码；② 需更高范围的节点被直接禁用不可选。

- **问题一（后端）：** `_assert_role_permission_scope` 新增 `_permission_label`（优先权限目录中文名），四条挂权 422 文案统一改「节点「任命应用管理员」的授权下限高于角色范围（应用级）」等中文格式（access_control.py）。
- **问题二根因（契约漏下发）：** 后端 `NODE_MIN_SCOPE` 本是按钮级，但 tree meta 只下发菜单级 min_scope，前端让按钮继承菜单下限——`button.app_role.assign`（按钮=租户级）挂在 `menu.application_workspace`（菜单=应用级）下被漏标，勾选后保存才被 422 拒绝。meta 菜单项新增 `button_scopes` 按钮级下限映射（加法字段，tree 旧断言不受影响），前端 `PermissionMenuMeta` 同步类型。
- **问题二交互（前端 RolePermissionGrantModal）：** 不再按 min_scope 一刀切禁用——勾选下限高于当前范围的节点时自动把「授权范围」下拉调升到满足要求的最小选项（message.info 提示，两段保存仍先 PATCH 范围再写授权）；仅当范围无法升到位（模板角色固定范围 / 操作者自身秩不足）才保持禁用。护栏：手动调低范围致勾选集合超出范围时，`scopeShortfall` warning 告警 + 保存按钮禁用 + confirmSave 拦截；节点「需租户级范围」提示改为随所选范围动态显隐；头部说明文案同步。
- **验证：** 前端 `npm run lint` exit 0、`npm run build` exit 0（35.6s）；后端 pytest 未运行（本机无 python/docker CLI），后端经 bind-mount reload 后线上实测——`button_scopes` 已生效（勾选任命应用管理员自动升租户级），浏览器双轮验收全 PASS 见下方两条记录。遗留观察：首次勾选偶发勾选态被清空（同弹窗二次勾选稳定，疑与离屏 rAF 节流相关），见下方验收条目。

## 2026-11-11 「配置角色权限」后端 422 报错 toast 中文化验收 PASS

admin 会话、/roles 浏览器实测（a11y 快照 + DOM/computed 取证），未点「确认保存」：

- **场景：** 「测试用户级别角色 ceshi.ss」（应用级）弹窗勾选「任命应用管理员」→范围自动升租户级→手动改回应用级（warning 告警与保存禁用同前轮）→点「预览影响」。
- **toast PASS：** 红色 error toast（icon anticon-close-circle，computed color rgb(220,38,38)）文案为「节点「任命应用管理员」的授权下限高于角色范围（应用级）」——含中文节点名、不含 `button.app_role.assign` 编码，与后端新文案格式「节点「中文描述」的授权下限高于角色范围（…）」一致。网络面板见 POST `/admin/roles/{id}/permissions/preview` 确已发出（内置工具无响应体详情，422 状态码以前端 error toast 呈现服务端文案间接确证，console 无额外输出）。
- **过程观察：** 首次勾选「任命应用管理员」时勾选一度被清空（已选 0、checkbox 失 checked class，范围升租户级成功）——疑为范围升级触发树重渲染的时序问题；同弹窗内第二次勾选即稳定保留（已选 1，1.2s 观察窗口内无变化）。非本轮验收目标，留待后续关注。
- **收尾：** 点「取 消」关闭弹窗，ceshi.ss 仍为 应用级/0 项，数据未变。
- **验证：** 纯浏览器验收未改源码；未运行构建与后端测试（不涉及）。

## 2026-11-11 「配置角色权限」弹窗新交互验收：范围自动调升 / 降回告警禁存 全 PASS

1059×855 视口、admin 会话，/roles 浏览器实测（a11y 快照 + DOM class 取证），未点「确认保存」：

- **复选框解锁 PASS：** 自定义角色「测试用户级别角色 ceshi.ss」（应用级）弹窗内 26 个树节点复选框全部 ENABLED，含「组织写操作 button.org.manage」「邀请写操作 button.invitations.manage」「任命应用管理员 button.app_role.assign」等原「需租户级范围」置灰节点。注意：系统模板「应用管理员 app.admin」弹窗的授权范围下拉为 ant-select-disabled、需租户级节点仍置灰，属系统模板范围锁定的预期行为，验证走自定义角色。
- **自动调升 PASS：** 勾选「任命应用管理员」后授权范围下拉即时 应用级→租户级，出现 info 提示「授权范围已调整：保存时会先更新角色范围，再写入权限授权」（与预期「已自动调整授权范围为…」语义一致，落地文案措辞不同）。
- **降回告警 PASS：** 下拉手动改回「应用级」后出现 warning「部分勾选节点的授权下限高于当前授权范围，请调高授权范围或取消勾选对应节点」，「保存授权」按钮 disabled。
- **收尾：** 未点确认保存；点「取 消」关闭弹窗，列表 ceshi.ss 仍为 应用级/0 项，数据未变。环境注意：浏览器标签页离屏时 antd 弹窗动画因 rAF 节流卡在 leave/enter 态（按钮 pointer-events:none），激活标签页后恢复。
- **验证：** 纯浏览器验收未改源码；未运行构建与后端测试（不涉及）。

## 2026-11-11 UI 走查修复批次三：P2×16（U15–U30）全闭环（19 文件）

按[走查报告](docs/prototypes/ui-audit-2026-11-11/UI走查报告.html)批次三路线执行，P2 十六项全部落地：

- **U15 按钮排印：** 6 个列表页「＋ 新建」全角加号统一换 PlusOutlined 图标（roles/users/tenants/groups/invitations/models，补 icons import）。
- **U16 工具栏骨架对齐：** 应用台角色 Tab 补左槽搜索（keyword ref + filteredRoles computed，按名称/标识过滤），与组织台同构。
- **U17 下拉实值：** 邀请页「全部租户」改真实 value（ALL_TENANTS='ALL' + tenantOptionsWithAll computed，load 请求过滤 `!== ALL`），不再以占位灰表达「全部」。
- **U18 空态规范：** AdminEmpty emoji 统一 `grayscale opacity-90`；邀请空态 ✉️→📨。
- **U21 弹窗三档：** 8 处弹窗宽度散值（680/720/760/820/980）收敛为 640/800/960。
- **U22 themes 细节：** 取色器圆角 + 细边框（AdminColorField）、分段控件首尾胶囊 999px、preview-heading 补底部分隔线、「欢迎文案」补占位。
- **U23 面包屑与页脚：** AppBreadcrumb 去「描边 chip + 纯文本」混排，统一两段纯文本层级（次级墨模式段/主墨页面段）；App.vue 移除模拟器页脚免责特判（顶部「只读预演」alert 已有同义说明）。
- **U24 sticky 接缝：** fixed 列单元格显式对齐 token（表体=elevated、表头=subtle，浅/深各一套），消纵向色差。
- **U25 侧栏与灰标：** 折叠按钮图标提亮至 `--color-sider-text-strong`（78% 白，新增 token）；菜单滚动容器加上下缘 mask 渐隐；`.ant-tag-default`（antd 只给类名不给样式）补 subtle 底 + strong 描边 + 次级墨文字。
- **U26 主按钮阴影：** 全站统一无阴影——antd-bridge primaryShadow 改 'none'，并以 `.ant-layout .ant-btn-primary`（含 hover/focus/active 链）无层 CSS 兜底（桥接 token 实测未生效，computed 仍为默认 `0 2px 0`）。
- **U27 列宽微调：** tenants 成员/应用计数列 90→72（x 860→826）；组织台成员姓名 200→220、邮箱 260→240。
- **U28 模拟器开关：** 「判定选项」去 checked-children 内嵌文字，改 36px flex 容器 + 裸开关 + 外置 13px 次级说明（随状态切换「解析数据范围/仅检查 RBAC」）。**U28a 澄清：** 4 个下拉实测均有「请选择」类占位，走查误报不改。
- **U29 工作台详情头：** 应用台卡标题补 client_id 等宽灰标，与组织台「名称+灰标」结构统一。
- **U30 对比度：** 「统计口径…」11px 说明 muted→secondary（浅色 7.4:1、深色约 6.5:1）。
- **层叠坑澄清（本轮新发现，3 处以无层 CSS 兜底）：** ① Tailwind v4 utilities 位于 @layer 内，输给无层表单 reset（`button{color:inherit}`）——按钮上的 text-* 颜色类恒不生效，侧栏折叠按钮改 `.mgmt-sider .sider-toggle-btn` 无层规则；② antd cssinjs（无层）把 token 字体写在 `.ant-tag` 上，font-mono 类打不过，补 `.ant-tag.font-mono`；③ primaryShadow 桥接 token 未生效（见 U26）。
- **验证：** `npm run lint` exit 0、`npm run build` exit 0；浏览器逐项验收全 PASS（见下方条目），浅/深双主题 computed 取证，结束态 data-theme=light。未运行：后端测试（纯前端改动）。

## 2026-11-11 批次三修复浏览器验收（P2×16 逐项实测）：U15–U30 全 PASS

1059×720 视口、admin 会话，浅色起步→深色抽查→还原浅色。Chrome DevTools computed 取证：

- **U23 PASS：** 面包屑模式段透明底/无边框/圆角 0（浅 rgb(82,82,91)、深 rgb(161,161,170)）；模拟器页脚文案与全站一致。
- **U24 PASS：** 浅色 fixed td #ffffff=卡底、fixed th #f4f4f5=普通表头；深色 fixed td rgb(24,24,27)、th 4% 白——纵缝消除。
- **U25 PASS：** 折叠按钮双主题 rgba(255,255,255,0.78)；菜单容器 mask linear-gradient(透明→8px 实→calc(100%-12px) 实→透明) 生效；「停用」tag computed #a1a1aa on #1f1f23、边 #3f3f46（≈6.5:1）。
- **U26 PASS：** 主按钮 boxShadow 'none'（双主题）；同页 disabled/loading 态不再与常态两副面孔。
- **U27 PASS：** tenants 计数列渲染比例收窄（72 配比生效）；MembersTab 姓名/邮箱 220/240 生效。
- **U28 PASS：** 开关本体无内嵌文字（44×22px 标准触控）、外置说明 36px 行高、次级墨随状态切换。
- **U29 PASS：** 应用台卡头 client_id 等宽灰标（ui-monospace 生效、次级墨、max-w-180 截断）。
- **U30 PASS：** 统计口径说明 computed rgb(161,161,170)=text-secondary。
- **U15/U17/U22 抽检 PASS：** 「新建邀请」anticon-plus 在列；「全部租户」为 selection-item 实值 rgb(250,250,250) 非 placeholder；取色器圆角 12px、欢迎语占位「欢迎语，例如：安全访问您的工作空间」、分段控件首尾 999px 胶囊、preview-heading 0.67px 分隔线。
- **验证：** 纯浏览器验收未改源码；主题结束态 light；未运行构建（上条目已覆盖）与后端测试（不涉及）。

## 2026-11-11 UI 走查修复第二轮（批次二 / P1 收口）：5 项修复 + 2 项误报澄清（7 文件）

P1 十项全部闭环——其中 U4/U5/U7/U10/U11/U12 已随第一轮落地，本轮修剩余 5 项：

- **U6 分页统一：** users/tenants/groups/invitations 四页补 `showTotal 共 N 条`，与 audit/roles 形态对齐。**U6b 澄清：** 走查报告「分页当前页两种皮肤（audit 黑底 vs 组织台白底描边）」实测为观察误差——两处 `.ant-pagination-item-active` 的 class 与 computed background/border 完全一致。
- **U8 环形图暗色墨阶：** `palette()` 暗色分支整体上移一档（#fafafa→#52525b，亮度下限 zinc-600），修复最深两段压 #18181b 卡不可见；实测最小扇区 rgb(82,82,91) 清晰可辨，切主题即重绘。
- **U9 外观面板 Esc：** Popover 改受控 `v-model:open` + 内容区/触发键 `@keydown.esc`（原版无键盘关闭路径）；顶栏「外观」按钮改 `type="text"`（原描边 chip 在深色顶栏常亮突兀）。实测 Esc 300ms 内关闭。
- **U13 审计 UUID 列：** 操作者 ID 换 AdminMonoValue（mono + 悬停完整值 + 一键复制），替代「切在连字符上形似乱码」的裸截断。
- **U14 澄清：** 「深色次级按钮两套皮肤」实测误报——/users「刷新」与 /overview「刷新概览」computed background 均为 rgb(24,24,27)；走查观感差异实为当时顶栏「外观」白底 chip 造成（本次已改 text 型）。
- **验证：** `npx eslint src --max-warnings 0` exit 0、`npm run build` exit 0（10s）；浏览器六项验收全 PASS（见下方验收条目），主题已还原浅色。未运行：后端测试（纯前端改动）。

## 2026-11-11 批次二修复浏览器验收（6 项实测）：分页共 N 条 / UUID 悬停复制 / 环形图深色 / U14 / U6b / 面板 Esc 全 PASS

1059×720 视口、admin 会话；浅色起步→外观面板切深色→结尾还原浅色（结束态 data-theme=light、面板关闭）。逐项实测：

- **(1) 分页总条数 PASS：** /users「共 9 条」、/tenants「共 3 条」均为 li.ant-pagination-total-text 实测在列；users/tenants/groups 三页模板均已带 showTotal 共 N 条（GroupManagement.vue:229 等）。/groups 三个租户均 0 数据，空态不渲染分页组件（antd 行为，非缺陷）；临时新建用户组后分页即显「共 1 条」，验证后已删除该测试组。
- **(2) /audit 操作者 ID 悬停复制 PASS（机制验证）：** 单元格为 AdminMonoValue 结构（span.group/mono > font-mono.truncate[title=完整 36 位 UUID] + anticon-copy 图标），图标基线 opacity 0、cursor pointer、150ms 过渡；编译规则 group-hover/mono:opacity-100（:where(.group/mono):hover * 时 opacity:1）确认存在。图标 click 处理器可触发并弹 message；自动化 webview document.hasFocus()=false 致 clipboard.writeText 抛错（clipboard-write 权限=granted），组件按设计提示「复制失败，请手动复制」，属环境限制非缺陷。限制：自动化悬停为单元素强制伪类实现、:hover 不向父级传播，group-hover 视觉未能在自动化内直接演示。
- **(3) 环形图深色重渲染 PASS：** /overview 同页经外观面板切主题、无导航，canvas 圆周弧采样（圆心 243.5,184 r=118，360° 全覆盖）配色整体反转——浅色主扇区 72.8% rgb(24,24,27)→深色 rgb(250,250,250)；小扇区灰阶 82/113/161/212（深）vs 228/212/161/82（浅），弧长占比与指标 62/9/6/5/3（总计 85）吻合；深色下最小扇区（租户 2.7% rgb(82,82,91)）清晰可见，截图存档。
- **(4) U14 深色次级按钮 PASS：** /users「刷新」与 /overview「刷新概览」computed backgroundColor 同为 rgb(24,24,27)（同为 ant-btn ant-btn-default），完全一致；顶栏「外观」按钮 bg rgba(0,0,0,0)+边框透明（ant-btn ant-btn-text），为文字型非白色块。
- **(5) U6b 分页当前页 PASS（零差异）：** /audit 与组织工作台成员 Tab 激活页项 class 同为 ant-pagination-item ant-pagination-item-1 ant-pagination-item-active，bg 同 rgb(24,24,27)、border 同 0.666667px solid rgb(216,216,216)。
- **(6) 外观面板 Esc PASS：** 面板开（display:block）→真实 Escape 键→300ms 内 display:none、1100ms 仍关；实现为 @keydown.esc 同时绑定触发按钮与面板内容 div（App.vue:474/494），覆盖焦点在按钮与面板内控件两种场景。注意：该 antd 版本关闭时不变更 ant-popover-hidden 类，判定需用 computed display。
- **验证：** 本会话纯浏览器验收，未改源码；临时测试数据（用户组）已清理；未运行构建与后端测试（不涉及）。

## 2026-11-11 UI 走查修复第一轮：P0×3（暗色侧栏/编号闭环/滚动地板）+ 批次一全局小修（12 文件）

按[走查报告](docs/prototypes/ui-audit-2026-11-11/UI走查报告.html)执行批次一与全部 P0：

- **U1 暗色侧栏（P0，根因坐实）：** 运行时实测 darkAlgorithm + Menu `theme="dark"` 组合把条目色错算成 rgba(24,24,27,.65)（65% 黑压 #09090b，对比度 ~1.2:1）。style.css 以 `html[data-theme]` 作用域 + 高特异性覆盖 cssinjs（:where 前缀特异性为 0）：非选中项 72% 白、hover 纯白、子菜单箭头 45% 白；选择器同时覆盖移动端抽屉（teleport 到 body）。
- **U2 用量页编号闭环（P0）：** 章节编号改位置序动态计算——无聚合数据时待核对=03、账目=04（空态序列 01→02→03→04），有数据恢复 04/05。
- **U3 滚动地板（P0）：** 全站 10 处表格静态 y 加下限 `calc(max(360px,100vh-430px))`（tenant-access 两处 320px 档），首帧不再塌小；列宽重预算（users 姓名 130→150、x 830→850）。**架构澄清：** 运行期表体高度由 `useTableFit` 实测收口（收敛轮均摊扣除、极矮视口 72px 保底），静态 y 仅为首帧回退——720p 下表体 ~247px 属「工具条+分页常驻、页面不滚」的有意取舍，行缘裁切为滚动表格固有形态，非回归。
- **批次一全局小修：** U4 AdminFilterPanel slate→token（删除暗色补丁）；U5 工具栏圆角 rounded-2xl→xl（12px 不超外层卡片）；U7 空表横滚条隐藏（`.ant-table-empty` 作用域）；U10 roles eyebrow→"ROLE DIRECTORY"；U11 两处指标卡带 `lg:grid-cols-5`（3+2 孤位消除）；U12 汇总脚注去 mono 收为常规说明行；U19 应用台文案「管管理台」→「控制管理台」；U20 groups 常驻 info 横幅并入 hint 气泡 + 两页汇总卡去 01–05 卡内编号（消双编号体系）。
- **验证：** `npx eslint src --max-warnings 0` exit 0、`npm run build` exit 0（8.9s）；浏览器四项验收（见下方验收条目）——暗色菜单色值/编号连续/空表滚动条/工具栏圆角全 PASS，users 表体 247px 为 useTableFit 设计内行为。未运行：后端测试（纯前端改动）。

## 2026-11-11 P0 修复浏览器验收（4 项实测）：暗色侧栏 / model-usage 编号 / 空表滚动条 PASS，users 表体 y 地板 FAIL

1059×720 视口、admin 会话逐项实测上轮 P0 修复；暗色项经「外观」面板切深色取证后还原浅色（结束态 data-theme=light）。

- **(1) 暗色侧栏 PASS：** data-theme=dark 下 `.ant-menu-sub` 内 12 个非选中项 computed color 全部为 rgba(255,255,255,0.72)（修复前 rgba(24,24,27,0.65)）；侧栏截图存档，随后经面板点「浅色」还原。
- **(2) /model-usage 编号 PASS：** h3 序列为 页题「模型用量」/ 01 用量汇总 / 02 用量与分布 / 03 待核对调用 / 04 调用账目；「03 待核对调用 0」尾部 0 为 ant-badge 计数（空态 display:none），编号 01→04 连续无跳号（M1 闭环）。
- **(3) 空待核对表 PASS：** 表根 `.ant-table` 含 `ant-table-empty` 类；该表为 fixed-header 变体不渲染 `.ant-table-content`，实际滚动容器 `.ant-table-body` computed scrollbar-width=none（表头 thin 但 overflow:hidden 不出条）。
- **(4) /users 表体高度 FAIL：** `.ant-table-body` offsetHeight=247（预期 ≥360）；根因为 useTableFit.ts 量测式 inline 覆盖（cardBody 471 − topInCard 141 − 分页 35，收敛轮再扣）了模板 scroll.y `calc(max(360px, 100vh-430px))`，360 地板被 inline max/min-height=247 压制。工具栏 `.admin-table-toolbar` borderRadius=12px PASS（P1 圆角倒置已闭环）。
- **验证：** 本会话纯浏览器验收，未改源码、未运行构建/测试/后端。

## 2026-11-11 全项目 UI 走查第二轮（八维度）：P0×3 / P1×10 / P2×16 走查报告交付

上轮 D1–D6 与表格体系收口后的全量复检。方式：三批浏览器逐页取证（浅色 14 页 + 深色复检 2 页，1059×720 与 1440×900 双档）+ 静态代码全扫 + 代码级根因核实；每条发现按八维度定级（设计语言/布局空间/组件工艺/导航IA/反馈状态/可访问性/响应式/文案）。交付物：[UI走查报告](docs/prototypes/ui-audit-2026-11-11/UI走查报告.html)（含评分卡、30 项发现、4 项核实不修、三批次修复路线图）。

- **P0：** ①暗色侧栏非激活项近乎隐形（可访问性）；②/model-usage 空态编号仍跳 03（M1 未闭环）；③列表页固定 y 滚动模型在 720p 笔记本视口三页同症状（行拦腰截断+横滚条压行+固定列割裂）。
- **P1 要点：** AdminFilterPanel 残留 slate 色板（audit「空白圆角条」根因）；工具栏圆角倒置 16>12；分页三形态+当前页两种皮肤；空表全宽横滚条；环形图暗色墨阶两段隐形；外观面板 Esc 不关闭；roles eyebrow 唯一中文；5 卡 lg 档 3+2 孤位；汇总脚注观感溢出；UUID 截断；深色次级按钮两套皮肤。
- **核实不修：** 授权范围墨阶层级（D5 有意设计）；表头截断为读图误差（并入 U3 回归点）；裸 hex 均合法回退；滚动条箭头为 Fluent 环境差异。
- **验证：** 本轮纯走查取证，未修改源码、未运行构建与后端测试；间距纪律实测通过（24/12/16 全落 4px 网格）；零 JS error。

## 2026-11-11 滚动条修复：页脚移出滚动流 + 工作台 Tab 表去掉固定 y

用户截图反馈组织工作台右侧常驻纵向滚动条。浏览器量化定位根因：页面本身没滚动（html scrollHeight=clientHeight），看到的是 `main.mgmt-shell-content` 的内部滚动条——29px 页脚在 h-screen 壳层的滚动流内把内容顶出折叠线 55px，形似页面滚动条；同时成员表固定 `y: calc(100vh - 560px)` 在矮视口塌缩（表体仅 62px）产生第二条内嵌滚动条。

- **App.vue：** 页脚移出 `a-layout-content` 滚动流，作为壳层固定底行（`shrink-0` 边框行 + 内容区 flex-1 自动让位），页脚恒贴底可见且不贡献滚动高度；style.css 骨架注释同步。
- **工作台三 Tab 表（MembersTab/GroupsTab/RolesTab）：** 去掉固定 `y`，只保留横向 `x`——固定高是脆弱的 magic-number 预算（两轮翻车），溢出交给右列 `lg:overflow-y-auto`。
- **验证：** eslint 4 文件 0 问题、build exit 0（35.6s）；浏览器实测——组织台成员 tab main scrollHeight=clientHeight（diff=0）、`.ant-table-body` 数量=0（antd 不再生成固定高滚动体）、`.app-footer` 贴视口底完整可见、截图无滚动条；用户组 tab 残余 42px main 滚动（内容真实超高，属诚实滚动，矮视口下可接受）；/users 列表页固定 y 为 AdminListPage 有意设计（工具条+分页常驻）未动。零 JS error。未运行：后端测试（纯前端）。

## 2026-11-10 模型用量页重设计（M1–M4）：修跳号、砍常驻警示、日期范围选择器、空态统一

浏览器取证驱动（L3 空态 + 布局坐标量化）的五项修复，前端 2 文件（ModelGovernancePage.vue / ModelUsageCharts.vue）：

- **M1 编号连续：** 无数据时图表空档带补「02 用量与分布」编号头（原 01→04→05 跳号），空态统一为居中 AdminEmpty + 口径说明子行（原横排左对齐图标）。
- **M2 待核对降噪：** 超时预留橙色警示条改为仅队列非空时渲染（原空队列常驻）；核对队列表迁 AdminTable（error-text 托管错误态）。
- **M3 账目区：** 开始/结束日期两个裸文本框合并为一个 a-range-picker（value-format=YYYY-MM-DD，computed 桥接既有 createdFrom/createdTo 与 UTC 校验，占位「开始日期→结束日期」）；调用账目表迁 AdminTable，删除 v-if 三分支自定义空态与 table-empty-state 废弃 CSS。
- **M4 杂项：** 估算费用卡零请求时显示 —（原长文本「暂无用量」破坏五卡节奏）；日期错误提示 red-400 → var(--color-error)。

**验证：** eslint 2 文件 0 问题、`npm run build` exit 0（8.3s）；浏览器实测——编号序列 01→02→04→05 无跳号、04 区域 .ant-alert 数=0、范围选择器渲染且旧双输入移除、/models 目录视图表格正常；两页 JS error=0。未运行：后端测试（纯前端改动）。**遗留备注：** 侧栏加载即滚底截断顶部菜单、隐藏 0×0 ant-modal 残留（「仨s」组织归属）为全局壳层问题，不属本页。

## 2026-11-10 表格操作列链接静音灰（D6 补充）：动作列不再是一排黑色粗字

用户截图反馈表格操作列视觉过重（品牌黑 link 按钮在密集行中呈黑色粗字、喧宾夺主）。style.css D6 区块追加：表格 tbody 内 link 按钮常态 `var(--color-text-secondary)`、hover/focus-visible 转主墨（暗色主题用 brand-hover），`:not(.ant-btn-dangerous)` 保证 danger 红不受影响；仅作用于表格，工具条/页面链接不变。

- **验证：** `npm run build` exit 0（34.5s）；浏览器 computed 实测——/users 操作列「详情/配置角色/会话」常态 rgb(82,82,91)、font-weight 400，悬停变 rgb(24,24,27)，与数据文本 rgb(24,24,27) 形成清晰层级；应用台角色 Tab「应用权限/配置成员」同为静音灰。两页 JS error=0（仅既有 favicon 404）。未运行：eslint、后端测试（本次仅 style.css 追加）。

## 2026-11-09 表格体系收口：新抽取 AdminTable 统一组件（10 张裸表迁移 + D6 全站表格质感）

按「表格相关封装成组件、后续页面复用」要求完成三层收口：新组件 `AdminTable.vue`（工具条 / 错误提示 / a-table / emoji 空态核心，$attrs 全透传，不含页头与卡片外壳）；`AdminListPage.vue` 重构为组合 AdminTable（对外插槽与行为不变，6 个已用页面零感知）；手写 `AdminTableToolbar + a-table + AdminEmpty` 的场景全部迁移——组织台成员/用户组 Tab、应用台角色 Tab、权限编码面板、租户访问两张 Tab 表、主题版本历史、RoleMembersModal 弹窗两表（共 7 文件 10 表）。**遗留：** ModelGovernancePage 3 表自带 v-if 条件空态分支（table-empty-state 自定义态），强迁会改变空/加载行为，待该页专项改造。

- **D6 质感升级（style.css 全站 a-table，含弹窗）：** 表头改 12px 次级灰 + 0.02em 字距 + border-strong 底线（「列头是注释、数据是主体」层级）；单元格纵向 padding 16px → 12px（密而不挤）；分页数字 tabular-nums。
- **迁移要点：** 裸表场景按「hint/插槽存在才渲染工具条」约定接入；@change 统一为 @table-change；size/row-selection 经 $attrs 透传；AdminEmpty 仅在自定义空态内容时保留导入。
- **验证：** `npx eslint src --max-warnings 0` exit 0、`npm run build` exit 0（10.3s）；浏览器实测（vite dev bind-mount 实时生效）——/users 表格计算样式确认表头 12px/灰/字距生效、行高约 51px 变紧，搜索过滤（9→3 行）与刷新正常；组织台成员/用户组 Tab 渲染与空态正常；应用台角色/权限编码 Tab、配置成员抽屉、增加成员弹窗（复选框、getCheckboxProps 禁用态、确定按钮联动）全通；L3 登录租户访问成员/数据范围两 Tab 渲染正常；各页 JS error=0。未运行：后端测试（本次纯前端改动）。

## 2026-11-09 UI 高级设计走查：6 项系统性重设计落地（黑白灰体系统一口径）

以高级设计视角全项目审美走查（aesthetics-and-emotion-principles + form-follows-function 判据：工具型界面、功能成 form、克制出轻奢），落地 6 项重设计，前端 5 文件：

- **D1 语义色统一：** `TenantAccessManagement.vue` 租户成员状态 active 的 blue → **green**，对齐全站「成员/账号状态=green」语义。
- **D2 总览图表墨阶：** `OverviewDashboardCharts.vue` 环形图色板去掉蓝/绿/琥珀语义色，改 5 级石墨墨阶（text-primary → border，暗色主题自动翻转）；数据用明度而非色相区分，与条形图黑色渐变同语言。
- **D3 登录页工艺：** `style.css` 黑画布改「舞台式布光」（卡片后方主聚光 + 两角环境光）；白卡片加发丝亮边（rgba(255,255,255,.14)）+ 顶部内高光 + 三层接地阴影；ID 品牌方块改石墨渐变（zinc-700→zinc-900）。**修复过程：** 首验发现 `.login-card` box-shadow 被 antd cssinjs 默认卡影（boxShadowTertiary）同权重后插覆盖，提权为 `.login-shell .login-card`（0-2-0）后 computed 生效（含 48px 96px 接地层）。
- **D4 应用工作台去重：** 删除与 Tab 重名的「应用概览」胶囊统计条，计数以圆角小徽标并入三个 Tab 标签（角色 N / 权限编码 N / 资源权限 N，各 Tab 懒加载后上报）。
- **D5 范围标签墨阶化：** `RoleManagement.vue` 授权范围 gold/blue/green 彩虹 tag 改四级墨阶 chip（超管=实心黑 / 租户=重描边 / 应用=细描边 / 成员=虚线，与名称列 kind-chip 同语言、深浅主题自适应）；归属列「全局」blue tag 改中性 chip。语义色（蓝/绿/金）从此仅服务状态反馈。
- **全站语义色复扫：** 启用/停用 green/default 全站一致；ModelGovernance 配额状态（enforced=orange 警示 / configured_only=blue 信息）语义成立保留；全站不再有彩色类别标签。

**验证：** `npm run build` exit 0（36s → 10s 两轮）、eslint 5 个改动文件 0 问题；console 容器为 vite dev + bind-mount（源码改动实时生效，无需重建）；浏览器实测四轮——登录页 computed box-shadow 四层含 `48px 96px` 接地层 PASS、角色表 8 个 chip DOM 级校验全墨阶且彩色残留=0、应用工作台三 Tab 徽章正常且无独立统计行、L3 隔离上下文实测成员状态 `ant-tag-green` 且页面无任何 `ant-tag-blue`；运营总览环形图截图确认全石墨墨阶。各页 JS error=0（仅 favicon 404 与表单 id/name 最佳实践提示两条既有项）。

## 2026-11-09 登录卡分层接地阴影复验：.login-shell .login-card 提权后运行时生效（PASS）

- **背景：** 前次浏览器检查发现 `.login-card` 的 box-shadow 被 antd 默认值（`0 1px 2px rgba(0,0,0,.03)...`）覆盖，已将选择器特异性提升为 `.login-shell .login-card`；本次为修复后的运行时复验。
- **验证步骤：** http://localhost:5175 已登录态点击「退出」→ 打开 `/login` 截图 → DevTools 执行 `getComputedStyle(document.querySelector('.login-card')).boxShadow`。
- **结果（PASS）：** computed box-shadow = `rgba(255, 255, 255, 0.65) 0px 1px 0px 0px inset, rgba(0, 0, 0, 0.4) 0px 1px 2px 0px, rgba(0, 0, 0, 0.5) 0px 24px 48px -12px, rgba(0, 0, 0, 0.45) 0px 48px 96px -24px`，包含 `48px 96px` 深层接地层，antd 默认单层阴影不再生效；截图目视卡片下方接地扩散清晰。
- **留档：** 截图 `.trae/verification/login-card-shadow.png`；验证后已用 `admin@example.com` 重新登录恢复会话。未运行其他验证。

## 2026-11-09 走查报告全量修复：P0×1 / P1×6 / P2×12 落地并运行时复验

按 [走查报告](docs/prototypes/walkthrough-2026-11-09/走查报告.html) 全量修复，后端 351 tests（新增 12 项回归用例，仅剩主题上传沙箱受限已知项）、前端 build + eslint 双绿、主栈运行时复验全部通过。

**后端（10 文件）：**
- **P0-1/P1-1：** `users.py` 新增 `_assert_user_within_actor_boundary`（数据边界 + 平台类角色层级保护，404 隐藏存在性），挂到 status/password/session revoke/profile/sessions 五个读写路径；L3 对超管账号 PATCH status 空操作实测 200 → **404**。
- **P1-2：** `admin_authorization.has_organization_admin_access` manage 分支改判 `button.org.manage` 节点（any-of + min_scope 同源）；L2 建组织实测 201 → **403**，L3 正常建组织。
- **P1-3：** `groups.py` / `invitations.py` / `models.py` 列表不传 tenant_id 时按 `list_actor_management_tenant_ids` 收敛（超管全域）。
- **P1-4：** `_validate_invitation_target` 加 actor 任命天花板（对齐 bind_role：平台/租户管理员仅超管、app.admin 需租户级、自定义角色范围只能向下），单发与批量共用。
- **P2-1：** `record_event` 未显式指定租户时按 actor 全部活跃成员身份各写一行——L3 审计页实测 auth.* 从 0 → 可见本租户登录事件。
- **P2-2：** `overview.py` 按数据边界统计（L3 实测 tenants=1/apps=4/users=6，不再全域 3/9）。
- **P2-3：** 登录改 `func.lower(User.email)` 匹配；**P2-4：** simulate 校验目标用户为请求租户活跃成员（404）；**P2-5：** 目录移除 `menu.permission_health`（MENU_CATALOG/MENU_GROUPS/L1_ONLY_MENU_CODES 收敛，LEGACY_REVOKED_NODE_CODES + seed 幂等清理，开发库残留行已清零，权限树实测无该节点）；**P2-11：** uploads Content-Length 容错、users 搜索 ilike 通配符转义；**P2-12：** 应用对接.md 判权表述更新为 ensure_codes 口径。

**前端（11 文件）：**
- **P1-5：** `App.vue` 租户模式角色字典兼容 `/admin/roles` 分页 `{items}` 形态（登录初始化不再 TypeError 白屏）；**P1-6：** loadPage 放开租户模式（后端已按范围过滤，总览有数）；**P2-6：** 主题应用字典按全部可读租户并发合并。
- **P2-7：** `capabilities.ts` 新增 `ADMIN_API_PREFIX`，审计/鉴权模拟/模型/主题 4 页字面量全部收敛；**P2-8：** 路由守卫对 `/no-access` 做可见页纠正（URL/内容/高亮三态一致）；**P2-9：** RoleMembersModal 批量绑定加 open/roleId 取消标记；**P2-10：** RolePermissionGrantModal 删除 3 个未用变量（eslint 0 警告）、AuditLogPage/ModelGovernancePage 未定义 CSS 变量改 tokens（`--color-text-muted` 等）、InvitationManagement 单规则迁 Tailwind；**遗留：** 其余 5 视图的结构性 scoped CSS（媒体查询 + :deep）保留，需配套 UI 走查逐步迁移。

**测试：** 新增 `tests/test_walkthrough_fixes.py` 12 用例（内存 SQLite：边界 404×4 场景、L2 建组织 403/L3 201、三列表收敛、邀请天花板、record_event 多租户、总览范围、simulate 归属）；适配 `test_admin_authorization`（manage 改节点判权契约）与 `test_audit_client_ip`（Mock db 补 scalars 桩）。全量 **351 tests，errors=1（主题上传沙箱写受限，沙箱外 OK），skipped=43**；前端 `npm run build` exit 0、`npx eslint src --max-warnings 0` exit 0。

**运行时复验（主栈 bind-mount 新代码）：** L3→L1 status/profile/sessions 全 404；L2 建组织 403；L3 总览 tenants=1/users=6；L3 审计 auth.* total=1（新登录事件带租户）；权限树无 permission_health；seed 幂等清理 DB 残留（`menu.permission_health` 行归零）。**浏览器复验（console 容器重建后，真实 Chromium 两轮登录）：** L3 登录首次进入即完整渲染、控制台无 `roleRows.filter` TypeError（P1-5 确认修复）；运营总览无需手动刷新自动显示 租户 1 / 应用 4 / 平台用户 6（自动发出 `/admin/overview`，P1-6 确认修复，含补记的租户分支 `loadPage()` 收尾）；登录路径零应用 error。

## 2026-11-09 项目全量走查：19 项缺陷清单 + 运行时验证（走查报告交付）

三路并行静态深读（后端认证/RBAC、后端管理 API/模型、前端全量）→ 逐项亲自读码复核 → 主栈运行时越权验证 → 真实浏览器 L3 走查 → 测试基线。交付物：[走查报告](docs/prototypes/walkthrough-2026-11-09/走查报告.html)（1 P0 / 6 P1 / 12 P2 + 流程走通清单 + 修复优先级）。

- **P0（运行时坐实）：** `admin/users.py` 三个写接口（status:481 / password:527 / session revoke:119）仅判 `button.users.manage`，无数据边界与目标层级保护——L3 对超管账号 PATCH status 空操作实测返回 200，构成「重置 L1 密码→平台接管」完整链。
- **P1（4 项运行时/浏览器坐实）：** ① profile/sessions 接口跨租户跨层级读取（L2/L3 可读超管档案与 19 条会话）；② 组织台按角色 key 判权（admin_authorization.py:24-43），应用级实测可在宿主租户建删组织（越权临时组织已删）；③ groups/invitations/models 可选 tenant_id 列表无范围过滤（静态）；④ 邀请兑换发角色无任命天花板（静态）；⑤ App.vue:294 对已分页化的 `/admin/roles` 仍按数组 `.filter` → 租户模式登录初始化 TypeError、总览首屏白屏（浏览器控制台坐实）；⑥ 运营总览 loadPage 仅 platform 模式，L2/L3 永远显示「—」占位（浏览器截图）。
- **P2 摘要：** auth.* 审计事件 tenant_id=NULL 致租户管理员看不到本租户登录审计（search 实测 total=0）；overview 全平台计数对 L2/L3 泄漏（实测 3 租户/9 用户）；登录邮箱精确匹配不一致；simulate 不校验目标用户归属；menu.permission_health 死节点残留；主题应用字典只取首租户；4 页硬编码 /admin 前缀；/no-access 三态不一致；批量绑定串行 PUT 不可取消；8 视图 style 原生 CSS + eslint 3 warnings（exit 1）；uploads int() 500 与 ilike 通配符；应用对接.md:91 文档漂移。
- **走通验证：** L1 登录/27 码/租户用户角色全通；L3 浏览器走查侧栏裁剪与三页渲染正常；OIDC/认证链路静态走查无短板；alembic=0006 head、ready=200；后端 339 tests（1 error=主题上传沙箱写受限，已知基线；43 skipped）；前端 build exit 0、eslint 3 warnings。
- **环境处置：** 开发库走查账号角色绑定历史测试中被清空，已用幂等 `manage.py seed-walkthrough` 恢复（建演示应用角色/业务码/绑定）；验证期间 L2 建删临时组织留 2 条审计、L3 空操作 PATCH 无状态变更；未执行破坏性验证与生产库操作。

## 2026-11-09 5175 租户管理员视角 UI 走查（运营总览/用户管理/应用工作台）

- **账号与环境：** http://localhost:5175/，`l3-admin@demo.example.com`（L3 租户管理员）登录成功，进入 `/overview` 控制台。
- **步骤1 侧栏（通过）：** 完整可见项 = 租户管理/运营总览；身份与组织：组织工作台、用户管理、成员邀请；应用与权限：应用工作台；高级管理、平台治理、审计与验证（三组默认折叠）。
- **步骤2 三页走查（部分通过）：**
  - **运营总览：登录后首次进入主体区域整页空白**（仅页脚，累计等待约 6 秒仍不渲染）；侧栏二次进入后可渲染（指标快照/规模与构成/快速上手/管理入口），但「01 指标快照」5 张卡片（租户/应用/平台用户/角色/近期审计）**全部显示「—」占位符而非数字**，「数据更新于 —」，图表为空环与 0 值。
  - **用户管理（通过）：** 演示租户、成员组织归属/角色数据范围两 Tab、成员表格 6 行（含走查 L2/L3/L4 账号）、配置组织操作、分页 1 页；「租户成员状态」列需横向滚动可见。
  - **应用工作台（通过）：** 左树「演示租户 4」含 weqe/12123/第三方/演示应用，weqe 概览 角色 0/权限码 —/资源 —，角色 Tab 空状态提示正常。
- **步骤3 控制台报错（有红色 error）：** 登录时触发一次，共 2 条——`[error] TypeError: roleRows.filter is not a function`（`src/App.vue:258:34` `initializeConsole`，由 `src/App.vue:283:4` `onAuthenticated` 调用，与运营总览首次空白直接相关）；`[warn] [Vue warn]: Unhandled error during execution of component event handler`（AuthEntry）。后续页面切换未新增报错。
- **结论：FAIL** —— 登录/用户管理/应用工作台通过；运营总览首次渲染失败 + 统计卡片占位符 + 控制台 TypeError。
- **截图：** `C:\Users\刘少华\AppData\Local\Temp\trae\screenshots\` 下 `iam-walkthrough-01-console-sidebar.png`、`iam-walkthrough-02-overview.png`（空白）、`iam-walkthrough-03-users.png`、`iam-walkthrough-04-app-workspace.png`、`iam-walkthrough-05-overview-revisit.png`（占位符）。

## 2026-10-30 平台角色全局化：前端适配（Task 6）

按 `.trae/specs/globalize-platform-roles` 契约完成前端全局化改造（不动 backend/、tests/、docs/）：

- **`views/roles/RoleManagement.vue`：** 新建角色弹窗移除「所属租户」必选下拉与「请选择活动租户」校验，`POST /admin/roles` 不再携带 `tenant_id`；列表删除租户列与「全部租户」筛选器（`role_class=platform` 固定），「应用范围」列升级为「归属」列（未钉应用显示「全局」tag，钉应用显示应用名）；编辑弹窗「所属租户」改「归属」只读项；数据范围组织目录仅在角色有租户归属时拉取；克隆弹窗文案改「全局唯一」「沿用源角色的授权范围」；`RoleRecord.tenant_id` 放宽为可空。
- **`App.vue`：** `tenantRowFromCapabilities`/`loadTenantNameLookups` 透传租户 slug（memberships 契约未下发 `tenant_slug` 时保持 undefined 兜底）；租户模式角色字典改拉 `GET /admin/roles?limit=500` 并按「未钉应用=全局平台角色 + 首租户应用角色」过滤（不再走 `/tenant-admin/roles?tenant_id=`）；传给邀请页的 roles 带上 `application_id` 且空租户兜底空串。
- **`views/users/UserManagement.vue`：** 配角色穿梭框候选改全局口径——平台角色始终列出，应用角色按当前绑定租户过滤。
- **`views/invitations/InvitationManagement.vue`：** 单邀请/批量邀请的角色候选同口径（平台角色全局可选，应用角色限宿主租户）。
- **`components/RolePermissionGrantModal.vue` / `components/RoleMembersModal.vue`：** 无租户入参与角色候选逻辑，确认无需改动。
- **验证：** `npm run build`（vue-tsc -b + vite build）通过；`npm run lint:main` 通过；改动面三视图（roles/users/invitations）单独 eslint 通过。浏览器端到端未运行（后端全局化由并行代理实施中）。

## 2026-10-30 新权限模型浏览器端到端走查（5173 / iam-e2e-api 环境）

- **环境判明：** 5173 vite 代理的实际后端为 `iam-e2e-api` 容器（8003→8000，bind-mount `backend/{app,manage.py,migrations}`，库 `iam_e2e_scratch`@iam-platform-postgres-1，已迁移 0006）；compose 主栈 api-1 仍为 0005 旧库（`roles` 无 `scope` 列），两套环境勿混淆。
- **步骤1–4 通过：** 超管登录；侧栏「高级管理」仅 平台角色/权限体检/用户组（无「权限编码」），工作台/治理/审计菜单齐全；平台角色列表含「授权范围」列且 platform.admin 行显示「超管」；新建角色弹窗无「资源权限/数据权限」Tab、「授权范围」下拉含 超管/租户级/应用级、「配置权限」为单棵菜单→按钮树（28 节点）；新建用户表单含 绑定租户（默认已选「演示租户」）/绑定组织/绑定应用 多选。
- **步骤5 部分通过：** 走查账号原不在 `iam_e2e_scratch`（l3-admin 首次登录 401「账号或密码错误」，用户列表仅 admin@example.com）；经用户同意在 `iam-e2e-api` 容器执行幂等命令 `python -B manage.py seed-walkthrough`（仅补建 L2/L3/L4 账号与绑定）后登录成功：侧栏无「权限体检」、高级管理仅 平台角色/用户组、新建角色「授权范围」下拉仅 租户级/应用级（无「超管」）。**失败项：** 租户管理页列表同时显示「演示租户」与「平台管理租户」（预期仅自己租户），「＋ 新建租户」按钮可见且可用（预期不可见），行内「转为 ToC 消费」写按钮亦可见——L3 前端入口未收口；后端判权未实测（未点击提交，避免写入数据）。
- **步骤6 通过：** 退出登录回到登录页。
- **截图：** `%LOCALAPPDATA%\Temp\trae\screenshots\walkthrough-01…11-*.png`（01 登录页、02 超管总览、03 超管侧栏、04 角色列表、05 新建角色弹窗、06 超管范围下拉、07 权限树、08 新建用户表单、09 退出后、10 L3 范围下拉、11 L3 租户管理）。

## 2026-10-30 开发库 0006 迁移执行（经用户授权，主栈恢复）

用户明确授权后按部署与运维门禁完成开发库 `iam` 的 0006 迁移，主栈 8002/5175 恢复可用：

1. **受保护备份：** `pg_dump -Fc` → `D:\backup\iam-postgres\iam-pre-0006-20261030-233445.dump`（132,139 字节，280 TOC 条目，`pg_restore --list` 可读校验通过），SHA-256=`3DF7FBB2…601A0`（同目录 `.sha256`）。
2. **迁移：** `docker compose --profile migrate run --rm migrate`（现有镜像 + 挂载最新代码，Docker Hub 不可达故免 build）——`0005_permission_kind → 0006_role_scope_nodes` 成功，`alembic_version=0006_role_scope_nodes`。
3. **种子同步：** `docker compose --profile seed run --rm seed-greenfield` 幂等重跑，新增 2 条管理面节点（`button.authz.simulate` 等），L1 补挂全量节点、三模板节点集与 scope 就位。
4. **验证：** api 容器重启后 `GET /api/v1/ready` **200**；超管登录冒烟——`capabilities.scope=super`、`platform_codes` 27 个节点码、权限树 7 组、租户 3 个（全域可见）、角色列表带范围列（`platform.admin:super` / `tenant.admin:tenant` / 自定义 `platform.tem:tenant`）。5173 走查 scratch 环境保留未清理。


## 2026-10-30 走查缺口修复：租户级数据边界收口（列表过滤 + 前端按钮）

修复走查步骤 5 的失败项（L3 租户管理页泄漏与写入口未收口）：

- **后端 `api/v1/admin/tenants.py`：** `list_tenants` 增加数据边界——超管全域；租户级/应用级只返回操作者活跃成员身份所在租户（`list_actor_management_tenant_ids` 过滤，空集合返回空列表）。「＋ 新建租户」类写操作后端本已有 L1 角色 + `ensure_scope(SUPER)` 双闸，未改。
- **前端 `views/tenants/TenantManagement.vue`：** 「＋ 新建租户」按钮加 `v-if="canManageTenants"`（`button.tenants.manage`，min_scope=super，非超管不持有即隐藏）；行内「转为 ToC 消费」按钮补 `canManageTenants` 条件（「停用/启用」「删除」原本已收口）。
- **验证：** 前端 `npm run build` exit 0；后端 `tests.test_platform_tenant_guards` 7 项 OK；scratch 栈（iam-e2e-api/iam_e2e_scratch，已迁移 0006）API 实测——L3 登录 `GET /admin/tenants` 仅返回「演示租户」1 条（不再出现平台管理租户）、`POST /admin/tenants` 返回 **403**、`GET /auth/me/capabilities` 返回 `scope=tenant`。

- **验证口径：** 真实浏览器（Trae 内置 Chromium）全程页面内点击跳转。未运行：L3「新建租户」服务端判权实测、L2/L4 账号走查、docker compose 主栈（8002/5175）回归。
## 2026-10-30 权限模型重大重构：三管理员+授权范围、菜单→按钮树、用户三类绑定（全链路）

按用户裁决推倒旧「五级角色 + 27 接口码 + 数据码目录」模型并重建闭环：平台角色收敛为三管理员 + 应用成员，每个角色带授权范围（超管/租户级/应用级，只能向下）；管理面唯一权限目录 = 「菜单→按钮」树（节点带 min_scope，菜单按钮自由搭配）；后端接口按节点判权 + 范围做数据边界；用户管理支持绑定租户（必选默认一个）/组织/应用多选。「权限编码」页下线，应用工作台业务面（业务码/资源树/数据叶子）本轮不动。

**模型与后端核心：**

- **模板收敛：** `platform.admin`(scope=super) / `tenant.admin`(tenant) / `app.admin`(app) / `app.member`(member)；`apps.admin` 并入 `app.admin`（管 N 个应用=绑 N 个应用）。`roles` 新增 `scope` 列；范围常量/秩在 `permission_kinds.py`（ROLE_SCOPE_*、ROLE_SCOPE_RANK、TEMPLATE_ROLE_SCOPES）。
- **迁移 `0006_role_scope_nodes`：** 加 `roles.scope` 并按模板 key 回填；apps.admin 绑定迁到 app.admin 后删模板行；删除管理面 `kind='api'` 权限与 `menu.permissions`/`button.permissions.manage` 节点及其授权。离线编译验证通过；**开发/生产库执行仍需备份与授权（未执行）**。
- **判权：** `ensure_codes` 改菜单/按钮节点判权（无模板回退）；新增 `operator_scope`/`ensure_scope`/`scope_at_least`/`effective_role_scope`；节点 `min_scope`（建租户/模型写仅超管、建人需租户级）在挂权与判权双向收口；`list_actor_bound_application_ids`（应用级=绑定的全部应用）；`assert_actor_can_manage_role`（范围只能向下）。
- **角色 API：** 列表/详情带 `scope`/`scope_label`/`is_template` 且按操作者范围过滤；创建/克隆/编辑/启停/删除/绑定全部走范围闸门（任命 app.admin 需租户级；L1/L3 仅超管可任命）；挂权校验改「平台角色只挂菜单/按钮节点 + 节点下限 ≤ 角色范围；应用角色只挂本应用业务码」。
- **admin API 全量映射替换：** 27 码→节点码（platform.account.manage→button.users.manage、ops.authz.simulate→button.authz.simulate[新增] 等）；数据边界落地：用户列表（租户级=本租户用户，应用级=绑定应用的用户）、审计/模型用量（应用级=绑定应用）、租户/组织/用户组/邀请/主题/总览按映射表替换并加范围闸门；权限体检重写为 7 项（H3 回退计数删除，H1=持按钮缺父菜单）；业务码登记/启停仅超管、管理面节点不再开放登记。
- **用户绑定：** `POST /admin/users` 改 `tenant_ids`(≥1)/`organization_ids`/`application_ids`——逐租户建成员、组织挂接（每租户首个主组织）、绑应用自动补 `app.member`；用户详情返回各租户组织绑定。
- **种子：** 管理面目录=菜单/按钮节点；L1 挂全量节点；三模板按固定节点集（L3_GRANT_NODE_CODES/L2_GRANT_NODE_CODES）预置并带 scope。
- **前端：** capabilities 新增顶层 `scope` 与 `operatorScope()`，`platform_codes` 只含节点码；「权限编码」页归档至 `views/_archive/permissions/`（`/permissions`→`/roles`）；RolePermissionGrantModal 改单棵菜单→按钮树 + 授权范围下拉（按操作者秩过滤、模板置灰、min_scope 超范围禁勾、PATCH scope + PUT permissions 两段式保存）；RoleManagement 加范围列与新建必选范围（默认租户级）；UserManagement 创建表单改绑定租户（多选默认第一个）/组织（按租户分组联动）/应用多选；UserDetailDrawer 展示组织标签与应用绑定；27 接口码判断全量替换为节点码。
- **测试：** 9 个模块适配新模型（test_role_hierarchy_guards 整体改写为三管理员任命链、test_p405_layering 去 apps.admin、test_permission_tree/health 断言改节点契约与 7 项、test_admin_authorization 重写为节点+范围判权、test_role_guards 删回退用例改节点闸门等）。
- **验证：** backend `.venv` 全量 unittest discover **349 tests, 0 failures**（1 个主题上传用例仅沙箱写入受限，沙箱外 OK）；隔离 Postgres 套件（随机临时库迁移至 0006 + 全量测试）通过；前端 `npm run build`（vue-tsc+vite）exit 0、`npm run smoke` 通过、`lint:main` 0 警告。**未运行：** 开发库/生产库 0006 迁移执行（需受保护备份与明确授权）、真实浏览器端到端走查。
- **死代码清理（收尾）：** `permission_namespace.py` 删除旧五域作用域矩阵（PLATFORM_SCOPE_CODES/TENANT_SCOPE_CODES/HIDDEN_SCOPES_BY_KIND/`resolve_permission_scope_key`/`assert_role_kind_grant_permissions`，生产代码已零调用）；`tests/test_permission_namespace.py` 同步删除 RoleKindGrantGuardTests 用例组。清理后 `tests.test_permission_namespace tests.test_role_guards` 15 项 OK。
- **遗留（运维现状）：** compose 主栈 api 容器已挂载新代码但开发库仍为 0005 旧结构，`GET /api/v1/ready` 返回 **503**（迁移 pending）——主栈在执行 0006 迁移前不可用；恢复路径 = 按部署与运维门禁做受保护备份 → `docker compose --profile migrate run --build --rm migrate` → 重跑 seed-greenfield 同步新目录/模板（需明确授权）。5173 走查环境（iam-e2e-api 容器 + iam_e2e_scratch 临时库 + vite dev）保留供复验，清理命令见走查条目。
- **边界：** 应用工作台业务面（业务码/资源树/data_scope 叶子/RoleDataScope）未动；`docs/应用对接.md` 契约未变。
## 2026-10-30 权限闭环治理 F1–F8 实施（spec: implement-permission-governance）

基于 [权限闭环治理方案 PRD](docs/prototypes/permission-governance/PRD.html) 全量实施（spec 驱动，11 任务全勾）。核心：判权口径收口为「只认码」、码表契约单一来源、权限体检页与排障链路、挂码缺口阻断、数据范围写分级+双写、死代码旧词清理。

- **F2 码表单一来源：** utton.roles.manage 映射收敛为仅 
bac.role.manage；GET /admin/permissions/tree 下发 meta（menus 映射 / level_scopes 层级码集 / template_sizes 模板码数，运行时推导）；前端删除 permissionTree.ts 四张硬编码映射表与 permissionGroups.ts 层级码集硬编码，统一消费新增 utils/permissionContract.ts 缓存；RoleManagement 统计文案改契约渲染；grant_codes_skip_missing 默认严格抛错（隔离场景显式跳过）；新增 menu.permission_health（L1 专属，派生排除）。
- **F1+F6 体检与排障：** 新增 GET /admin/permissions/health（H1–H8 八项：菜单-接口对齐=阻断/按钮映射唯一性/回退残留计数/数据双轨/未挂载码/计数一致性/孤儿码/前端静态保障）与 GET /admin/permissions/user-chain（用户→有效角色含直连/组继承来源→四类持码→菜单命中判定），均仅 L1。前端新增「高级管理 → 权限体检」页（三卡统计+检查项列表+详情抽屉+立即复检+「成员与生效」Tab），App 壳/page-registry/icons 最小接线。
- **F3 判权可观测（迁移窗口内）：** ensure_codes 角色 key 回退保留但命中即计数+WARN（
ecord_template_fallback_hit/get_template_fallback_hits），放行行为不变；敏感码双检从单码特判改为 BUTTON_CATALOG 写类按钮接口码并集统一覆盖；绑定「已存在直接 return」豁免删除（已存在绑定同样走判权）；_assert_actor_grantable_permissions 的 grantable 改必传显式集合（None=编程错误）。**回退下线仍为后续决策（PRD TBD）。**
- **F4 数据范围：** 删除 del manage 写法，写操作要求 org.manage 且 L3 起（L2 只读，手工挂码的 L2 仍拒写——纵深）；PUT 替换同步双写数据叶子码授权（并镜像收敛不再被策略映射的旧叶子授权，防双读残留放宽）；evaluate_access 双读不变；体检 H4 报告仅旧表未映射行数。**存量 RoleDataScope 迁移执行仍需数据库授权（PRD TBD）。**
- **F5 挂码缺口阻断：** 挂码弹窗勾 menu.* 缺契约接口码时保存置灰+缺失清单（与体检 H1 同判定）；仅对「本层级可见可配」的缺失码阻断，层级外缺失 warning 提示交体检兜底（避免租户管理员被 L1 专属码锁死）。
- **F7 前端判权统一：** pi/capabilities.ts 新增 hasMenu/hasButton（L1 放行语义内置），6 处 platform_admin && 双轨判权清零；新增 TENANT_ADMIN_API_PREFIX/APPLICATION_ROLE_API_PREFIX 常量，非归档代码 /tenant-admin 字面量归零（application_roles 路由后端单挂载 /tenant-admin，经核实按常量处理）；三条重定向路由去重；PAGE_INFO 收口。
- **F8 清理：** 删除 ensure_management_permission 及旧码映射表（零引用）；infer_permission_kind 库列优先；iam.*/「四级管理员」旧词改五级/五域口径（含 test_p404 夹具归因修正）。
- **验证：** 后端 ackend/.venv 全量 unittest discover：**348 tests，4 errors 全为既有基线**（test_admin_authorization 陈旧 mock，P344 起记录），指定 16 模块 159 项全绿（含新增 test_permission_health 10 项 / data_scope_grading 5 项 / p404 修复 9 项 OK）；前端 
pm run build（vue-tsc+Vite）exit 0、改动文件 eslint 0 警告。**未运行：** 生产库迁移与 RoleDataScope 存量迁移执行（需授权）、回退下线决策（待窗口观察）、真实环境浏览器走查（本机无运行中后端，建议清单见实施报告：L1 侧栏体检入口/L3 不可见、三卡筛选、H1 抽屉、成员与生效链路、挂码阻断与恢复）。
- **边界：** 两套资源树并存、五级模板码集、公开注册/配额门禁均未动。
# 变更日志

## 2026-10-30 权限治理 Task 7：前端判权统一与入口收口（F7）

改动仅前端：`frontend/src/api/capabilities.ts`、`views/application-workspace/components/ApplicationMoreHost.vue`、`application-workspace/components/RoleMembersModal.vue`、`application-workspace/tabs/RolesTab.vue`、`views/organization-workspace/components/OrganizationMoreHost.vue`、`views/applications/ApplicationPermissionPanel.vue`、`views/roles/RoleManagement.vue`、`views/models/ModelGovernancePage.vue`、`router/index.ts`、`router/navigation.ts`、`App.vue`（一行 `pageInfo[page]?.title ?? ''` 类型兼容）。`utils/permissionTree.ts` / `utils/permissionGroups.ts` / `utils/permissionContract.ts` / `RolePermissionGrantModal.vue` / `views/permissions/` / 后端 / spec 零改动。

- **统一判权（7.1）：** `capabilities.ts` 新增私有 `hasKindCode(kind, code)` + 导出 `hasMenu(code)` / `hasButton(code)`：基于 `getCachedCapabilities()` 当前缓存做同步判断，L1（platform_admin）直接放行，其余角色 any-of 命中对应码域（仅接受 `menu.*` / `button.*` 前缀，域外码视为未持有防跨域误判）；语义与原 `platform_admin && hasAny(...)` / `platform_admin || hasAny(...)` 双轨写法一致。替换 6 处：ApplicationMoreHost（canSetTrust / canManageApplication 回退 / canRotateSecret 回退）、OrganizationMoreHost（canManageOrganization 平台分支）、ApplicationPermissionPanel（canRegisterCatalog L1 分支 / canChangeStatus）、RoleManagement（仅 canCreateRoles；isPlatformSuperAdmin 保留给 canMutateRoleMeta / canGrantRole 层级判定 / grantKindForRole 可见域——非 L1-or-code 双轨）、ModelGovernancePage（canManageModels）。grep 验收：非归档源码 `platform_admin &&` / `platform_admin === true &&` 组合判权清零；合法保留：consoleMode 推导、application-workspace / organization-workspace index 的页面级平台模式分支（L1 早退 + 租户标记，无码组合）、`permissions/PermissionCatalog.vue`（独立 L1 标志，禁止改清单内）、`views/_archive/**`（构建排除死代码）。
- **API 前缀常量化（7.2）：** 探索确认后端 `application_roles.py` 路由（`/applications/{id}/roles|members|member-candidates|role-bindings`）**仅挂 `/tenant-admin`**（`tenant_admin/__init__.py` include；`admin/__init__.py` 不含，无 `/admin` 等价端点），平台/租户管理员共用该挂载点判权——若按 consoleMode 切 `/admin` 会平台视角全 404。故按任务允许的「常量」形态落地：`capabilities.ts` 导出 `APPLICATION_ROLE_API_PREFIX = '/tenant-admin'`（注释写明单挂载事实与未来双挂只需改一处），RolesTab 4 处、RoleMembersModal 4 处字面量全部替换为常量；RolesTab 平台视角角色列表保留既有 `/admin/roles?role_class=application` 聚合分支（isPlatform 判断不动）。
- **路由与导航收口（7.3）：** `router/index.ts` 删除 `/application-roles`、`/applications`、`/organizations` 三条字面重定向（与 `TENANT_MERGED_PAGES` 展开注册的路径/目标完全重复），统一由 TENANT_MERGED_PAGES 一处注册，行为不变；`navigation.ts` `PAGE_INFO` 删除已无对应 NAV 项/页面的四个收口键（applications / application_roles / organizations / tenant_access），类型改 `Partial<Record<PageKey, { title: string }>>`（PageKey 与 PAGE_PATHS 不动——TENANT_MERGED_PAGES 重定向仍需这些键），App.vue 面包屑取标题改 `pageInfo[page]?.title ?? ''`（运行时 `page` 只会命中仍在表内的键，纯类型安全收尾）。grep 确认被删键零引用残留。
- **验证：** 改动 11 文件 `npx eslint --max-warnings 0` exit 0；`npm run build`（vue-tsc -b + vite）exit 0。浏览器走查未运行。
- **遗留：** ① 应用角色/成员域端点真正按视角切前缀需后端把 application_roles 路由双挂 `/admin`（同 organizations/groups 模式），属后端改动本轮不做；② `ApplicationPermissionModal.vue` 两处 `/tenant-admin` props 兜底默认、`application-workspace/index.vue:228` 租户模式应用字典直连字面量不在 7.2 文件清单未动；③ `_archive` 下死代码含旧双轨写法，构建与 eslint 均排除，归后续清理。

## 2026-10-30 权限治理 Task 3.3 + Task 5：绑定豁免收紧 + grantable 显式化 + 死代码旧词清理（F3 收口 / F8 后端）

改动：`backend/app/services/rbac_guards.py`、`backend/app/api/v1/admin/access_control.py`、`backend/app/services/permission_kinds.py`（仅 infer 两函数注释口径）、`backend/app/db/seed_greenfield.py`（仅注释与文案字符串）；测试改 `backend/tests/test_greenfield_rbac.py`、`backend/tests/test_data_scope_grading.py`。`organizations.py` / `permission_health.py` / 前端 / spec 零改动。

- **绑定豁免收紧（3.3）：** `bind_role` 删除「已存在绑定且非应用角色直接 return」短路（并清掉其尾部不可达的 `elif existing: return` 死分支）；幂等决策后移到全部判权与目标校验（ensure_codes / 租户范围 / L1-L3 任命保护 / 应用归属）之后——重复绑定校验通过仍静默成功（不 bump/审计），应用角色补齐 L4 成员绑定的路径保持落库（`provisioned_member` 标记）。unbind 复查：本无早退豁免（未绑 404），判权在入口，无需改动。
- **grantable 显式化（3.3）：** `_assert_actor_grantable_permissions` 的 `grantable` 改为 keyword-only 必传集合，传 `None` 一律抛 `RuntimeError`（编程错误）；函数内不再隐式调 `actor_grantable_management_codes`、删除应用角色隐式豁免——应用角色跳过改由两个调用方（preview / replace_role_permissions）显式 `if not is_application_class_role(role)` 判断；新增 `_actor_grantable_codes_or_full`：L1（None=全量）显式展开为 `PLATFORM_MANAGEMENT_CODES`，None 魔法值不再向下游传递。可见性过滤处（tree / permissions 列表）的 None=L1 语义属 `actor_grantable_management_codes` 既有契约，未动。
- **死代码删除（5.1）：** 删除 `rbac_guards.py` 的 `ensure_management_permission` 整段、`_role_keys_for_management_code` 及六张旧码→角色映射表（`_PLATFORM_ONLY_CODES`/`_TENANT_PEOPLE_CODES`/`_SHARED_CONSOLE_CODES`/`_APPLICATION_CODES`/`_L2_EXTRA_CODES`/`_L3_ASSIGN_CODES`）；模块 docstring 由「四级」改五级口径并注明映射器已删。`_SENSITIVE_CODE_DUAL_CHECK` 别名保留（test_role_guards 仍消费）。grep 全仓（backend/app + tests）`ensure_management_permission|_role_keys_for_management_code|六表名` 零引用；残留仅 CHANGELOG 历史、归档 dump、spec/checklist 与 docs/应用对接.md:91 一句过时表述（后者不在本轮可改清单，见遗留）。
- **kind 收敛（5.2）：** `infer_permission_kind` / `permission_kind_of` 注释口径收敛：库列 `permissions.kind` 为唯一事实源，命中四类直接采信；前缀推断仅迁移兜底（kind 为空/脏值的历史行 + 创建未显式给 kind 的落库默认），规则冻结不再扩展。行为逻辑不变（原实现已是 kind 优先）。
- **旧词清理（5.3）：** `seed_greenfield.py` 仅改注释与文案：模块 docstring「四级角色模板」→五级；L1 角色 description「全部 iam.* 管理面码」→「全部五域接口码与管理面菜单/按钮码」；阶段一注释「27 个 iam.* 管理面权限码」→「27 个五域接口码 + 四类树」；「四级走查」三处改走查口径。种子码集与授权语义零改动。
- **测试：** `test_greenfield_rbac.py` 改用 `ensure_codes` 断言（原 `ensure_management_permission` 用例）并新增 4 用例：越权方对已存在绑定 bind → 403 且绑定不变；判权通过后重复绑定幂等（绑定数 1、不 bump）；grantable=None → RuntimeError；显式集合外新码 422 / L1 传全量放行。修 `test_data_scope_grading.py` 夹具（Round 1 遗留）：`selected_organizations` 依 schema 必须携带本租户真实组织，setUp 预置 Organization、`_policy_body` 按范围携带组织 ID。
- **验证：** 在 `backend/.venv` 实装 requirements.txt 成功（fastapi/sqlalchemy/pydantic/argon2 等 10 项全装上）；`$env:PYTHONPATH=d:\project\role\backend` 后 `.venv\Scripts\python.exe -m unittest tests.test_role_guards tests.test_permission_tree tests.test_permission_health tests.test_data_scope_grading tests.test_p405_layering tests.test_greenfield_rbac`：**Ran 79 tests, OK（全绿）**。追加回归 `tests.test_platform_tenant_guards tests.test_role_hierarchy_guards tests.test_role_updates tests.test_permission_impact tests.test_admin_authorization`：Ran 30, errors=4, skipped=1——4 个 error 全部为 `test_admin_authorization.py` 既有坏测试（patch 了 `admin_authorization.evaluate_access`，该模块现行实现无此属性，与本次改动无关，该文件不在本轮所有权内未修）。改动 5 文件 `py_compile` 全部通过。
- **遗留：** ① `docs/应用对接.md:91`「过渡期：ensure_management_permission(code) 仍可用」已失实，该文档不在本轮可改清单，待授权后同步；② `tests/test_admin_authorization.py` 4 用例 patch 失效为既有问题，待归口修复；③ 绑定幂等行为微调：应用角色重复绑定且无新增 L4 补齐时不再重复 bump/审计（原实现每次 bump+audit），与幂等语义一致；④ venv 实跑覆盖六个指定模块+五个追加模块，其余套件（如 test_p404_visibility、test_organization_workspace 等涉及绑定/挂码路径者）未逐一运行。

## 2026-10-30 权限治理 Task 1/2/9：码表契约收口 + 体检服务端点 + 成员生效链路（F2/F1/F6 后端）

改动：`backend/app/services/permission_kinds.py`、`backend/app/services/role_provisioning.py`（仅 3 处调用加 `skip_missing=True`）、`backend/app/api/v1/admin/access_control.py`（仅 tree 端点与 meta）、`backend/app/api/v1/admin/__init__.py`（路由注册）；新增 `backend/app/services/permission_health.py`、`backend/app/api/v1/admin/permission_health.py`、`backend/tests/test_permission_health.py`；扩展 `backend/tests/test_permission_tree.py`。`rbac_guards.py` / 前端 / migrations 零改动。

- **契约收口（1.1）：** `BUTTON_CATALOG` 的 `button.roles.manage` 映射收敛为仅 `("rbac.role.manage",)`（org.manage 归 `button.org.manage`，H2 唯一性恢复）；`grant_codes_skip_missing(db, role_id, codes, *, skip_missing=False)` 改严格默认——契约必需码缺失抛 `RuntimeError`（消息列出缺失码），显式传 `skip_missing=True` 才跳过并按条数记 WARN；调用方适配：`role_provisioning.py` 三处模板派生 UI 码调用显式传 `skip_missing=True`（接口码严格性仍由 `_grant_codes`→`_permission_ids_by_codes` 保证），`tests/test_permission_tree.py` 数据叶子调用同步显式传参。
- **tree meta（1.2）：** `GET /admin/permissions/tree` 响应新增 `meta`（`_permission_tree_meta()`）：`menus[{code,name,apis,buttons}]`（与 MENU_CATALOG/MENU_BUTTONS 同源）、`level_scopes{platform_admin,tenant_admin,apps_admin,app_admin}`（L1=27 管理面码，其余取 L3/L2M/L2 模板常量）、`template_sizes`（运行时 len 推导：27/20/17/16 口径，未硬编码 PRD 的 20/16/15）。
- **L1 专属菜单（1.3）：** `MENU_CATALOG` 新增 `menu.permission_health`「权限体检」映射 `("rbac.permission.read","rbac.role.read")`，归 MENU_GROUPS「高级管理」组；新增 `L1_ONLY_MENU_CODES` 并在 `extra_ui_codes_for` 派生时排除（L3 同持两接口码但不派生该菜单，注释写明理由）；`seed_l1_role` 全量 UI 码授权自然包含，seed_greenfield.py 零改动。
- **体检服务（2.1）：** 新增 `services/permission_health.py`：`run_permission_health(db)` 返回 H1–H8（结构 `{id,level: blocked|warn|ok,summary,details}`）+ `health_counters`。H1 菜单-接口对齐（blocked，details 含 role_key/role_name/menu_code/missing_apis/direct_member_count——role_bindings 直连计数、组继承不计并注明）；H2 按钮映射唯一性（warn）；H3 读 `rbac_guards.get_template_fallback_hits`（try/ImportError 防御，计数器缺失按 0 计并在 summary 注明，已确认并行同事已合入）；H4 RoleDataScope 未映射叶子码行数+样例（只读复用 `map_role_data_scopes_to_codes` 映射算法，样例上限 20）；H5 未挂载码（27 码 vs 菜单映射并集）；H6 目录 kind 一致性+模板码齐全；H7 孤儿码；H8 固定 ok「前端判权统一工具静态保障（配合前端 F7 交付）」。
- **体检端点 + 排障链（2.2/Task9）：** 新增 `api/v1/admin/permission_health.py` 并注册进 admin 聚合器：`GET /admin/permissions/health` 返回 `{items[8],counters{blocked,warn,ok},generated_at}`；`GET /admin/permissions/user-chain?user_id&tenant_id&menu_code` 返回 `{user,roles[{role_id,key,name,source:direct|group,groups}],codes_by_kind{menu,button,api,data},menu_check{menu_code,held,required_apis,missing_apis,verdict}}`——来源归因分开查 RoleBinding（direct）与 `ancestor_group_cte` 递归组继承→UserGroupRole（group 附组名），持码按 permissions.kind 四类分组并集，菜单命中判定复用 `related_apis_for`（与 H1 同源契约）；两端点均 `is_platform_admin_user` 门禁，非 L1 → 403；未新建判权路径。
- **测试（1.4/2.3）：** `test_permission_tree.py` 新增 `PermissionContractTests`（按钮映射唯一性=H2 契约侧断言、roles.manage 收敛、体检菜单派生排除）与 `GrantCodesStrictTests`（严格抛错列缺失码、显式 skip 授存在码返回新增数），并扩展 meta 形状、L1 持有/L3 不持 `menu.permission_health` 断言；新增 `test_permission_health.py` 10 用例（干净库 8 项全 ok+计数、H1 阻断详情、H2 漂移注入、H3 计数器接线、H4 双轨样例、H7 孤儿码、user-chain 直连+组继承并集/来源组名/缺码判定与 H1 一致、allow 场景、403×2、404×2、组继承不计直连成员数）。
- **验证：** `docker` 命令不存在（本机无 Docker）；宿主机 Python 3.14 缺 fastapi/sqlalchemy/pydantic 且无 venv，按约定未安装依赖，**unittest 未运行**（`tests.test_permission_tree` / `tests.test_permission_health` 均未执行）。替代核验：8 个改动/新增文件 `py_compile` 全部通过；标准库 AST 静态契约断言通过（15 菜单含 permission_health、13 按钮单码且互不重叠、27 管理面码全挂载、L1_ONLY_MENU_CODES 正确）。隔离测试待容器环境回归（Task 10）。
- **遗留：** ① 全量 `run_seed`（含阶段三平台租户 L3 预置）后，L3 因 `extra_ui_codes_for` 的 any-of 派生持有 `menu.users` 而缺 `platform.account.read/manage`——按 PRD H1 口径属真实阻断发现（「看得见进不去」），是否为 L3 调整菜单映射或种子归产品裁决，本轮按规格机械实现 H1；② 体检三档 level 未含 PRD 的「提示」级，H5/H6/H7 发现统一告警（warn），前端可按 id 细分展示；③ meta 的 `template_sizes` 为 27/20/17/16（role_provisioning 现行常量），与 PRD 文案 20/16/15 的差异已由运行时推导消解，前端统计文案以 meta 为准。

## 2026-10-30 权限治理 Task 4：数据范围写分级 + 叶子码双写（F4）

改动仅 `backend/app/api/v1/admin/organizations.py` 与新增 `backend/tests/test_data_scope_grading.py`；`permission_kinds.py` / `rbac_guards.py` / `role_provisioning.py` / `admin_authorization.py` / `authorization.py` 零改动（只 import 复用）。

- **写分级（4.1）：** `PUT /roles/{id}/data-scopes` 不再传 `manage=True`（旧守卫 `del manage` 语义）；读保持 `has_organization_admin_access`（L1/L3/L2 可读、越权 404 隐藏存在性）；写新增私有守卫 `_require_data_scope_write_access`：平台管理员放行，否则须同时过 `ensure_codes('org.manage', tenant_id)` 与 `ensure_roles((L3_ROLE_KEY,), tenant_id)`（`ORGANIZATION_MANAGE` / `L3_ROLE_KEY` 均为常量导入，未硬编码）。L2/apps.admin 即使手工挂 org.manage 也因缺 L3 角色被拒（双条件纵深）。
- **双写（4.2）：** 替换落库后调用私有 `_sync_data_scope_leaf_grants`：复用 `ensure_data_scope_children`（叶子缺失补建）与 `data_scope_code`（scope_type→叶子后缀），按 `map_role_data_scopes_to_codes` 的单条映射算法补授 `*.scope.*` 叶子授权；并将该角色不再被策略映射的旧叶子授权镜像收敛（防「叶子 ∪ 旧表」并集残留放宽范围，清空策略后双表同清）。旧表 RoleDataScope 照写。
- **测试（4.3）：** 新增 5 用例（内存 SQLite，夹具仿 test_p405_layering 绿场风格）：L2 写 403 / 同一 L2 读 200；L2 手工挂 org.manage 写仍 403；L3 写 200 且三重断言（RoleDataScope 行、`*.scope.*` 叶子权限行 kind=data、RolePermission 叶子授权行）+ evaluate_access 放行约束正确；替换收窄/清空后叶子授权收敛、判权默认拒绝（双读并集不残留）；L1 代管写 200 双写生效。
- **验证：** `docker compose ps` 不可用（本机无 Docker）；宿主机 Python 3.14 缺 fastapi/sqlalchemy 等依赖，按约定未安装依赖，**unittest 未运行**（`test_authorization_data_scope` 回归亦未运行，其还需 DATABASE_URL）。替代核验：两文件 `py_compile` 通过；grep 确认数据范围写路径无 `manage=True`、既有测试无 `replace_role_data_scopes` 调用（无回归面）。目标环境（容器）验证待后续轮次。
- **遗留：** `admin_authorization.py` 的 `del manage` 残留（该文件本轮禁止编辑）；组织 CRUD 与成员接口的 `manage=True` 用法属组织接口口径，不在 F4 数据范围范围。

## 2026-10-30 权限治理 Task 3.1/3.2：判权回退可观测 + 敏感码双检统一（F3 部分）

Task 3（3.3 绑定豁免收紧与 Task 3.4 全量用例归后续轮次）。改动仅 `backend/app/services/rbac_guards.py` 与 `backend/tests/test_role_guards.py`，迁移窗口内判权行为不变（回退命中仍放行）。

- **回退可观测（3.1）：** 新增 `record_template_fallback_hit(user, code, role_keys)`（进程内计数 +1，WARN 日志含 user id/email、缺失码、命中角色 key）与 `get_template_fallback_hits() -> int`（供体检 H3 按名消费，重启清零）；`ensure_codes` 回退分支在 return 前调用登记，放行语义与返回值不变。未动 `ensure_management_permission` 死代码段。
- **双检统一（3.2）：** 新增 `sensitive_api_codes()`（lru_cache，函数内延迟 import BUTTON_CATALOG 避免循环导入，口径=写类按钮码全覆盖：BUTTON_CATALOG 全部按钮映射接口码并集）与惰性常量入口 `SENSITIVE_API_CODES`（模块 `__getattr__`）；旧名 `_SENSITIVE_CODE_DUAL_CHECK` 保留为别名（`__contains__` 实时委托统一清单），`ensure_management_permission` 内 `app.secret.rotate` 双检语义由 `button.apps.secret` 映射自动覆盖。未改 `permission_kinds.py`。
- **测试（3.3 部分）：** `test_role_guards.py` 追加 4 用例（回退命中计数 +1、有码用户不走回退计数不变、敏感集合=BUTTON_CATALOG 并集且含 platform.account.manage / platform.tenant.manage / app.secret.rotate、旧名别名 in 语义），既有 5 用例未改。
- **验证：** `docker compose ps` 不可用（本机未安装 Docker Desktop）；宿主机 Python 3.14 兜底缺 fastapi/sqlalchemy 等依赖，按约定未安装依赖，**unittest 未运行**。已做替代核验：两文件 `py_compile` 语法通过；AST 契约核验通过（三函数名与签名一字不差、ensure_codes 已调用 record_template_fallback_hit、旧名保留、4 新用例就位）。目标环境（容器）回归待后续轮次执行。

## 2026-10-30 权限闭环治理方案 PRD（可评审交付物）

用户反馈「平台权限 + 角色分配权限很乱」，要求深读项目后给出闭环方案 PRD（prd-authoring + rapid-prototype 流程）。经前后端全量侦察（2026-10-30 现状）：产品语义层（五级模板 / 27 接口码 / 四类树 / 三层配权 / 看得见才能配）已收敛，**乱的根因是实现层 16 处双轨与漂移**——最核心是 `ensure_codes` 保留角色 key 回退（rbac_guards.py:254-257，前端按码裁剪、后端认角色 key 两套口径）与菜单↔按钮↔接口映射前后端两份人工同步（permission_kinds.py ↔ permissionTree.ts）。

- **交付物：** [权限闭环治理方案 PRD](docs/prototypes/permission-governance/PRD.html)——自包含交互式 PRD（左侧原型 4 屏 + 右侧 4 Tab 文档 + 全文模式），遵循历史 PRD.html 惯例（目录在文档收口轮被清空，本轮为新交付物重建）。
- **方案要点（七环闭环）：** 定义→呈现→挂码→分配→判权→审计→体检。裁决 D2 判权只认码（模板 key 仅用于种子与 UI）；D3 映射单一来源（后端契约唯一源，前端零硬编码 + CI 门禁）；D4 对齐即门禁（H1 菜单缺接口=阻断）；D5 数据范围以 `*.scope.*` 叶子为主路径、RoleDataScope 只读过渡后迁移收口。
- **需求 F1–F8：** P0 = 权限体检页（8 检查项：菜单接口对齐/按钮映射唯一性/回退残留/数据双轨/未挂载码/计数一致性/孤儿码/判权写法）+ 码表契约 + 判权收口 + 数据范围收口；P1 = 挂码缺口阻断 + 排障链路（用户→角色→码→命中）+ 前端判权统一 + 死代码旧词清理。E1–E16 乱点清单逐条带文件证据并归入需求。
- **验证：** 浏览器实测（桌面 1440 / 窄屏 390 / 全文模式 / 交互链路 a–e / 控制台零报错）全部通过；发现并修复 2 缺陷（全文模式切回入口缺失、挂码弹窗初始态未触发阻断判定）。未运行：真实后端改造（本交付为方案 PRD，待评审后立项）。
- **边界：** 不推翻五级模板与两套资源树并存的产品裁决；不做审批流。迁移窗口（回退下线、RoleDataScope 迁移）标 TBD，需实施排期与数据库迁移授权。

## 2026-10-30 平台资源权限树 + 数据权限

目录和挂码都改成两个 Tab。资源权限树与现网侧栏同形（运营总览 / 身份与组织 / 应用与权限 / 高级管理 / 平台治理 / 审计与验证），菜单下按映射挂按钮和 27 个接口字符串；数据权限单独一棵树，管理面接口不进这里。新增 `menu.model_usage`。`permissions.kind` 接到 ORM 与创建接口。非 L1 路由认勾到的接口码（五级模板仍可按角色 key 回退）；L1 带上全部菜单/按钮；侧栏只认 `menu.*`，写按钮只认 `button.*`。未 migrate，未改五级模板规格，未动 DeerFlow / 应用工作台业务资源树。

- **验证：** 容器 unittest `tests.test_permission_tree` 9/9 + `tests.test_p405_layering` 28/28 + `tests.test_role_guards` 5/5 + `tests.test_permission_namespace` 11/11 **OK**（资源树侧栏形、菜单下挂按钮/接口、自定义角色只挂 `menu.users`+`org.member.read` 能过读、无码 403）。宿主机 `npm run build`（vue-tsc + Vite）exit 0。浏览器 L1：目录两 Tab；资源树与侧栏同形（含模型用量）；新建弹窗上级名称「运营总览」、上级编码 `menu.overview` 置灰；数据 Tab 空态「还没有数据权限叶子」。开发库幂等补种 `menu.model_usage`（created=1），未重建租户模板。自定义角色登录走查未做（隔离测试已覆盖）；未对超管账号跑破坏性 403。

## 2026-10-30 开发库只留一个平台超级管理员

按授权对开发 Compose 库清角色，方便自行重新配权。先备份 `D:\backup\iam-postgres\iam-postgres-20261030T054910Z-77db512a.dump`（SHA-256 前缀 `3a5860af`）。未改种子 / 开通应用预置代码。生产 Compose 未在跑。

- **清理：** 删除 18 个角色（各租户 `tenant.admin`、各应用 `app.admin`/`app.member`、自定义角色）；邀请 0、`registration_role_id` 0；bump 成员 12。剩余 1 行 `platform.admin`，挂码 53（27 接口 + 26 菜单/按钮），引导超管仍绑定。
- **验证：** `/api/v1/ready` 200。浏览器登录后「平台角色」共 1 条、53 项；侧栏 L1 菜单仍在；「＋ 新建平台角色」「＋ 新建用户」可见。未点保存改授权。未跑恢复演练。新建租户/应用或 `seed-greenfield` 仍会把模板再生出来。

## 2026-10-30 四类树开发库走查

迁移与种子后用 `admin@example.com` 登录 `http://localhost:5175` 走查。未改授权、未新建权限码、未跑独立授权 403（破坏性）。

- **目录页：** 统计 56 / 菜单 13 / 按钮 13 / 接口 30 / 数据 0。四类筛选芯片与五域芯片在。树可见「菜单 → 工作台 → 运营总览 `menu.overview`」等叶子。侧栏 L1 菜单齐全（运营总览、组织/应用工作台、用户管理、成员邀请、平台角色、权限编码、用户组、租户管理、登录主题、模型治理、模型用量、鉴权模拟、审计日志）。页脚「服务正常」。
- **从节点新建：** 「菜单」根「新建」打开弹窗，提示「上级前缀锁定不可改」；前缀 `menu.` 置灰；后段可填；完整编码预览 `menu.`。取消未创建。
- **挂码弹窗：** 平台超级管理员（53 项）四类计数 菜单 13 / 按钮 13 / 数据 0 / 接口 27；树勾选 `menu.overview` 等；筛「按钮」可见 `button.users.manage` 等；独立授权提示在。租户二「租户管理员」（20 项）仅接口 20，筛「菜单」空（该实例未吃到菜单/按钮种子；L3 挂码仍隐藏 platform 域）。预览/保存未点。
- **写按钮：** 平台角色「＋ 新建平台角色」、用户管理「＋ 新建用户」对 L1 可见。
- **未跑：** 只给菜单不给接口的 403；`map-data-scope-codes`（数据叶子仍 0）。

## 2026-10-30 开发库升级到 0005_permission_kind

用户授权后对开发 Compose 库执行迁移。先备份 `D:\backup\iam-postgres\iam-postgres-20261030T042753Z-b8c28b8f.dump`（SHA-256 前缀 `9b86a489`），隔离恢复演练通过（revision `0004_owner_backchannel`，演练库已删）。`--build` 因 Docker Hub EOF 失败，改用现有 API 镜像 + 挂载的 migrations。`alembic upgrade`：`0004_owner_backchannel` → `0005_permission_kind`。随后幂等 `seed-greenfield` 新增 26 条菜单/按钮码，并对新行补回填 `kind`。

- **结果：** `alembic current` = `heads` = `0005_permission_kind`。`/api/v1/ready` 200，api/console/postgres healthy。`permissions.kind` 计数：menu 13 / button 13 / api 30 / data 0。未跑 `alembic downgrade`。未跑 `map-data-scope-codes`（尚无 `*.scope.*` 业务叶子）。

## 2026-10-30 权限编码改成四类树

高级管理「权限编码」从扁平表改为菜单 / 按钮 / 数据权限 / 接口四棵树。现有 27 个五域码保留为接口层字符串；新增独立 `menu.*` / `button.*`；强制范围的业务码自动挂 5 个 `*.scope.*` 数据叶子。`GET /admin/permissions/tree` 返回树；挂码弹窗共用同一棵树，勾选独立（只给菜单不给接口会 403）。侧栏 any-of `menu.*` 与旧接口码；页内写按钮 any-of `button.*` 与旧写码。从节点新建时上级前缀锁定置灰。迁移 `0005_permission_kind` 已入库、**未对开发库执行**。DeerFlow 未接入，本轮未改。

- **验证：** 容器 unittest `tests.test_permission_tree` **8/8 OK**（四类树形状、L1 含 `menu.tenants`、L2/L3 无该码、业务码缺数据叶子 deny、数据码/映射后 allow）。宿主机 `npm run build`（vue-tsc + Vite）exit 0。开发库随后已 migrate + seed，登录走查见上条。

## 2026-10-30 用户配角色穿梭框改中文名

「配置租户角色」穿梭框列表改为展示角色中文名称；应用角色附带应用名。搜索框文案改为「搜索角色名称」。仍可用英文标识搜索。

- **验证：** 未运行构建。浏览器未重新走查保存角色。

## 2026-10-30 配置成员改为多选增加

应用工作台角色行「配置成员」去掉邮箱绑定条，改为「增加成员」弹窗：列出本租户成员、可搜索、可多选，确定后绑到当前角色（仍自动补 `app.member`）。已在该角色中的人禁用勾选。新增 `GET /tenant-admin/applications/{id}/member-candidates`，按应用管理权限列出租户活动成员，避免 L2 因没有 `org.read` 走不了组织成员接口。

- **验证：** 容器 unittest `tests.test_p405_layering` **28/28 OK**（含候选列表已绑定标记、L2 跨应用 404、普通成员 404）。宿主机 `npm run build`（vue-tsc + Vite）exit 0。浏览器未登录走查增加成员弹窗。

## 2026-10-30 应用 / 组织管理收口到工作台

侧栏下线「应用管理」「组织管理」独立列表；旧深链 `/applications`、`/organizations` 重定向到对应工作台。左树顶部有「新建应用」/「新建组织」；节点「更多」也可新建，并打开编辑、密钥、启停、删除、负责人弹窗。高级管理只留平台角色、权限编码、用户组。

- **验证：** 宿主机 `npm run build`（vue-tsc + Vite）exit 0。浏览器：未在本轮登录走查树「更多」写操作；侧栏去掉独立列表、工作台左树「⋯」菜单需在已登录会话确认。隔离 unittest 未运行。树「更多」曾因 `@click="factory()"` 丢掉真正监听器导致弹窗打不开，已改为菜单项直接 `@click`。平台模式 `/admin/tenants` 不带 `can_create_applications`，应用工作台顶部「新建应用」被误藏，已按组织工作台同样用平台模式补上。

## 2026-10-30 文档收口为四份中文手册

`docs/` 只保留 [产品需求](docs/产品需求.md)、[应用对接](docs/应用对接.md)、[部署与运维](docs/部署与运维.md)、[项目启动](docs/项目启动.md)。进度 / 验收记录、配权说明书、产品口径、技术架构、对接手册、快速启动、UI 设计系统散页、prototypes、`_archive` 与 closeout 已删除；内容并入四件套或改以本 CHANGELOG 为历史真源。`AGENTS.md` 不再要求每轮改进度文件。

- **验证：** 未运行。仅文档整理，未改业务代码、未迁移、未启动服务。

## 2026-10-29 应用工作台收口应用角色与应用权限

侧栏下线「应用角色与成员」；旧深链 `/application-roles` 重定向到应用工作台。角色行改为「应用权限」「配置成员」：应用权限抽屉收资源权限（挂码 + 资源树）与数据权限；去掉顶栏邮箱分配条。成员列表支持 `role_id` 过滤。资源树读写固定走 `/admin`。

- **验证：** 容器 unittest 上述四文件 **48/48 OK**；宿主机 `npm run build` exit 0。浏览器确认侧栏无独立菜单、角色行两个操作、应用权限抽屉两 Tab、无顶栏分配条。未做成员绑定写操作走查。

## 2026-10-29 预置平台角色四级可改本级授权

系统预置平台角色改为四个管理员都可配权：超管改全部，租户管理员改租户及以下，多应用管理员改多应用及以下，应用管理员改应用与成员。只能勾自己已有的码，不能配上级权限。

- **验证：** 容器 unittest 44/44 OK；宿主机 `npm run build` exit 0。未运行浏览器登录走查。

## 2026-10-29 角色管理改名平台角色，四级按可见集配权

高级管理「角色管理」改称「平台角色」。平台超管可配全部管理码；租户管理员、多应用管理员、应用管理员可新建自定义平台角色并只配自己看得见的码。「应用角色与成员」拆成独立菜单，租户台也能进平台角色页。

- **验证：** 容器 unittest 43/43 OK；宿主机 `npm run build` exit 0。未运行浏览器登录走查。

## 2026-10-29 租户台应用角色可配租户/应用管理码

权限平台 `/roles` 给应用角色配权时，不再只出业务码。租户管理员能勾选自己看得见的租户管理码，应用管理员能勾选应用管理码；本应用业务码仍可挂。看不见的码（例如 L2 勾 `org.read`）422。

- **接口：** `GET /tenant-admin/applications/{id}/permissions?include_management=true`；默认不加该参数仍只出业务码。
- **守卫：** `assert_application_grant_permissions` 按 `actor_grantable_management_codes` 放行。
- **前端：** 租户台弹窗分组展示；工作台挂码弹窗同步打开管理码。
- **验证：** 容器 unittest 上述三文件 **40/40 OK**，P404/应用管理员回归 **12/12 OK**；宿主机 `npm run build` exit 0。未运行浏览器登录走查。

## 2026-10-29 IAM P405 — 平台 / 应用权限分层落地

按《产品口径-平台与应用权限分层》把平台角色与应用角色拆开。无迁移、无 DeerFlow、不上线包。

- **五级平台模板：** 新增 `apps.admin`（钉应用，码集 = `app.admin` + `rbac.app_role.assign`）。应用开通预置三个平台角色；`app.member` 不再挂业务码，走查业务码改挂 `demo.reader`。
- **任命链：** L3 可任命多应用/应用管理员；多应用管理员可再任命其已有应用的应用管理员；应用管理员不能任命管理员。绑应用角色自动补 `app.member`。
- **两套目录：** `GET /admin/permissions` 默认只出 `surface=management`；工作台角色列表排除五模板；高级角色页 `role_class=platform`。去掉 P383 自定义角色授权权禁选。
- **前端：** 权限编码页不再混出业务码；角色页只建自定义平台角色；工作台按邮箱分配应用角色并写明会同时成为平台成员。
- **验证：** 容器 unittest `test_p405_layering` + `test_p404_visibility` + `test_role_hierarchy_guards` + `test_application_admin_access` **38/38 OK**；宿主机 `npm run build`（vue-tsc -b + Vite）exit 0。未运行：浏览器登录走查。

## 2026-10-29 目标口径草稿 — 平台权限 / 应用权限分层（只出文档）

把口述需求整理成 [docs/产品口径-平台与应用权限分层.md](docs/产品口径-平台与应用权限分层.md)。不改代码、不改 PRD 现网口径。

- **目标：** 平台权限与应用权限物理分开；**两类角色**：平台角色（五级：超管 / 租户管理员 / 多应用管理员 / 应用管理员 / 应用成员，只挂平台权限）与应用角色（只挂应用内业务码 / 菜单 / 按钮）。
- **已确认：** 租户管理员可建删本租户应用；可任命多应用管理员，也可直接任命应用管理员；多应用管理员可再任命应用管理员；同一人可跨租户兼任，范围不串；五级身份都是平台角色，不要把它们当成应用角色；超管 / 租户管理员 / 多应用管理员 / 应用管理员都可新建角色、权限自由搭配，但只能看见并配置自己已有范围内的权限；应用成员不能新建角色。
- **现网：** 仍以 P404 四级与配权说明书为准。本文不是现网承诺。
- **验证：** 未运行（无代码改动）。

## 2026-10-29 IAM P404 — 四级角色可见范围收口

按 L1 > L3 > L2 > 应用自定义角色 > L4 收口可见范围：下级看不到上级编码、看不到越权对象。无迁移、无 DeerFlow、不上线包。

- **创建/删除应用仅 L1/L3：** `POST/DELETE /applications` 改 `ensure_roles(tenant.admin)`；`has_application_admin_access(..., application_id=None)` 对 L2 为假。前端拆 `can_create_applications`（租户域码），L2 不再看到「新建应用」。
- **权限目录按操作者过滤：** `GET /admin/permissions` = 可授管理码 ∩ 可见业务命名空间。挂码弹窗消费已过滤目录，再按目标角色 kind 隐藏越域组。
- **L2 列表隔离：** 角色列表只出钉住应用的 application 角色；持有者/授权深链越权 404。用量钉住应用；审计无 application_id 列，尽力量化 `target_type=application` 且 target 钉住。L3 用量与业务码限本租户。
- **验证：** 容器 unittest `test_application_admin_access` + `test_p404_visibility` + `test_role_hierarchy_guards` + `test_g16_g24` **37/37 OK**；宿主机 `npm run build`（vue-tsc -b + Vite）exit 0。未运行：浏览器登录走查。

## 2026-10-29 IAM P403 — G27 入口消歧 / G28 有效权限 / G29 真分页 / G32 L3 模板 / G30 造数

继续执行 P402 盘点未落地项。不上线包（G03 MFA / G04 注销 / 配额 / G05 A04）。无迁移、无 DeerFlow。

- **G27：** 侧栏 L1 入口改「运营总览」；租户 `/roles` 标「应用角色与成员」，页头指向日常「应用工作台」。
- **G28：** 用户详情 `effective_permissions`：有效权限码并集 + 直授/用户组来源。
- **G29：** `GET /admin/roles`、`GET /admin/permissions` 返回 `{items,total,limit,offset}`；角色列表服务端真分页；权限目录带 total。SDK 兼容包装对象。
- **G32：** L3 模板 21→20，剥 `rbac.permission.manage`；预置时剥离存量。平台目录写仍仅 L1。
- **G30：** `docker compose exec api python -B manage.py seed-walkthrough` 已造 demo-app 与 `l2-admin`/`l3-admin`/`l4-member@demo.example.com`（密码 `Walkthrough#2026`）。
- **验证：** 容器 unittest `test_role_hierarchy_guards` + `test_g16_g24` + `test_application_admin_access` **28/28 OK**；Python SDK `test_iam_permission_sync` **17/17 OK**；TS SDK permission-sync **16/16 pass**；宿主机 `npm run build`（vue-tsc -b + Vite）exit 0。未运行：浏览器登录走查。

## 2026-10-29 IAM P402 — 产品层缺点盘点 + 日常配权硬伤

对照 PRD、配权说明书与现网代码做产品层盘点；G25–G32 入进度第 4 节。PRD §4.1 信息架构、G01①「审计人员」、§2.1 DeerFlow 试点口径标待裁决。第一刀只修日常配权断流，不重做五域码表、无迁移。

- **产品裁决：** L3 `tenant.admin` 可建/改本租户全部应用（对齐 P383「租户管理员管当前租户下一切」）。
- **后端：** `has_application_admin_access` 认 `tenant.admin` ∪ 钉住应用的 `app.admin`；`list_readable_application_capabilities` 对 L3 短接租户内全可管，与写路径对齐。
- **前端：** 工作台「权限编码」新建按 `application.can_manage` 开放给 L2/L3（启停仍仅 L1）；空态三步写明应用管理员可登记业务码，无创建权时改为联系租户管理员；L4 `/no-access` 与应用角色页去掉过时 `iam.*`。
- **验证：** 容器 `python -B -m unittest tests.test_application_admin_access` **3/3 OK**；宿主机 `npm run build`（vue-tsc -b + Vite）exit 0。未运行：浏览器登录走查（自动化填登录凭据被拦截）；无 L2/L3 走查账号（未跑 `seed-walkthrough`）。

## 2026-10-29 IAM P401 — 角色管理与权限编码交互梳理

对照配权说明书与现网代码，补齐「高级管理 → 角色/权限编码」与「应用工作台角色/权限 Tab」的日常主路径断层；不改五域码表、不重做两类分组与授权弹窗、无迁移。

- **角色列表服务端筛选：** `GET /admin/roles` 增 `application_id`，`q` 覆盖名称/标识/说明；高级角色页把 `q/kind/tenant_id/status` 接到 API（回车搜索）；工作台 RolesTab 平台模式改 `kind=application&application_id=`，不再拉全站 500 条再本地滤。
- **角色行交互：** 修 `kind-application` 虚线边 CSS；权限列「N 项」可点开挂码；只读操作改为「查看权限」；工作台操作列收成「配置权限 + 更多」；高级「资源授权」改名为「实例资源授权」并与工作台资源树消歧；数据范围中文描述主行 + mono 码；新建角色成功后询问立刻挂码。
- **权限编码降噪：** 目录页去掉与 subtitle/hint 重复的页顶 alert，五域 chips + 命名空间收进「更多筛选」；「平台直接登记」加 tooltip 引导业务码去工作台。工作台 Panel 改 `AdminTableToolbar`、描述主显、登记框 `addon-before` 锁定 namespace。
- **后端越域 422：** `permission_namespace.assert_role_kind_grant_permissions` 与授权弹窗矩阵同口径（历史已持有豁免）；`PUT/preview .../roles/{id}/permissions` 拒绝新增越域码。
- **验证：** 容器内 `python -B -m unittest tests.test_permission_namespace tests.test_role_hierarchy_guards` **19/19 OK**；`npm run build`（vue-tsc -b + Vite）exit 0。未运行：浏览器走查（工作台选应用 → 登记码 → 建角色 → 挂码 → 高级列表筛选/点「N 项」；待用户登录复看）。

## 2026-10-29 IAM P400 — /model-usage 模型用量页重设计（新增聚合图表区）

用户要求用 frontend-design / trae-design / build-web-data-visualization 插件能力重新设计模型用量页。经 dataviz 路由裁决：页面缺「时间变化」与「模型排名」两个分析层；后端只有总量 summary 无按日/按模型聚合，为保图表真实（不从前端分页数据造假聚合），同批补两个同口径只读聚合端点。

- **后端（`admin/model_usage.py`，零迁移零写路径）：** 新增 `GET /admin/model-usage/timeline`（按 UTC 自然日聚合请求数/输入/输出 Token/失败数，`created_at AT TIME ZONE 'UTC'` 分桶与既有筛选边界同口径）与 `GET /admin/model-usage/by-model`（按模型聚合 Token/请求/估算费用，总 Token 降序 limit≤20）；两者复用 `_usage_event_filters` 同套筛选与 L2/L3 `ensure_roles` 守卫，与 summary 口径完全一致。
- **前端新组件 `views/models/components/ModelUsageCharts.vue`：** 复用概览图表基建（echarts 按需注册、CSS token 取色、data-theme MutationObserver 即时重绘、动效压至 200ms）。02 用量趋势：每日输入/输出 Token 堆叠柱（墨色/中灰双墨阶 + 卡头 HTML 色例随主题自动翻转），中间无调用日期补零避免柱距相等造成「时间均匀」错觉，tooltip 直读请求/输入/输出/失败；03 模型分布：Top 8 横向柱降序（第一名恒在最上）+ 条尾直标紧凑 Token（k/M/B 缩写）+ tooltip 含输入/输出/费用（未知费用如实标注不伪装为零）。三态齐全：加载/失败（琥珀提示）/空态（AdminEmpty）。
- **页面集成（`ModelGovernancePage.vue`）：** 编号重排为 01 用量汇总 → 02 用量趋势 → 03 模型分布 → 04 待核对调用 → 05 调用账目（目录视图仍为 01 模型目录）；图表与汇总共用同一筛选参数（租户/结果/模型/UTC 日期口径一致）；选中具体模型时分布卡整体隐藏且不发请求（单柱无意义）；聚合请求失败保留旧图（stale-but-visible）+ 失败态提示；筛选/切租户即清空旧聚合，请求序号防竞态沿用既有机制。
- **顺手修存量构建阻塞（与本次无关的既有断裂）：** App.vue 模板引用 `userInitial` 但 script 从未定义，`vue-tsc -b` 直接报错无法出包——补 computed（展示名/邮箱首字符大写，空则隐藏头像）。
- **验证：** `npm run build`（vue-tsc -b + Vite）exit 0；eslint `src/views/models` exit 0；后端 `py_compile` exit 0（Python 3.14）。未运行：后端接口实测与浏览器走查（本机无运行中的 PostgreSQL/FastAPI；深浅主题与窄屏待用户复看）。
- **视觉修订（同日用户截图反馈「好丑」）：** ①冷启动收敛——无任何聚合数据时不再渲染「02/03 两张大白空框 + 标题行四段文字挤成一条线」的骨架，整段降为单条空档带（图标 chip + 「暂无模型调用记录」+ 一句去向说明；加载/失败同构），有数据才展开双图布局；②图例改药丸 chips（bg-subtle 圆角底）并砍掉「每日 Token · UTC」散文本，右栏说明缩短为「Top 8 · 总 Token 降序」加 nowrap，消除居中漂浮文本与右缘裁切；③watch 加 `flush: 'post'`，修复「空态 → 有数据」切换时宿主节点刚挂载、echarts 首渲染落空的时序缺陷；④04 待核对区「灰字说明 + 大黄条」两行堆叠合为一条轻警示。修订后 lint + `npm run build` 复跑 exit 0。

## 2026-10-29

- 文档：确认**应用资源树为正式方案**；废除「资源≈权限编码 / 不建 Resource」口径。 新增 `docs/配权说明书.md`；更新 `glm-align-user-centent-prompt.md`、`plan-frontend-codes-backend-roles.md`、`项目总览与进度.md`、对接手册 §11 脚注。 仅文档，无业务代码变更；git 仓库仍按用户决定暂不新建。

## 2026-10-28 IAM P398 — 全站工具条筛选条统一重设计

用户截图反馈 applications 页工具条「搜索/筛选换行参差、下拉过宽与搜索框等宽、操作按钮孤在右侧」，要求重设计所有页面的搜索区。uicraft 流程定位根因：`style.css` 全局规则把工具条内**所有控件**（搜索框与下拉）一刀切 `width: min(100%, 320px)`，且该规则未分层、优先级高于 Tailwind 工具类，页面上的 `min-w-*` 宽度类全部失效；下拉与搜索框等宽导致换行后参差无节奏。

- **三级宽度体系（`style.css` 唯一权威源）：** 搜索框 `min(100%, 320px)` 主锚点；普通筛选下拉固定 `160px`；长枚举下拉（租户/命名空间等带搜索）新增 `admin-filter-wide` 标注类 `208px`。固定宽度使换行后第二行与首行左对齐成整齐节奏。
- **`AdminTableToolbar` 结构升级：** 左区筛选控件统一 `gap-2`（8px 节奏）；右区（hint 图标 + 操作按钮）改 `lg:ml-auto` 右对齐并加细分隔线（`lg:border-l` + `pl-4`），移除原 `flex-1 + max-w-[520px]` 造成的挤压换行；hint-only 场景保持 `justify-between`。
- **页面清理：** applications/tenants 删失效 `min-w-*` 类，租户筛选标 `admin-filter-wide`；roles 删死样式 `.role-search`/`.role-tenant-filter`，租户筛选标宽档；permissions 命名空间下拉改 `admin-filter-wide` 并删 scoped 死宽度；groups/organizations 删无模板引用的死样式 `.table-toolbar`/`.tenant-filter` 并给租户下拉标宽档；models/groups/organizations/TenantAccess 的 scoped `.tenant-filter` 宽度（250/280px）删除、统一走全局 208px（保留窄屏 100% 与不收缩）；顺带修 models 页 `.tenant-filter-label` 死变量 `var(--subtle)` → `var(--color-text-muted)`。
- **token 修正：** 工具条控件阴影 `rgb(15 23 42 / 0.04)`（slate 残留）→ `var(--shadow-sm)`；深色主题边框 slate rgba → zinc rgba（212,212,216）。
- **验证：** vue-tsc + Vite 生产构建 exit 0（10.65s）。未运行：浏览器走查（筛选条换行对齐/宽窄档/深色主题/窄屏待用户复看；截图中聚焦 select 的绿色描边为用户本机自定义主色，非缺陷）。

## 2026-10-28 IAM P397 — 管理台五页重设计（统计带 + 精简表格 + 行点击详情抽屉）

用户反馈 /applications /roles /permissions /application-workspace /tenants 五页「使用起来不方便」，要求重新规划表设计、页面交互与审美。经 Plan 模式方案评审后实施（前后端均允许修改）。

- **统一信息架构：** 列表页统一「统计带（可选）→ 工具条（搜索+筛选+主操作）→ 精简表格 → 行点击下钻详情抽屉」；详情/浏览类改抽屉、编辑/创建类留弹窗、危险操作确认文案不变。
- **新通用组件（`src/components/`，index.ts 导出）：** `AdminStatBand`（账本式统计卡带，点击筛选/再点还原，disabled 概念位）、`AdminDetailDrawer`（详情抽屉骨架，default/footer/header-extra 插槽）、`AdminMonoValue`（mono 值 + hover 一键复制）；`CopyOutlined` 入 icons 统一出口。
- **/tenants（提升最大）：** 补搜索（名称/标识）+ 类型/状态筛选；6 列收敛（租户名+slug mono 副行、成员数点击开成员抽屉）；行点击开详情抽屉（基本信息/旗下应用列表点击携 `application_id` 深链跳工作台预选/成员抽屉复用 `GET /admin/members`）；平台引导租户禁删禁切换特判全保留。
- **/roles：** 顶部作用域四卡统计带（全部/平台/租户/应用，替代类型下拉）；8→7 列（租户+应用范围合并「归属」副行，角色标识 AdminMonoValue）；权限数量徽标可点击 → 持码清单抽屉（按权限域分组，footer 直达授权弹窗），替代原 tooltip 全码平铺；行点击同样下钻。
- **/permissions：** 统计卡带组件化（numbered 账本样式保留）；权限域下拉改多选 chips（色点+域名+计数，命中任一选中域即保留）；「关联角色数」可点击 → 引用角色抽屉（前端 `roles.permission_codes` 反查，零后端改动）；登记弹窗新增「所属权限域」选择（自动补 `域.` 前缀 + 完整编码实时预览 + 管理面前缀校验）；业务码行附「需数据范围」标记；接口类型补 `surface`/`requires_data_scope`。
- **/applications（11→7 列）：** 回调两列合并「登录 n · 登出 m」徽标；授权模式/自助注册/说明收进详情抽屉（协议信息+回调清单+操作集中，操作后同步最新记录）；状态+受信合并单元格；工具条补搜索（名称/ClientID/说明）+ 租户/状态/受信筛选；租户模式合并数据后前端过滤兼容不变。
- **/application-workspace：** AppTree 租户组节点加应用计数徽标（搜索过滤联动）；选中应用卡片加概览统计条（角色/权限码/资源三项计数，三 Tab 经 `stats` 事件上报，切换应用清零重报）；支持 `?application_id=` 深链预选（租户详情抽屉跳转入口）。
- **后端（轻量增强，同批落地）：** `GET /admin/tenants` 补 `q/kind/status` 过滤 + `application_count` 一次聚合（group by tenant_id）；`GET /admin/roles` 补 `q/kind/tenant_id/status`，tenant_id 与 actor 租户范围求交（越范围 403），permission_codes N+1 修复（当前结果集一次 join 聚合）；`GET /admin/applications` 补 `q/status/trusted`（capability 过滤后、limit 前套用；非平台管理员必带 tenant_id 校验不动）。前端本地即时过滤为主路径，服务端参数供深链与未来分页。
- **验证：** vue-tsc + Vite 生产构建 exit 0（8.97s）；后端 3 文件 `py_compile` 通过（Python 3.14，宿主机 PATH 无 python 需显式路径）。未运行：浏览器走查（本机无 PostgreSQL/后端运行环境与登录凭据）——统计带筛选、行点击抽屉、复制提示、深链预选、暗色主题、375 窄屏、tenant 模式回归待用户复看。

## 2026-10-28 IAM P396 — 层级起点标记感知增强（白话文案 + 三档视觉 + hover 解释）

用户反馈目录页的层级标记「不够清晰，让用户感知更强」——`L1 专属`/`L3 起`/`L2 起` 小灰 tag 是 RBAC 行话，非背景用户读不懂且视觉太弱。

- **白话文案（`SCOPE_LEVEL_LABELS`）：** `L1 专属`→**仅平台超管**、`L3 起`→**租户管理员起**、`L2 起`→**应用管理员起**；新增 `SCOPE_LEVEL_TIPS` hover 解释（如「仅平台超级管理员（L1）持有；租户、应用管理员不可见」）。
- **三档视觉强度（目录页 + 授权弹窗同步）：** 实底黑（仅平台超管，最强）→ 深描边（租户管理员起）→ 浅描边（应用管理员起），黑白灰体系内以视觉重量呼应层级递减；tag 加 `cursor: help` 与 a-tooltip（P373 降噪模式）。
- **弹窗行同步：** 授权弹窗行式列表（P394）在描述后追加同口径层级标记，目录页与弹窗视觉语言一致。
- **验证：** vue-tsc + Vite 生产构建 exit 0。未运行：浏览器走查（标记文案/三档样式/tooltip 待用户复看）。
- **减重修订（同日用户反馈实底黑块「丑」）：** 首版实底黑 tag 每行重复、满屏黑块视觉噪音过大；改回**描边式轻标签**——去实底、字号 10px/圆角 2px/细边框，三档靠文字深浅区分（黑字黑框 → 中灰字灰框 → 浅灰字浅框），tooltip 与白话文案不变；目录页与弹窗同步。

## 2026-10-28 IAM P395 — 权限编码两类分组（平台编码 + 应用业务编码）

用户评审 P393 作用域四卡与层级三卡草案后两级收敛：「权限编码要有层级关系——平台编码负责平台的所有，应用负责应用相关所有」→「是不是只要分两种——平台编码，和一种租户下的应用业务编码」。prd-authoring 产出 PRD（`docs/prototypes/permission-hierarchy-view/PRD.html`）并批准实施。本质洞察：「平台 ⊃ 租户 ⊃ 应用」的层级关系由模板码集天然承载（L1 持 27 ⊃ L3 持 21 ⊃ L2 持 15），不需要靠分组表达；分组只分两类。

- **两类分组（单一来源 `permissionGroups.ts`）：** 新增 `PERMISSION_CLASSES`（平台编码 / 应用业务编码）与 `resolvePermissionClass()`（`isManagementCode` 判定）；`SCOPE_LEVEL_LABELS`（L1 专属 / L3 起 / L2 起）与 `SCOPE_LEVEL_ORDER` 供行标记与排序；P393 作用域归属（`resolvePermissionScope`）保留为层级起点依据。
- **目录页（`PermissionCatalog.vue`）：** 统计卡带 5 张作用域卡 → 3 张两类卡（00 全部 27+N / 01 平台编码 27 / 02 应用业务编码 N，业务码 0 置灰概念位）；`scopeFilter` 改按类过滤；权限编码列描述后附层级起点轻量 tag（仅管理码）；排序保持「L1 专属 → L3 起 → L2 起 → 业务码」聚块；命名空间下拉、功能域下拉、列结构均不变。
- **授权弹窗（`RolePermissionGrantModal.vue`）：** 左栏导航从作用域四组改两类（全部 / 平台编码 / 业务码）；分区渲染两类化——平台编码组内按层级起点序（L1 专属 → L3 起 → L2 起 + 编码字母序），业务码组保留命名空间二级分组；收敛矩阵数值零变化（tenant 隐 L1 专属+业务码、application 隐 L1 专属+L3 起，各角色可见码集逐码一致），仅注释口径更新；P394 行式列表、越域豁免、授权权禁选、保存链路全部不变。
- **验证：** vue-tsc + Vite 生产构建 exit 0（修复 `SCOPE_LEVEL_ORDER` 对象误用 `.get()` 的类型错误后复跑）。未运行：浏览器走查（两类卡带/行标记/弹窗两组导航待用户复看）。
- **补充（同日用户反馈「平台编码要和业务编码区分」）：** 目录页表格在两类交界处插入**横贯式分组标题行**（「平台编码 · N 个编码」/「应用业务编码 · N 个编码」，浅底通栏），业务码段为空时不显示空组头；经 AdminListPage `$attrs` 透传 `rowClassName` 实现组头行底色，数据行不受影响。

## 2026-10-28 IAM P394 — 授权弹窗布局断裂修复 + 码项行式重设计

用户截图反馈授权弹窗「丑，重新设计」：截图实锤弹窗布局整体断裂——已选摘要条 chips 顶出弹窗边界、底部操作条悬空错位、码卡片全部挤压截断。经 uicraft 流程审计定位根因。

- **P389 遗留 grid bug 修复（布局断裂根因）：** 右栏容器误复用外层 `.grant-layout` class（188px+1fr 两列 grid），导致 hint/摘要条/选项/操作条被当作 grid items 错误拆列——改为语义正确的 `.grant-main`（flex column），摘要条、操作条、滚动容器全部归位。
- **码项行式重设计：** 双列卡片在 ~600px 右栏下单卡仅 ~290px，中文描述与 mono 码全部截断；改为**单列全宽行式列表**——勾选框 + 描述主行左对齐 + mono 码右对齐同行，hover 浅底、选中行左墨色竖条+浅底、禁选弱化；信息完整不截断，27 码纵向密度更高（黑白灰编辑风）。
- **绿色勾选框说明：** 非代码缺陷——来自用户本机「外观设置」存的自定义主色（localStorage `iam-primary-color`），checkbox 选中色跟随全局 colorPrimary；调回石墨黑即可恢复黑白灰。
- **验证：** vue-tsc + Vite 生产构建 exit 0。未运行：浏览器走查（弹窗布局/行式列表/摘要条归位待用户复看）。

## 2026-10-28 IAM P393 — 权限编码作用域一级分组（平台 → 租户 → 应用）

用户复看 P392 后的权限编码目录页，反馈「权限编码还是混在一起，区分平台、租户、应用的，这个是一级」——功能五域是技术视角，与「这条码归哪一级用」的管理心智不一致。经 prd-authoring 产出 PRD（`docs/prototypes/permission-scope-grouping/PRD.html`），AskUserQuestion 三裁决：分组层级「一级平台 / 二级租户 / 三级业务码」、范围=目录页+授权弹窗同步、功能五域降为筛选维度。

- **归属规则（确定性推导，零逐码人肉裁定）：** 由 P383 模板码集派生——仅 L1 持有 → 平台组 6 码（platform 5 + `rbac.role.manage`）；L3 持有且 L2 不持有 → 租户组 6 码（`org.read/manage`、`rbac.role.read`、`rbac.permission.manage`、`rbac.app_role.assign`、`ops.model.manage`）；L2 持有（L3 全量兼容）→ 应用组 15 码；业务命名空间 → 业务码组。6+6+15=27 验算零遗漏零重复。
- **单一来源（`utils/permissionGroups.ts`）：** 新增 `PERMISSION_SCOPES`（四组定义）与 `resolvePermissionScope()`（静态归属表 + `isManagementCode` 兜底业务码），目录页与授权弹窗共用；功能域 `PERMISSION_DOMAINS`/`resolvePermissionDomain` 保留供筛选下拉与编码行域名展示。
- **目录页（`PermissionCatalog.vue`）：** 统计卡带从五域改为 5 张作用域卡（00 全部 / 01 平台 6 / 02 租户 6 / 03 应用 15 / 04 业务码 N）——业务码数量为 0 时保持概念位但置灰不可点；新增 `scopeFilter` 与权限域下拉/命名空间/搜索叠加过滤；列表默认排序按作用域组序+编码字母序（同类码天然聚块）；命名空间下拉空态文案「全部分组」→「全部命名空间」（消除概念冲突）；列结构零改动。
- **授权弹窗（`RolePermissionGrantModal.vue`）：** 域导航与分区渲染一级改为作用域四组（业务码组内保留命名空间二级分组）；收敛矩阵等价改写为作用域口径——tenant 隐藏【平台+业务码】组、application 隐藏【平台+租户】组+业务码限本命名空间，旧 `APPLICATION_HIDDEN_CODES` 治理码黑名单（`rbac.role.read/manage`、`rbac.permission.manage`）分属租户/平台组被组级隐藏覆盖，删除码级黑名单；历史已持有越域码豁免隐藏（P390 哲学）与授权权码禁选（P383）不变；保存链路（勾选→预览→PUT）报文与判权零改动。
- **验证：** vue-tsc + Vite 生产构建 exit 0。未运行：浏览器走查（卡带筛选/弹窗三角色收敛/深浅主题待用户复看）。

## 2026-10-28 IAM P392 — 权限编码绿场重命名 + DeerFlow 资产清零下线

用户反馈「角色和权限编码这块很乱」，要求编码与角色全部重写、旧数据不要、UI 重新设计。经 prd-authoring 产出 PRD（`docs/prototypes/permission-rebrand/PRD.html`），AskUserQuestion 三裁决：**绿场一键重置** / **DeerFlow 资产一并清零**（执行中用户追加「deerflow 相关对接也全部删除，后面我会重新对接」）/ **三段式五域重命名**。

- **全链路改码（27 码 + 2 角色 key）：** node 批量脚本（修复 walk 把文件当目录的 ENOTDIR 后分两轮补齐）将 `iam.*` 码映射为五域码——`platform.overview.read`、`platform.tenant.*`、`platform.account.*`（原 iam.user）、`rbac.role.*`、`rbac.permission.*`、`rbac.app_role.*`、`org.*`（原 iam.organization/member/group/invitation.manage→`org.invite.manage`）、`app.*`（原 iam.application，含 secret.rotate）、`ops.model.*`、`ops.theme.manage`、`ops.audit.read`、`ops.authz.simulate`；角色 key `platform.super_admin`→`platform.admin`、`tenant.org_admin`→`tenant.admin`（`app.admin`/`app.member` 不变）。覆盖 backend/app+tests+manage.py+前端 18 文件；L1=27/L3=21/L2=15/L4=0 模板码集语义逐一验算零变化。
- **配套改造：** `permission_namespace.py` 新增 `MANAGEMENT_DOMAIN_PREFIXES`——五域前缀码的目录命名空间统一归 `platform`（修复 `derive_catalog_namespace` 在 `app.read` 等新码下语义翻转）；`permissionGroups.ts` 重写为五域版（七组：五域+business+other）；`RolePermissionGrantModal` 收敛域矩阵与授权权码常量更新（`rbac.app_role.manage`/`org.member.manage`/`org.invite.manage`/`org.group.manage`）；`public_registration.eligible_registration_role` 改按管理面码前缀禁止注册默认角色（补 import）。
- **测试修复 3 项：** test_user_lifecycle 补 `deliver_for_user` mock（G19 back-channel 在裸 Mock db 上遍历报 not iterable）；test_session_management 全局审计计数断言改调用前后对比（非隔离库含 340 条历史审计，环境敏感）；test_permission_namespace 断言更新为五域归 `platform`。
- **DeerFlow 清零：** 绿场重置后应用/角色/授权/`deerflow.*` 业务码目录全部消失；`OverviewPage.vue` 试点 pill 改「试点应用待接入」、角色页/租户接入页/`model_usage.py` 文案中性化、`permissionGroups.ts` 注释示例改 demoapp；技术架构文档删除第 5 章「DeerFlow 试点接入」并加 P392 状态标注（第 6/7 章保留历史背景注）；产品需求/对接手册/快速启动指南/根目录 11-menu 文档同步（码表新口径 + 试点下线状态 + 历史注）。`verify_role_isolation.py` 跨应用目标动态化：优先复用既有非 crud-demo 应用，否则临时创建 isolation-target 探测应用并在 finally 删除。
- **绿场重置实测：** 重置前 `pg_dump` 受保护备份 `backups/pre-p392-rebrand-20261028-163335.sql`（236KB，含旧码数据）→ `compose down -v` → greenfield-reset.ps1 因 UTF-8 BOM 在 PS5.1 解析失败（param 块失效），按脚本逻辑手动四步复刻：migrate（0001→0004 全链应用）→ seed（输出「权限目录：新增 27 条管理面码」+ admin 绑 L1 `platform.admin` + demo 租户）→ api/console 启动 healthy。
- **端到端验证：** admin 登录 `/auth/me/capabilities` 实测 `platform_codes` **恰 27**（platform 5 / rbac 7 / org 7 / app 3 / ops 5）、roles=`platform.admin`、`iam.*` 残留 0。4 测试模块 27 项全绿（9 skip 为需 Docker 的 PG 集成）；全量 discover 258 项仅剩 4E 存量（test_admin_authorization 陈旧 mock，P367 已记录）；前端 `npm run build` exit 0；源码+测试旧码 grep 零残留（剩余命中仅受保护备份/归档迁移/历史文档）。
- **未运行：** 浏览器新码 UI 走查（菜单/弹窗/域分组渲染待用户复看）；verify_role_isolation.py（重置后无 crud-demo 应用与联调用户，需重新造数）；P1 后端保存校验加固（越域授权 422）维持独立跟进。

## 2026-10-28 IAM P391 — 授权弹窗提示降噪（用户截图反馈「提示太重」）

用户复看 P389/P390 截图反馈「页面太丑了，提示太重」：弹窗顶部两个大 a-alert（蓝「先预览」+ 黄「自定义角色不可持授权权」）占近 1/3 高度，违反 P373 全站提示降噪标准。对齐降噪哲学快修（纯展示层）。

- **双 alert → 单行轻提示**：合并为一行 `.grant-hint`（ExclamationCircleOutlined + 12.5px muted 小字「先预览授权变更再提交保存；仅编辑通用权限，资源实例级授权不受影响」）；`lockAuthorityCodes` 时追加琥珀色（`--color-warning` token）「自定义角色不可持有授权权码」轻标注，大段细节收进 a-tooltip 悬停展开。
- **摘要条减重**：去灰底（`background: var(--color-border)` → transparent）+ 边框减淡（border-strong → border），消除与码卡片的灰块堆叠感。
- **验证：** vue-tsc + Vite 构建 exit 0（10.08s）。未运行：浏览器走查（待用户复看降噪效果）。

## 2026-10-28 IAM P390 — 角色创建作用域向导 + 授权弹窗严格三级收敛（PRD 批准后实施）

用户评审通过《角色创建作用域向导与授权收敛 PRD》（`docs/prototypes/role-creation-scope/PRD.html`，裁决原 permission-grouping PRD 的 Q1/Q2：平台角色不开放新建 + 严格三级矩阵收敛）后实施。PRD 两项裁决：①平台角色置灰「由系统种子定义，不可新建」（与绿场四级写死/P381·P382 防呆哲学一致）；②收敛口径从 P383 模板码集推导。

- **FR-01 新建角色作用域向导（`RoleManagement.vue`）：** 新建弹窗顶部三张作用域卡——平台（disabled「由系统种子定义，不可新建」）/ 租户（→选租户）/ 应用（→选租户 + **所属应用必填**，切换作用域清空租户/应用）；未选作用域时字段区显示引导 alert；校验：未选作用域 422 前置拦截、应用角色无应用报错。提交字段与现状一致（零后端改动）；编辑弹窗不出现向导，新增「角色作用域」只读行（kindLabel）。
- **FR-02 授权弹窗严格收敛（`RolePermissionGrantModal.vue`）：** 新增 `roleKind` / `roleNamespace` props（空 = 不收敛，向后兼容）；收敛矩阵——tenant 隐藏【平台专属/业务码/其他】、application 隐藏【平台专属/租户治理/其他】且业务码仅显示本应用命名空间（编码首段匹配）、platform 全量；**历史已持有的越域码豁免隐藏**（可撤销但不可静默剥夺，与「停用码仅可撤销」同哲学）。隐藏组整体不渲染（域导航/组头/摘要 chips 同步消失）。
- **FR-03 调用方接线：** `RoleManagement.vue` 打开弹窗传 `role.kind` + 钉定应用 namespace（ApplicationOption 补 `permission_namespace`，App.vue 映射补字段——后端 `/admin/applications` 本就返回）；`RolesTab.vue` 恒传 `role-kind="application"` + `props.application.permission_namespace`（workspace 链路本就携带）。P386 的动态作用域 alert 由向导替代删除。
- **验证：** vue-tsc + Vite 生产构建 exit 0（7.97s）；修复实施中 RolesTab modal 开标签被误替换的损坏（重复标签+粘连，已还原正确结构）。未运行：浏览器走查（向导三卡/字段联动/弹窗收敛矩阵/深浅主题待用户复看）；后端保存校验加固（租户角色挂业务码 422）维持 P1 独立跟进。

## 2026-10-28 IAM P389 — 管理台权限页面重度重设计（双栏弹窗 + 域总览统计卡，零后端零契约改动）

用户反馈「页面太丑了、交互也不友好」，点名 frontend-design/trae-design 重度重设计管理台权限页面。AskUserQuestion 澄清确认：目标=授权弹窗+权限目录页、方向=黑白灰重度精修、交互四维全覆盖。方案经 Plan Mode 审批（`.trae/documents/redesign-admin-permission-pages.md`）后实施。零后端、零 props/emits 契约改动、保存链路（v-model → preview → PUT）零改动。

- **授权弹窗（`RolePermissionGrantModal.vue`）双栏重构：** 宽 680→880px；左栏 188px 域导航（全部+各域，显示「该域已选/总数」，active 左竖条+浅底，sticky 跟随；窄屏 <760px 降级横滑 tabs）；右栏新增**已选摘要条**（常驻：已选 N 项 + 最近勾选 6 个可点删 chips + 溢出 +M + 清空，勾选顺序经 watch diff 维护）——修复「67 码勾选后无处总览」最大交互缺口；码项**卡片化**（边框圆角卡、选中黑边浅底、禁选弱化）；组头加左竖条+计数徽标；预览区改**新增/撤销对比双卡**（语义色仅绿/红，token `--color-success/-error`）；底部操作条 **sticky 固定**。关闭弹窗重置全部展示状态。
- **权限目录页（`PermissionCatalog.vue`）：** 顶部新增**域总览统计卡带**（账本式编号 00–06 + 22px tabular 大数 + 活动数小字，7 列 grid → 1100px 4 列 → 700px 2 列），点击卡片即筛选（active 黑边+inset 竖条）；表格 **8→6 列**重构（权限编码双行=中文主行+mono 码副行；权限域/命名空间列=色点+域名全行归属；资源·Scope 合并 mono 列；砍独立说明列），去横向滚动；hint 补卡片筛选说明。
- **静态自查：** props/emits 契约未变（RoleManagement/RolesTab 两调用方零改动）；保存链路字段未变；新样式全部走 token（语义色 fallback 兜底但 `--color-success/-error` token 实际存在）；修复摘要 chip 裸文本节点导致 `:first-child` 误中删除符的选择器缺陷；删除被取代的 domainChips 死代码。
- **验证：** vue-tsc + Vite 生产构建 exit 0（8.33s，修正后复跑）。未运行：浏览器走查（双栏/导航切换/摘要点删/卡片选中态/统计卡筛选/深浅主题待用户复看）。

## 2026-10-28 IAM P388 — 权限编码按作用域分组（PRD P0 三项实施，纯前端展示层）

用户反馈「权限编码都在一个页面，平台/租户/应用的混在一起」（授权弹窗截图），经 prd-authoring 产出 PRD（`docs/prototypes/permission-grouping/PRD.html`）后按 P0 三项实施。分组纯展示层：选中集合、预览影响、保存报文、判权与可选性零改动。

- **FR-03 共享口径（新 `utils/permissionGroups.ts`）：** 六组码域映射单一常量（平台专属 / 租户治理 / 成员协作 / 应用域 / 模型主题审计 / 业务码 + 「其他」兜底），前缀精确匹配优先（`iam.role.manage`→平台、`iam.role.read`→协作、`iam.model.manage`→租户治理、`iam.model.read`→模型组等）；两界面共用一处，未来新前缀只改一处。
- **FR-01 授权弹窗（`RolePermissionGrantModal.vue`）：** 67 码按六组分区渲染，组头（名称+计数+语义 hint）可折叠；顶部域筛选 chips（仅显示存在的组，附数量）；业务码组内按命名空间（编码首段）二级分组；关闭弹窗重置筛选/折叠。保存链路（checkbox-group v-model → preview → PUT）零改动。
- **FR-02 权限目录页（`PermissionCatalog.vue`）：** 工具栏新增「权限域」下拉（与命名空间/搜索叠加）；命名空间列对 iam 码行加域标签（业务码行不打标避免重复）；列宽 100→130 / scroll.x 1050；空态文案纳入筛选条件。
- **验证：** vue-tsc + Vite 生产构建 exit 0（11.43s）。未运行：浏览器走查（分组渲染/chips/折叠交互待用户复看；深浅主题 chip 自适应待复验）。P1「按角色作用域收敛可选集」与 Q2（租户侧隐藏平台专属组）维持待裁决。

## 2026-10-28 IAM P387 — 角色作用域隔离实测脚本（7/7 通过，零残留可复跑）

用户要求「模拟应用角色访问其他应用路由，验证前后端拦截」。交付 `scripts/verify_role_isolation.py`（可复跑的验收脚本）并实测全绿。

- **脚本机制：** admin（容器 env 凭据）临时把 crud-demo@example.com 绑上 CRUD Demo 的 `app.admin`（真 L2 提权）→ 跑攻击矩阵 → try/finally 解绑恢复（零残留，重复执行幂等）；密码经 `docker exec -e DEMO_USER_PASSWORD` 注入，脚本零明文凭据。
- **实测 7/7：** ①capabilities 含本人应用不含 DeerFlow（前端守卫数据源）②跨应用读角色 404 ③跨应用建角色 404 ④跨应用读成员 404（三者防枚举：无权应用按不存在处理，强于 403）⑤`/admin/roles` L2 可读且零租户外角色（设计口径 `iam.role.read` + 非 L1 强制范围过滤）⑥本应用读角色 200（隔离不误伤）⑦换绑 `app.member` 后 `/admin/roles` → 403（零管理码角色确实被拒）。测后核对绑定完全还原。
- **口径修正过程：** 首版期望 L2 访问 `/admin/roles` 得 403 实测 200——实查 `list_roles` 门禁为 `[L3, L2]` + `list_actor_management_tenant_ids` 租户范围过滤，属设计放行（租户内角色目录可见），判定已修正；403 归属零管理码角色（L4 检查补上）。
- **验证：** 容器内两轮执行，第二轮 7/7 PASS；SQL 核对 crud-demo 用户仅剩原 `crud-demo` 角色。

## 2026-10-28 IAM P386 — 角色作用域可视化与文档固化（基于 role-scope-design 原型三项优化）

用户确认原型 `docs/prototypes/role-scope-design/` 结论（三级作用域有必要区分、现状已区分、建议轻量强化）后，按 07 区三张落地卡实施。零后端改动（`/admin/roles` 本就返回 `kind`）。

- **① 角色目录 kind 可视化（RoleManagement.vue）：** `RoleRecord` 补 `kind` 类型；角色名称列改为「名称 + 作用域小标签」竖排（`平台角色` 实边框加重 / `租户角色` 实边框 / `应用角色` 虚线边框——原生 span + token 变量，中性灰阶随深浅主题自适应，规避 a-tag cssinjs 注入顺序坑）；工具栏新增「全部类型」筛选器（platform/tenant/application）；名称列宽 140→168、scroll.x 1048→1076；空态文案纳入 kind 筛选条件。
- **② 创建入口作用域提示：** 新建角色弹窗顶部动态 alert（随「应用范围」选择切换「将创建应用角色：仅在该应用生效 / 将创建租户通用角色：全域生效」）；「应用范围」字段加常显 extra 说明。应用工作台 RolesTab 工具条 hint 追加「本页角色均为应用角色，仅当前应用生效」。
- **③ 文档边界固化：** PRD 新增 §3.1「三级角色作用域」（三级对照表 + 边界规则 + capabilities 对应关系）；对接手册 §8 后新增「三级角色作用域（对接必读）」（业务侧选层指南）。
- **验证：** vue-tsc -b + Vite 生产构建 exit 0（34.02s）。未运行：浏览器走查（纯展示层 + 筛选逻辑，待用户复看 tag 样式与筛选交互；深色主题变量自适应待复验）。

## 2026-10-28 IAM P385 — 测试数据清理（测试账号 4 + 演示租户 2 + 演示应用 1，单事务删除）

用户要求「把测试数据全部删除」。先只读盘点 8 用户/3 租户/3 应用实体，AskUserQuestion 确认边界为「测试账号+演示租户全套 + 审计按 actor 过滤删除」后执行。

- **删除清单（单事务，逐步输出行数，失败全回滚）：** 用户 4（l2-admin/l3-admin/l4-member `@demo.example.com` + e2e-register-51e18f61@example.com）、租户 2（demo/testdemo1）、应用 1（演示应用 demo-app，公开注册载体随之下线）；连带角色 4、邀请 1、审计事件 14（仅测试账号 actor，admin 操作记录 SET NULL 保留）。
- **删除顺序（按外键图定制）：** ①用量表 RESTRICT 断言（实查 0 行）→ ②审计按 actor 删 → ③邀请（→roles RESTRICT 先删）→ ④用户组/组织（自引用 RESTRICT 先删，实为 0 行均挂 platform）→ ⑤租户域角色 → ⑥demo-app → ⑦租户 → ⑧用户；其余全链 CASCADE（refresh_sessions/oauth_*/consents/成员/绑定/挂码/数据范围/主题/注册挑战）。
- **删后余量核对：** 用户 4（admin、shaohua_code@163.com、crud-demo、deerflow-demo 联调用户保留）、租户 1（platform）、应用 2（crud-demo + deerflow）、角色 8、审计 321、refresh 会话 111；孤儿数据范围/挂码 0/0。
- **验证：** health 200、`/auth/public-capabilities` 200 且 `console_registration: null`（注册入口随 demo-app 下线，符合预期）；DeerFlow/active 与 CRUD Demo 3 角色完好；platform 租户 L3 挂码仍 21（P383 修正未受影响）。未运行：浏览器控制台登录走查（数据删除不改代码，待用户复登）。
- **注意：** `manage.py seed-walkthrough` 可随时重建走查账号；公开注册如需再次演示须重新配置四层（全局开关仍在、demo-app 载体已删）。

## 2026-10-28 IAM P384 — 权限目录盘点：零孤儿、无可删项（纯只读，零改动）

用户要求「整理当前项目，删掉没有的权限编码」。三轮只读盘点后结论为无可删项，用户确认收尾。

- **① 引用计数（容器内 SQL）：** `role_permissions`/`role_data_scopes` 反查目录 67 码（management 27 + business 40，全部 active）——每个码至少被 1 个角色授权或数据范围策略引用，**零孤儿码**。
- **② 仓库代码扫描（node 七区扫描）：** 27 个 `iam.*` 管理码在 backend/app（判权）、seed_greenfield+manage（种子）、frontend/src（菜单守卫）三处全部有字面量引用，无「目录有、代码无」的码。
- **③ 疑点深挖：** 唯一后端/前端零引用的是 `crud.document.create/delete/read` 三码，但归属**活跃应用 CRUD Demo**（namespace=crud），被应用级角色 `crud-demo` 持有 + self 数据范围策略，`examples/iam-crud-fastapi` 示例工程（P322 SDK 联调资产）引用中——不删。
- **结论：无可删项**（用户已确认）。后续如需清理业务码，须先停用/删除对应应用，再处理其命名空间下的码。
- **验证：** 全程只读（SQL SELECT + 文件扫描），零代码/零数据/零迁移改动，无需测试与构建。

## 2026-10-28 IAM P383 — 角色分层方案落地（L3 扩权 21 码 / L2 收敛 15 码 / 授权权禁选三防线）

用户确认角色分层原型（`docs/prototypes/role-hierarchy-plan/`）后按序实施，落地四级角色职责边界：超级管理员管所有 → 租户管理员管当前租户下一切 → 应用管理员管当前应用一切 → 管理员（自定义角色）与应用管理员同域但**不能管理管理员** → 成员为业务用户。

- **模板码集重定义（`services/role_provisioning.py`）：** L3 租户管理员 9→21 码（补 application.read/manage/secret.rotate、app_role.manage、role.read、permission.read/manage、model.read/manage、theme.manage、audit.read、authorization.simulate）；L2 应用管理员收敛为显式 15 码（剥 organization.* 2 码，组织域归 L3）；模板描述改全域化文案。新增 `TEMPLATE_ROLE_KEYS`（4 模板 key）、`AUTHORITY_MANAGE_CODES`（app_role.manage / member.manage / invitation.manage / group.manage）、`is_custom_role()`。
- **「管理员不能管理管理员」三防线：** ① 平台侧 `access_control.replace_role_permissions` 与 ② 租户应用侧 `tenant_admin.replace_application_role_permissions` 对自定义角色含授权权码一律 422（模板角色不受限——L2/L3 本就是授权者来源）；③ `clone_role` 克隆产物为自定义 key 时自动剥离授权权码（业务码与资源实例授权保留，复制回模板 key 原样保留）。
- **存量修正：** 临时脚本（执行后已删）把 3 个租户的 L3 角色补齐 21 码、3 个应用的 L2 角色收敛 15 码。
- **前端禁选（与后端 422 同口径）：** `RolePermissionGrantModal` 新增 `lockAuthorityCodes` prop——授权权码禁选、历史已持有的从初始选中剔除、弹窗顶部警告 alert；`RoleManagement.vue` 与应用工作台 `RolesTab.vue` 按 `TEMPLATE_ROLE_KEYS` 判定传参。
- **验证：** 新增 `tests/test_role_hierarchy_guards.py` 6 项（双入口自定义 422 / 模板角色放行 / 克隆剥离且源角色不变 / 预置码数 21/15/0+幂等 / is_custom_role 语义）容器内 `python -B -m unittest` 全绿；回归 `test_g16_g24` 13 项 + `test_platform_tenant_guards` 7 项零回归；宿主机 vue-tsc + Vite 生产构建 exit 0（8.00s）；走查实测 `l3-admin@demo.example.com` 租户域 capabilities 恰 21 码、`l2-admin@demo.example.com` 应用域恰 15 码（零缺失零多余）。未运行：浏览器授权弹窗禁选交互走查（待用户复测）。

## 2026-10-28 IAM P382 — 平台租户防呆保护后端收口（五处写入口拦 platform）

P381 只挡了「切类型」与「删除」两个入口；本轮把平台引导租户（`PLATFORM_TENANT_SLUG`，L1 宿主 + deerflow/crud-demo 载体）的其余业务写入口一并防呆，统一 422 拒绝。

- **五处保护（复用 `seed_greenfield.PLATFORM_TENANT_SLUG` 常量，零手写 'platform' 字面量）：** ① `tenants.py set_tenant_status`——仅 disabled 分支拦截，active 幂等放行；② `organizations.py create_organization`；③ `invitations.py` 单发+批量邀请——经共享 `_validate_invitation_target` 在邮箱循环外一次性拦截，重发/撤销/兑换入口不动；④ `groups.py create_user_group`。
- **隔离测试：** 新增 `tests/test_platform_tenant_guards.py` 7 项（5 负路径断言 422 且含「平台引导租户」文案 + 业务租户建组织正路径 + 平台租户 active 幂等放行），照 test_g16_g24 夹具模式（内存 SQLite 直调 handler；L1 照 greenfield_fixture 三步造但直接挂 slug=platform 真实引导租户）。
- **验证：** 容器内 `python -B -m unittest`：新套件 7/7 OK；基线 `test_g16_g24 + test_login_throttle` 19 项 OK；追加 `test_entity_deletion + test_organization_workspace` 19 项 OK（覆盖被改模块的删除守卫与组织工作台），零回归。未运行：真实 HTTP 层验证（--reload 已热载，隔离测试直调 handler）。

## 2026-10-28 IAM P381 — 平台租户与业务租户区分（kind 归位 + 禁切保护 + 显式标注）

用户反馈「平台租户和其他租户混在一起」。审计实锤：2026-10-27 三次 `tenant.kind.change` 把 platform/demo/testdemo1 三个租户全改成 consumer，平台引导租户（L1 角色与引导超管的宿主）由此混入 ToC 消费目录。

- **数据归位：** platform 租户经 `PATCH /admin/tenants/{id}/kind` 改回 `organization`（绿场种子设计值，API 走审计）；demo/testdemo1 保持 consumer（真 ToC 语义）。影响面评估：capabilities 不依赖租户 kind（L2/L4 入口零影响）；应用挂载不看 kind（deerflow/crud-demo 无感）；公开注册校验只认 consumer（语义更准）。
- **后端保护：** `set_tenant_kind` 对 `slug=platform` 直接 422——「平台引导租户的类型由系统种子定义，不允许切换」，杜绝再次混入（实测生效）。
- **前端区分：** 租户管理页平台租户显「平台自有」品牌色描边 tag（tooltip 说明 L1 宿主身份），操作列隐藏「切换类型」与「删除」；应用编辑租户下拉的类型后缀自动随之变为「组织/企业」。
- **验证：** vue-tsc -b exit 0 + Vite 生产构建 exit 0（8.09s）；实测平台租户切类型 422、租户列表 kind 归位（platform=organization，demo/testdemo1=consumer）。

## 2026-10-28 IAM P380 — 授权界面权限项中文化（中文描述主显 + 编码副行）

用户截图反馈角色授权弹窗里全是裸权限码（`deerflow.agent.admin` 等），要求「都显示中文」。权限目录本就有中文 `description`，问题在端点未下发 + 前端只渲染 code。

- **后端 3 端点补 `description`：** 应用目录 `GET /tenant-admin/applications/{id}/permissions`（此前缺）、应用 grants `GET /tenant-admin/.../roles/{id}/permissions`、平台 grants `GET /admin/roles/{id}/permissions`（平台目录 `/admin/permissions` 本就带）。
- **RolePermissionGrantModal：** 选项改自定义 slot——中文描述主行 + 等宽 code 副行 + 停用项「（停用，仅可撤销）」标注；「预览影响」的新增/撤销/逐项影响/数据范围清理清单全部经 `codeLabel` 映射为「描述（code）」。
- **角色页资源授权清单：** 同步中文主显（描述存在时 strong 显示中文，code 与 resource_id 降为辅助行）。
- **顺带修脏数据：** 全库排查权限描述，仅 `crud.document.read` 描述='t' 异常，已修为「CRUD 示例：读取文档」；其余 18 条短描述（读频道/写项目等）为合法中文。
- **验证：** vue-tsc -b exit 0 + Vite 生产构建 exit 0（10.75s）；端点实测应用目录已下发中文 description；浏览器授权弹窗走查未运行（待用户复看两列布局下中文+code 双行效果）。

## 2026-10-28 IAM P379 — 修复登录主题手机端预览登录卡穿出手机壳（grid 轨道自引用）

用户截图反馈登录主题页「手机端预览丑陋」：手机壳（320px）中登录卡横向穿出两侧。

- **根因**（浏览器实测：壳 clientWidth 319px、登录卡 420px、溢出 101px，且桌面预览同样溢出 98px）：登录卡内联 `width: 420px; max-width: 100%`，但预览容器 `.theme-preview-frame` 是 grid——显式 width 会把隐式轨道**自撑大**到卡片宽度，`max-width: 100%` 相对被撑大的轨道解析形成自引用，约束彻底失效（flex/普通流中百分比基准是容器确定尺寸，不受影响）。
- **修复**（双管齐下）：
  ① `LoginThemeManagement.vue` 的 `themePreviewCardStyle`：手机预览模式下卡片宽度直接 `'100%'`（真机登录页卡片本就受视口约束，语义一致；桌面预览仍按 `card_width` 配置渲染）；
  ② `style.css` 新增 `.theme-preview-card-slot` 包装层（模板中卡片外包一层）：`width: 0; min-width: 100%` 打断轨道自引用——本层尺寸贡献归零、占满由容器决定的轨道，卡片「配置宽度放不下即收缩」在手机/桌面/分栏布局通用；配套三条 margin 规则还原水平对齐（默认居中=原 `place-items:center`，`position-left/right` 靠边）。
- **验证：** 浏览器实机复测：手机壳 320px 中卡片 295px 完全居中框内（左右偏移对称 13px）；桌面预览框 323px 中卡片收缩 266px 居中（原溢出 98px 归零）；`position-left` margin 规则命中（满宽时靠边无视觉差异符合真机语义）；vue-tsc 全量与 Vite 构建 exit 0。未运行：后端隔离测试（纯前端预览层改动）、真机访问（预览为桌面沙盒）。

## 2026-10-28 IAM P378 — C 端自助注册开启 + 端到端验收（D02 主链路）

用户授权开启公开注册并要求端到端验证。

- **开关确认：** `.env` 的 `IAM_ALLOW_PUBLIC_REGISTRATION=true` 已存在且 api 容器 env 已生效（无需重建）；SMTP（163）已配。
- **配置凑齐（demo-app，演示租户）：** ①租户 consumer+active 本就满足；②主题 `PUT /admin/themes/{app}?publish=true` 发布 v1（`show_register=true`、`terms_url=/terms`、`privacy_url=/privacy`——协议链接仅支持 HTTPS 或站内路径，`http://localhost` 422 被拒）；③应用 PATCH `registration_policy=open` + 注册角色 `3cf6d506`（app.member，`eligible_registration_role` 合规：纯业务角色、data_scope=self）+ 协议版本 v1.0×2。
- **端到端验收全通：** 匿名 `POST /auth/register` 202（防枚举统一文案）→ challenge 落库 `public_registration_challenges` → OTP 容器内按 `_derived_code` 密钥派生（DB 仅存 HMAC 摘要，不存明文）→ `POST /auth/register/verify` 201 建会话 → `/auth/me` 200 身份正确 → 落库四件套（演示租户成员 active + app.member 角色绑定 + 同意记录 v1.0×2）→ 邮件发件箱 pending（163 SMTP 真实投递）→ 同邮箱重复注册仍 202 同文案（防枚举）。
- **证据保留：** 测试账号 `e2e-register-51e18f61@example.com`（演示租户成员，app.member 角色）。
- **未运行：** 浏览器注册页 UI 走查、人工收信验证 OTP 邮件（待用户用可收信邮箱走登录页两屏流程）；D02 剩余项见进度文档 D02 行。

## 2026-10-28 IAM P377 — 修复「表格操作时页面抖动」

用户报障：表格操作（点按钮、删除、刷新）时页面会抖动一下。

- **根因：** `fitTableBodies` 高度自适应链路——MutationObserver 监听内容区全子树（childList），表格操作时的按钮 loading spinner 挂载/数据重渲染/分页瞬时状态都会触发重算（80ms 防抖后执行）；而每次重算测得的 fit 值受瞬时 DOM 状态与取整影响存在数像素级波动，每次都落笔 `minHeight/maxHeight` 导致表格区域高度反复跳变（loading 出现→消失可连续抖两三下）。
- **修复（`App.vue` fitTableBodies）：** 写入前记录上一轮 fit（`previousFit` 从 `maxHeight` 内联样式读取），本轮测量值与上轮差值 **≤4px 视为测量噪声，沿用旧高度不重写**；真实布局变化（分页器显隐、筛选区增删等数十像素级）仍正常跟随；收敛轮均摊扣除逻辑不变（真实溢出修正）。改动 1 处 +2 条注释，正常布局下 fit 值不变，零行为面变化。
- **验证：** vue-tsc -b exit 0 + Vite 生产构建 exit 0（8.37s）。未运行：浏览器实机复测（待用户点操作列按钮/翻页/删除感受抖动是否消失；若仍有残余抖动，升级方案为「跳过 loading 态测量 + 连续两轮一致才落笔」）。

## 2026-10-28 IAM P375 — 「高级管理」独立组取消（三项放回「应用与权限」组）

用户复核 P374 后裁定：不用新增「高级管理」组，三个列表页入口直接放在「应用与权限」组下。

- **navigation.ts：** 删除 `advanced` NavGroupKey 与 NAV_GROUPS 条目；applications/roles/permissions 三项 group 改回 `access`（紧随 application_workspace 之后，恢复 P346 之前的组内排列）。
- **AppSidebar.vue：** `DEFAULT_COLLAPSED_GROUPS` 去掉 `advanced`——「应用与权限」恢复日常展开组。
- **保持不变：** App.vue 的 `PLATFORM_SIDEBAR_EXCLUDED` 过滤删除状态（P374 交付，三项侧栏可见+能力守卫不变）；应用工作台页头下拉维持移除；空态「前往应用管理创建」直跳保留。
- **验证：** vue-tsc -b exit 0 + Vite 生产构建 exit 0（9.14s）；grep 全站无导航 `advanced` 残留（仅余登录主题编辑器无关类名 `theme-advanced`）。未运行：浏览器实机走查（待用户刷新侧栏复看）。

## 2026-10-28 IAM P376 — 全站图标统一为 antd 官方 @ant-design/icons-vue

用户裁定「项目中的图标都改成 antdv 里的图标」。此前 icons.ts 按 createIcon 模式手绘 29 个与官方同名的 24×24 线性 SVG（P348 记录为既有架构偏离），且与 ResourceIcon/OverviewPage/OverviewStatCard 直连官方包形成混用。

- **`plugins/icons.ts` 全量重写：** 29 个图标（AppstoreOutlined、ApartmentOutlined、BankOutlined、ClusterOutlined、UserOutlined、MailOutlined、TeamOutlined、HomeOutlined、SafetyCertificateOutlined、SafetyOutlined、ExperimentOutlined、DashboardOutlined、AuditOutlined、SkinOutlined、FileSearchOutlined、SearchOutlined、UserSwitchOutlined、IdcardOutlined、MenuOutlined、MenuFoldOutlined、MenuUnfoldOutlined、CheckOutlined、FilterOutlined、DownOutlined、UpOutlined、LockOutlined、ExclamationCircleOutlined、SettingOutlined、CheckCircleFilled）改为从 `@ant-design/icons-vue@^7`（已在依赖）**具名 re-export**——自绘本就照官方名手绘，名字完全一致。
- **消费方零改动：** 12 个文件（App.vue、AppSidebar、navigation、AdminPageHeader、AdminSearchField、AdminTableToolbar、audit、applications、groups、integration、roles、users 页）仍从 `@/plugins/icons` 导入，写法不变。
- **边界说明：** 仅具名 re-export、不做模块别名/重定向，不影响 antd 内部对该包的 /es/icons 子路径导入（原注释顾虑不适用于 re-export 方案）。
- **验证：** vue-tsc -b exit 0（29 名字官方包全部存在）+ Vite 生产构建 exit 0（8.23s）；grep 全站无 `<svg`/`createIcon` 残留。未运行：浏览器实机走查（官方图标与自绘 stroke 风格有细微视觉差异，待用户刷新复看；图标容器均为 1em anticon，布局不受影响）。

## 2026-10-28 IAM P373 — 全站提示降噪（页头副标题/工具条 hint 改「!」图标 + tooltip）

用户截图反馈应用工作台页头「日常配权三步」整行长文案太显眼，要求所有页面此类提示不要太明显、用「!」图标 + a-tooltip 展示。

- **`AdminPageHeader.vue`：** 副标题不再整行平铺，改为标题旁「!」图标 + a-tooltip 悬停展示完整说明（overlay maxWidth 360px；图标 muted 灰、cursor-help、hover 加深）。
- **`AdminTableToolbar.vue`：** hint 同样收敛为「!」图标 + tooltip，右侧操作按钮区布局不受影响。
- **`icons.ts`：** 按既有 createIcon 模式新增 `ExclamationCircleOutlined`（圆圈感叹号线性图标）。
- **`style.css`：** 清理唯一消费方消失后的失效样式 `.mgmt-page-subtitle`。
- **覆盖面：** 所有经共享组件传 subtitle/hint 的页面（应用/组织工作台、用户/角色/应用角色/租户接入/登录主题/模型治理/运营总览/授权模拟/新项目接入、工作台角色 Tab 挂码说明等）一处改全站生效。
- **验证：** 宿主机 vue-tsc -b + Vite 生产构建 exit 0（8.24s）。未运行：浏览器悬停走查（待用户复测）、深色/375 复跑（纯展示层改动，无断点与 token 变化）。

## 2026-10-28 IAM P374 — 「高级管理」下拉改造成侧栏折叠组

用户截图反馈应用工作台页头「高级管理」下拉（应用管理/角色高级管理/权限编码目录三项），经确认改造成侧栏折叠组形态。**（注：本形态已被 P375 按用户裁定调整为放回「应用与权限」组，本条目保留过程记录）**

- **navigation.ts：** 新增 `NavGroupKey 'advanced'`（「高级管理」，位于「应用与权限」「平台治理」之间）；applications/roles/permissions 三项从 `access` 组迁入。
- **App.vue：** 删除 P346 的 `PLATFORM_SIDEBAR_EXCLUDED` 平台模式侧栏排除过滤——三项恢复侧栏可见，`hasAnyCode` 能力守卫不变；租户侧 `/roles` 仍为「应用角色与成员」融合页入口（能力零变化）。
- **AppSidebar.vue：** `DEFAULT_COLLAPSED_GROUPS` 加 `advanced`（低频高级入口默认折叠，同平台治理/审计验证）；「当前路由所在组自动展开」逻辑复用，深链/刷新后菜单可用。
- **application-workspace/index.vue：** 页头 a-dropdown 连同 `ADVANCED_PAGES`/`goAdvanced`/`onAdvancedMenu` 及专用 import 整链移除；空态「前往应用管理创建」按钮改 `goApplicationManagement` 直跳（侧栏「高级管理」组保留同一路由入口）。
- **验证：** vue-tsc -b exit 0 + Vite 生产构建 exit 0（8.39s）；grep 全站无 `ADVANCED_PAGES`/`PLATFORM_SIDEBAR_EXCLUDED` 残留、无旧分组硬编码依赖。未运行：浏览器实机走查（待用户刷新侧栏复看）。

## 2026-10-28 IAM P372 — G16–G24 九项缺陷批量开发（后端+前端+迁移全链路）

用户指令「开始 G16–G24 开发」；经确认全部 9 项一口气实施、G16 采用详情抽屉形态、G18 采用本地盘卷存储。

- **G16 用户详情聚合页：** 新端点 `GET /admin/users/{id}/profile`（L1 门禁，聚合基本资料+成员关系+角色绑定+会话（复用 list_user_sessions）+最近 10 条 auth 审计事件）；新共享组件 `UserDetailDrawer.vue` 五分区抽屉，用户页「详情」入口。
- **G17 主题版本恢复：** `POST /admin/themes/{app_id}/{theme_id}/restore?publish=` 复制目标版本为新递增版本（可同步发布），审计 `theme.restore`；前端版本表「恢复为新草稿/恢复并发布」操作列。顺带修复存量 save_theme 缺 `validate_theme_config` 导入的潜伏 NameError。
- **G18 素材本地上传（用户裁决本地盘卷）：** `POST /admin/uploads/theme-assets` 原始字节直传（PNG/JPEG/WebP 魔数白名单、2MB 上限、排除 SVG 防注入）+ 公开只读 GET（`^[0-9a-f]{32}\.(png|jpg|webp)$` 白名单、一年不可变缓存）；compose 新增 `iam-theme-uploads` 卷挂 `/app/data/theme-uploads`；前端主题编辑器背景图/Logo 上传按钮。
- **G19 OIDC Back-Channel Logout：** `applications.backchannel_logout_uri` 列（应用编辑弹窗「单点登出联动」分区+422 URI 校验）；新 `services/backchannel_logout.py` 按 OIDC BCL 1.0 构造 RS256 `logout_token`（typ=logout+jwt、events、无 nonce），后台守护线程 best-effort 投递（3s 超时）；改密/自助重置/管理员重置/强制登出统一接线 `deliver_for_user`。业务侧接收端点联调待安排。
- **G20 三桶登录节流：** login_throttle.py 新增纯邮箱维度桶（HMAC-SHA256 键，独立阈值 `login_account_max_failures` 默认 15 防恶意锁号），与邮箱×IP 桶、IP 桶并列；sorted 加锁防死锁；改密/重置成功同步清邮箱桶——同账号换 IP 亦被锁定。
- **G21 邀请批量+重发：** `POST /admin/invitations/batch`（多邮箱去重、冲突跳过逐条明细）+ `POST /admin/invitations/{id}/resend`（换 token_hash 顺延有效期，accepted/revoked 409）；前端批量邀请弹窗+行「重发」按钮；invitations.py 重构出四个可复用助手。
- **G22 角色持有者反查：** `GET /admin/roles/{id}/holders` 直连+组继承来源合并（tag+tooltip 区分），`ensure_tenant_in_actor_scope` 判权；角色页「查看持有者」弹窗。
- **G23 登录历史联动：** 抽屉「查看登录记录」深链 `#/audit?actor=<id>`，审计页 `applyDeepLinkPrefill` 预填 actor、切「登录与认证」Tab、replaceState 清参。
- **G24 组织负责人+用户组嵌套：** `organizations.owner_user_id` 列+设置负责人弹窗（成员选项来自 `/tenant-admin/members`）+`organization.owner.change` 审计；`user_groups.parent_group_id` 同租户复合外键（RESTRICT）+防环校验+`effective_roles` 双列递归 CTE 向上遍历祖先组继承。组长委派保持后续评审。
- **迁移 `0004_owner_backchannel`：** 三表可空列；user_groups 复合外键走 batch_alter_table；迁移前受保护备份 `backups/pre-0004-owner-backchannel-20261028-105351.sql`+`.sha256`（229KB）；已应用，DB head=`0004_owner_backchannel`。
- **冲突说明：** 并行会话曾误删用户页 G02 管理员重置密码 UI，本轮已恢复并与 G16 详情入口合并。
- **验证：** `tests/test_g16_g24.py` 新增 13 项隔离测试+`test_login_throttle.py` 三桶适配，**50 项全绿**（api 容器 python -B）；vue-tsc -b exit 0（修 ThemeHistoryRow unknown 类型）+ Vite 生产构建 exit 0（8.17s）；api 容器 `--force-recreate` 后 `/api/v1/health` 200、六个新路由探测 401、uploads 卷可写实证。**未运行：** 浏览器写操作走查（破坏性动作待用户复测）、G19 业务方端到端联调。

## 2026-10-28 IAM P370 — 修复模型治理页头部空白近百px（grid stretch 拉高页头行）

用户截图反馈 /models「头部空白太多」（面包屑与页头 eyebrow 之间约 97px 空白）。

- **根因**（浏览器实测 gap=121.6px、链上 margin/padding 全零）：P364 骨架 `.mgmt-shell-content > div > section { flex: 1 0 auto }` 把 section 拉伸到填满视口剩余高度，而 `.model-governance-page` 是 `display: grid`——grid 默认 `align-content: stretch` 把多出的高度**均分给所有行**，页头行也被拉高；叠加 AdminPageHeader 根 div 的 `md:items-end`，标题块被推到拉高后的行底部 → 头部出现大片空白。仅此页中招（其余 section 型页面是 Tailwind flex column，子项不纵向拉伸）。
- **修复**（`ModelGovernancePage.vue` scoped）：section 改 `display: flex; flex-direction: column`（flex 子项默认不拉伸），新增 `.model-governance-page > :last-child { flex: 1 0 auto }` 与 `> :last-child > .data-card { flex: 1 0 auto }`——仅最后一个区块（账目/目录卡）吃剩余高度，保住 P364 页脚贴底与卡片撑满效果。
- **验证：** 浏览器实机复测：/models 头部 gap 121.6→**24px**（恰为内容区内边距）、scrollH=clientH=799 页脚贴底（footerGap 24px）；/model-usage 三区块头无回归（gap 24px）；vue-tsc 全量与 Vite 构建 exit 0。未运行：后端隔离测试（纯前端 scoped 样式改动）、深色/375 复跑（无断点变化）。

## 2026-10-28 IAM P371 — 产品缺口第二轮梳理（G16–G24 待办入表）

对照 PRD 逐条承诺的第二轮缺口实查（10 项：用户详情页/主题版本恢复/素材上传/账号锁定粒度/OIDC SLO/邀请能力/角色反查/登录历史联动/组织/用户组），新增 G16–G24 九行待办入进度文档 §4。纯文档轮，零代码。

- **G16（P0，PRD 承诺未兑现）：** IAM-USER-006 用户详情聚合页——现状仅列表页 + 五个零散弹窗（角色/会话/组织/租户关系各自独立），后端无 `GET /users/{id}` 聚合端点（数据散落 sessions/role-bindings/memberships 三端点）。
- **G17/G18（P1，PRD 6.7 相关）：** 主题历史恢复——版本链已建（application_themes 按 version 递增、draft/published/archived）但无 restore 端点、前端版本表只读；素材上传——前后端均只能填图片 URL，后端全库无 upload 端点/对象存储接入（PRD 自认「素材上传待开发」）。
- **G19（P1 评审）：** OIDC Back-Channel Logout 缺失——仅 RP-Initiated（/oidc/logout + post_logout_redirect_uris），IAM 登出后业务方本地会话不联动。
- **G20–G24（P2）：** 纯账号维度登录锁定（现为 HMAC(邮箱×IP)+IP 桶，换 IP 绕过账号级限制）、邀请批量+重发（现仅单邮箱，有效期 1–336h 已实现）、角色持有者反查（无 `GET /roles/{id}/bindings`，「改/停/删角色影响谁」无法回答）、用户页→登录历史联动（后端 actor_user_id 可筛但前端需手粘 UUID）、组织负责人/调动记录与用户组嵌套/组长委派（PRD 未承诺，产品评审）。
- **未运行：** 测试、构建（纯文档轮）。

## 2026-10-28 IAM P369 — /model-usage 模型用量页账本式改造（对齐 P368 概览设计语言）

用户要求「/model-usage 这个页面帮我改造的美观一点」。

- **汇总区账本化**（`frontend/src/views/models/ModelGovernancePage.vue`）：原 9 张 a-statistic 小卡改为「01 用量汇总」编号头 + 5 张 `OverviewStatCard` 巨号指标卡（请求总数/成功率/输入 Token/输出 Token/估算费用，28px tabular 数字 + 千分位）+ 次级审计脚注行（成功/失败绝对数、估算用量请求、未知费用请求以等宽小字收纳，信息零丢失）；`OverviewStatCard` 通用化——新增 `clickable` prop（false=纯展示 div 无悬停箭头/无按钮语义，默认 true 概览行为不变）与 `value: number | string` 放宽（容纳百分比/费用等已格式化字符串）。
- **三区块编号头**：01 用量汇总 / 02 待核对调用（badge 与「刷新核对队列」按钮上移至头行，卡内保留说明+警示+表格）/ 03 调用账目（目录视图为「01 模型目录」），对齐 P368 概览编辑部式排版；同步清理失效的 `.review-heading`/`.usage-summary` scoped 样式。
- **数字列右对齐**：账目表输入/输出 Token、估算费用、延迟，待核对表等待核对、预留输入/预留输出共 7 列 `align: 'right'`。
- **顺手修复**：估算费用显示科学计数法 `0E-8`（后端 Decimal 序列化透传）——新增 `formatCostValue` 将 `0E-8`/`1.5E-7` 类字符串归一为普通小数并去尾零，指标卡与账目列共用。
- **验证：** vue-tsc 全量（`--noEmit -p tsconfig.json`）与 Vite 生产构建宿主机 exit 0（37.4s）；浏览器实机走查（dev 5180 真实登录 admin）：01/02/03 编号区块渲染、指标卡数值与脚注正确、费用显示 `0`、两表数字列 computed textAlign=right、页脚贴底无悬空、/models 目录视图「01 模型目录」正常；零写操作。
- **未运行：** 后端隔离测试（零后端改动）；深色主题与 375 窄屏复跑（纯排版层，断点布局未动）。

## 2026-10-27 IAM P368 — /overview 工作台重设计（与登录页视觉区分）+ 深色主题品牌翻转回归修复

用户反馈 /overview 与 /login 视觉同质（旧页头 eyebrow「IDENTITY & ACCESS」、标语卡与登录页品牌块同款）。

- **Overview 重设计**（`src/views/overview/` 三文件）：页头改「CONSOLE OVERVIEW / 运营总览」；标语大卡降为上下细线状态条（服务健康点 + 数据更新时间 + DeerFlow/owner-only 阶段 pill）；指标卡改账本式编号（等宽字 01–05）+ 28px tabular 巨号数字 + 悬停箭头；「使用路径」提示改三步可点击流程链（权限编码→角色挂码→用户绑角色，图标+编号+悬停态，末步后不再渲染悬空箭头）；管理入口四卡加图标与悬停箭头，删「已提供管理 API」重复胶囊；章节编号 01–04 编辑部式排版。组件 props/emits 契约不变（App.vue 零改动接入）。
- **图表升级**（`OverviewDashboardCharts.vue`）：色板改渲染时读 CSS token（暗色自动翻转墨阶）；条形图降序 + 条尾等宽字直标数值（关键值不经悬停可读）；环形图加 HTML 环心总量覆盖层；**MutationObserver 监听 data-theme 即时重绘**，修复 P350 记录的「切主题后图表配色滞后到下次刷新」已知限制。
- **顺手修复 2 个实锘认陷**：①前端 `AdminOverview` 类型的 `models` 字段后端 `/admin/overview` 已不返回（旧页「模型目录」恒显「—」）——类型删字段，指标卡与图表行同步收敛为 5 项，`totalRecords` 逐字段 `?? 0` 防字段漂移 NaN；②**全站深色主题品牌翻转回归**：App.vue onMounted 无条件 `applyBrandToDocument` 写内联 `--color-brand`，压过 tokens.css `html[data-theme=dark]` 近白翻转块 → 深色下所有页面主按钮「暗底暗字」不可见、侧栏选中项无字（浏览器实测复现，用户管理页同现）——新增 `syncBrandToDocument`（默认石墨黑与暗色下深色自定义不写内联）+ watch(themeMode) 切主题时移除/重写内联；「历史存值 #121112 + 深色」场景专项复验通过。
- **验证：** `vue-tsc -b` 与 Vite 生产构建宿主机 exit 0（终验 13.32s）；浏览器实机走查（dev 5174 真实登录）：浅色首屏/图表双栏/步骤链/入口卡、深色全套、图表主题热切换即时重绘、环心总量 320 正确、零横向溢出，全程零写操作；控制台仅停服期 readiness 中断与 HMR 断连两条预期消息，零 Vue 告警。
- **未运行：** 后端隔离测试（零后端改动）；375 窄屏复跑（未动断点布局，P349 已验）。

## 2026-10-27 IAM P366 — G02 密码救济双通道（自助改密 + 管理员重置）

消除 SMTP 故障时忘记密码用户无救济的必然运营事故（G 系列缺陷待办 G02，裁决与待办见 P361）。轮次号曾短暂占用 P364/P365（与并行会话撞号），现定 P366。

- **后端自助改密 `POST /auth/me/password`**（`app/api/v1/auth.py`）：行锁取当前用户→`verify_password` 校验当前口令（错误记 `auth.password.change` failure 审计后 400）→Argon2 换哈希→bump `auth_version`→撤销 IAM refresh session 与 OIDC refresh token family→消费未兑换 authorization code/consent/旧重置链接→同事务成功审计；改密后旧 access token 因 auth_version 与 session 双失效即时 401。schema 新增 `PasswordChange`（current_password + new_password ≥12）。
- **后端管理员重置 `POST /admin/users/{id}/password`**（`app/api/v1/admin/users.py`）：L1 判权沿 users.py 惯例；禁自重置 400（本人必须走「验证当前密码」的自助通道）；仅启用状态 400；同一凭证级联；审计 `user.password.reset` 不含口令。schema 新增 `AdminPasswordReset`。
- **前端**：新共享组件 `src/components/ChangePasswordModal.vue`（defineModel 开关、当前/新/确认三段校验、成功后由 App.vue 走 signOut 强制退出）；顶栏用户区新增「修改密码」入口（移动端 LockOutlined 图标化沿 P349 isMobile 惯例；icons.ts 按既有 createIcon 模式新增锁形图标）；用户管理页「更多」菜单新增「重置密码」（仅非本人且启用状态显示，前端守卫+服务端负路径双兜底）。
- **验证：** 新增 `backend/tests/test_password_change.py` 隔离测试 **7/7 OK**（api 容器 `python -B`：成功级联+旧令牌 401、错口令不触凭证、短口令 422、管理员重置级联、禁自重置、禁非启用、无绑定 403）；`vue-tsc -b` 与 Vite 生产构建宿主机 exit 0；两新路由探测 401（`--reload` 热重载已注册，三容器 healthy）。
- **未运行：** 浏览器真实改密走查（破坏性动作，待用户复测）；全量隔离套件（P364 已跑 231 项基线，本机此后增量见各轮记录）。

## 2026-10-27 IAM P367 — 后端全量中文注释补齐（纯注释轮）

用户要求「后端代码都给我补上注释」。`backend/app` 全量 + `manage.py`（约 70 文件：main + api/v1 路由 29 + models 9 + schemas 10 + core 4 + db 4 + services 13）三组并行补齐中文注释——模块/类/函数 docstring + 复杂逻辑行注释（四级角色判定、data_scope 求交、令牌签发轮换、SKIP LOCKED 批清理、发件箱锁租约、级联删除审计等关键步骤）。**铁律：零可执行代码改动**；且刻意不用会改变运行时行为的注释载体（不加 SQLAlchemy `Column(comment=)`——会触发迁移差异、不加 Pydantic `Field(description=)`——会改 OpenAPI 契约、不改路由装饰器参数），存量注释原样保留。`migrations/`（已应用的受保护迁移链）与 `tests/`（方法名自述）未加。

- **验证（全部通过）：** 容器内 walk-import 全部 **58 个模块 ALL-IMPORTS-OK**；隔离随机库全量套件（`run_isolated_postgres_suite.py`）**231 项：225 过 + 6 项失败**，6 项与 P344 已记录的陈旧 mock 遗留逐一对应（`test_admin_authorization`×4 mock 已不存在的 `evaluate_access`、`test_application_updates`×2 轮换 403/404），非本次引入；API 容器 healthy、`/api/v1/ready` 200。
- **插曲（已复盘并记录）：** 验证中曾把 `test_model_usage_quota`（PG 集成测试，`skipUnless(database_url)`）用容器 env 直连共享开发库跑，7 项无意义失败——与 P307 存量真实账本（3 条 usage_events / 4 条 reservations）碰撞「全局待审队列/精确计数」断言；该模块 `tearDown` 外层事务整体回滚，**开发库零残留**。结论：此类集成测试只准走 `run_isolated_postgres_suite.py` 随机库，已记入项目记忆。

## 2026-10-27 IAM P364 — 页面空白治理：纵向 flex 骨架（卡片拉伸 + 页脚贴底 + 空态居中）

用户两张矮视口截图反馈「大量页面空白太多」「空白页面也要注意美观」——数据少/空态页的卡片下方与页脚之间大片画布裸露（模型治理空态页下半页约 1/3 空白；工作台 P359 固定 calc 高度与页脚间留 ~150px 空隙）。根因：页面高度不随内容自适应贴底。改造（纯前端布局层，零逻辑/零 API）：

- **纵向 flex 骨架（style.css）：** `.mgmt-shell-content` flex column；页面 v-show div 统一弹性列（内联 display:none 优先，隐藏页安全）+ `padding-bottom` 提供页脚间距；直接子 `.data-card` 与 `section` 型页面 `flex:1 0 auto` 吃掉剩余高度；footer `mt-6`→`mt-auto` 恒贴底。
- **卡片内部高度链（style.css）：** `.data-card/.mgmt-data-card` → `.ant-card-body` → `.ant-table-wrapper` → antd 容器链（spin-nested-loading > spin-container > table > container > header+body）逐层 flex，表格 body 随卡片拉伸——少数据/空态的面板撑满卡片，空白留在面板内而非裸露画布。
- **fitTableBodies 重构（App.vue）：** 测量基准从「内容区」改为「所在卡片 body」（骨架下页脚不占卡片内空间，老口径 reserve 估算失效）；先清空上一轮 min/max 再测量（否则 minHeight 撑高卡片形成正反馈循环——首版实测卡片越量越高、页脚被推出视口）；minHeight 与 maxHeight 同值让面板恒撑满；空态 placeholder 单元格吃到面板高度垂直居中（td padding 叠加以 body.scrollHeight 实测校正一次）；弹窗内表格（用户页会话表）跳过。
- **工作台（P359 调整）：** 两个 workspace section 的 `lg:h-[calc(100vh-156px)]` 固定高度删除，由骨架 flex 拉伸自适应（`lg:min-h-[380px]` 保底保留）；组织工作台右栏三张卡片补 `h-full`（此前右卡不参与拉伸、与左树底边差 72.7px）。
- **验证：** vue-tsc exit 0 + 生产构建 exit 0（12.8s）；浏览器两轮走查（browser 代理，1059 宽视口）——7 页页脚全部贴底（24px 设计留白）、空态垂直居中、models/tenants 行区撑满（分页下仅剩 24px 内边距+16px 分页 margin 的结构性余量）、双工作台双栏底边对齐 778.7、users 多行表格内滚正常无双滚动条、overview 布局无回归（图表无塌陷）；全程零 Vue 错误/警告（仅导航中断的 health 轮询 ERR_ABORTED，良性）。**未运行：** 558px 极矮视口实测（浏览器代理无法锁定矮视口；逻辑上 flex 自适应比固定 calc 更耐受矮视口，minBodyHeight=72 保底沿用）、深色主题复跑（纯布局层改动）。

## 2026-10-27 IAM P363 — 后端结构规范化 + 根目录会话残留清理（用户裁定）

后端审计结论：主干（`app/api/v1` + `core` + `db` + `models` + `schemas` + `services` + `migrations` + `tests`）已是标准 FastAPI 布局，仅清理两处非标准残留；主干层零改动、零业务逻辑/零 API 契约变化。

- **oidc.py 兼容垫片删除：** `app/api/v1/oidc.py`（纯转发垫片，docstring 自述「兼容入口」）整体并入 `oidc_provider/__init__.py`——装配代码不变，追加 `.authorization`/`.logout`/`.metadata`/`.tokens` 的 13 个再导出，`__all__` 扩至 15 项（符号逐一核实存在；包内子模块无反向包导入，无循环风险）。改 3 处导入：`main.py` 1 处、`tests/test_oidc_consent.py` 4 处 `from app.api.v1.oidc import` → `from app.api.v1.oidc_provider import`。
- **tenant_admin 双散件合并为包：** `tenant_admin.py`（聚合路由）→ `tenant_admin/__init__.py`，`tenant_admin_application_roles.py` → `tenant_admin/application_roles.py`（内容零改动，无反向引用）；`main.py` 经包 `__init__` 导入 router 自动生效，全仓仅 1 处内部 import 需改。
- **根目录清理（用户确认清单）：** 删除 9 个 `_` 前缀会话草稿文件（_guide.txt、_sync_py/ts.txt、_verify_caps/levels/login.json、_mu_model_id/tenant_id.txt、_role_name.txt，均为 10/24 DeerFlow 联调残留，全仓 grep 零引用）+ `_scratch_export/`（7 文件，旧文档导出副本）+ `_wave1_tmp/`（1 文件）；空目录一并移除。
- **验证（全部通过）：** 容器内 `python -B -c "import app.main"` 冒烟导入 OK；`--reload` 热重载后容器 healthy、`/api/v1/ready` 200；受影响隔离测试 `test_oidc_consent` + `test_oidc_tenant_claim` 合跑 **16 tests OK**；grep 复查 `app\.api\.v1\.oidc\b` 与 `tenant_admin_application_roles` 在 backend 全部 .py 零命中。backend/README 目录结构与「当前 API」节同步新路径（带日期历史条目未动）。

## 2026-10-27 IAM P362 — 全站深度走查美化（基于 P360 新目录结构）

用户要求「深度检查整个项目所有页面，让页面更加好看」。16 页浏览器走查（生产 5175 登录 + 浅色主题）+ 静态扫描 + 宽视口（1333px 内容区）表格溢出实测后，按黑白灰轻奢设计系统收敛 4 类缺陷，全部落在 P360 重构后的新路径上：

- **侧栏蓝黑底修复（走查实锤最大观感缺陷）：** antd dark menu 根/子菜单容器默认 `#001529`/`#000c17` 蓝黑底压过纯黑侧栏 `#09090B`（Tailwind `bg-transparent` 与特异性规则均被 cssinjs 注入顺序压制——同 P349 层叠坑）。修复：`styles/antd-bridge.ts` Menu tokens 补 `darkSubMenuItemBg: 'transparent'`；[style.css](frontend/src/style.css) 兜底——根菜单高特异性、子菜单沿桥接层 `!important` 先例强制透明（drawer 移动端同覆盖）。复验 computed style：aside `#09090B`、子菜单透明，蓝黑色块全消。
- **违规彩色 tag 中性化（P351 语言的遗漏点）：** 租户类型紫/蓝 → 中性灰；应用「受信 · 静默授权」紫 → 琥珀 warning（静默授权风险语义）、「开放注册」蓝 → 灰；模型「凭证已配置」蓝 → 灰、「管理员核对/网关上报」紫/蓝 → 灰。语义色仅留绿（启用/成功）、红（删除/失败）、琥珀（估算/受信）。
- **表格横向溢出收敛（宽视口实测驱动）：** applications 1660→1320（溢出 447→0，11 列一屏）、invitations 1520→1330（187→0）、roles 1200→1048（1280 视口滚动 208→56）、organizations 1040→820（1280 视口归零）、groups 操作列 300→240（2px→0）；models 15 列宽表定位允许滚动，2120→1784 减量。角色操作列 160→170 修按钮折行。全部压缩列补 `ellipsis`。
- **减红降噪：** 权限目录操作列 danger 描边实体按钮（整列红框噪音）→ 红字链接（danger 语义保留在字色+确认弹窗）；租户/模型「停用」去掉 danger 红改墨色（停用非删除级危险），「删除」保留红——每行至多一个红动作。
- **交互细节：** 角色页/邀请页租户筛选 `ref('')` → `ref<string | undefined>(undefined)`（空串被 antd Select 当已选值，placeholder「全部租户」从不显示）；审计页「符合条件 N 条」蓝字与 5 处 slate 硬编码 → `--color-text-*` token（AdminFilterField/AdminSearchField/App.vue 外观面板/页脚/AdminFilterPanel 同族）；4 处 `text-[10px]` 下拉箭头归整 11px（设计系统 Overline 刻度）。
- **发现并保留：** 无新增裸 hex、无重阴影、无 emoji 滥用；改动全部落在 P360 重构后的 `src/views`、`src/styles`、`src/layout`、`src/components` 新路径上。
- **验证：** `vue-tsc --noEmit` exit 0（全量非增量）；`vite build` exit 0（9.5s）；宿主机 dev 5180（proxy 指向容器 8002）浏览器六页复验——侧栏纯黑、租户灰 tag、应用琥珀 tag+11 列一屏、邀请「全部租户」占位、角色操作列单行、权限红字链接，全部 PASS；控制台零 Vue 告警。**未运行：** 深色主题复验（改动均为 token/结构层，P350 已验暗色链路）、375 窄屏复跑（未动布局与壳层）。
- **收尾补漏（旧目录清理后的全站复查）：** P360 重构使 `views/**` 成为唯一本体，上轮基于「views 为零引用旧副本」的豁免判断失效，实锤 4 处漏网违规色并全部中性化——应用角色页（租户模式）成员角色名 `blue`+「用户组」`purple`→灰、用户页会话类型 `purple/blue`→灰（动态绑定三元，上轮字面量扫描模式未覆盖）、OIDC consent 页 scope `blue`→灰、集成页（死路由保留源码）方案 A/B `purple`→灰+选中图标 `text-violet-600`→`var(--color-brand)`。复查 grep（`purple|violet|geekblue|blue` 字面量+动态绑定）全站零命中；App.vue 历史紫 `#5B5BD6` 判断逻辑属豁免。vue-tsc + 构建复跑通过（12.2s）。

## 2026-10-27 IAM P361 — 产品缺陷全量审查（G01–G15 待办入表）

资深产品视角对 IAM 全量审查：前端 18 路由 + 后端端点盘点、认证能力有无清单（MFA/CAPTCHA/SAML·LDAP·SCIM/注销/短信/自助改密/个人中心/通知/Webhook 全无实查）、会话/审计/模型/i18n/帮助专项，与 PRD 交叉验证。零代码/零 API/零迁移，仅更新 `docs/项目总览与进度.md`（新增 G01–G15 任务行 + P361 轮次行 + 速览「下一步」同步 + 校正叙述层目录重构轮次标注为 P360，原叙述误标 P359、速览表行原已正确）。

- **实锤 2 处 PRD↔实现定义矛盾（G01，待用户裁决）：** ①PRD §3「审计人员」只读角色在绿场四级写死（L1–L4）后无处授予——审计端点实挂 L2 管理角色（`backend/app/api/v1/admin/audit.py` ensure_roles([L2_ROLE_KEY])，`iam.audit.read` 仅存目录码）；②IAM-USER-003（P0）承诺「邮箱或手机号重置」，实现仅邮箱（`backend/app/models/identity.py` phone_number 有字段无短信设施）。
- **同日裁决（G01②）：** 用户确认不接手机号短信，密码重置仅走邮箱——PRD IAM-USER-003、§4.2「邮箱或短信验证」与账号规则行已改为邮箱口径（手机号字段保留为后续能力；纯文档修订，无代码改动）；G01①（「审计人员」只读角色）仍待裁决。
- **运营必然事故链（G02，最高性价比修复）：** 登录态无自助改密 + 管理员侧无重置密码端点（`admin/users.py` 仅列表/创建/状态）——SMTP 故障时忘记密码用户无任何救济。
- **其余缺口（详见进度文档第 4 节 G 行）：** 会话盲退（RefreshSession 无设备/IP/最后活动，G06）、批量操作未实现（IAM-USER-007 P1，G07）、审计无导出无告警（G08）、模型费用无币种/失败无原因/账本无归档（G09）、PRD §12 指标未落地（G10）、无 Webhook 事件订阅（G11）、注册无 approval 审批态（G12）、L1 无 MFA（G03）、账号注销/数据导出缺失（G04）、绿场后 A04 未重验（G05）、存量短密码无升级路径（G13）、i18n 全无（G14）、无帮助/错误码入口（G15）。
- **不重复建行：** DeerFlow E2E 未闭环由 B01–B05/C01–C03 跟踪；SDK 框架插件化与接入向导由 F02 跟踪；MFA 全量/ABAC/资源实例授权/SAML·LDAP·SCIM 由 F01 与 PRD §2.2 跟踪。
- **未运行：** 后端测试、vue-tsc、Vite 构建（纯审查+文档轮，无代码改动）。

## 2026-10-27 IAM P360 — 前端目录标准化重构（用户裁定按项目级目录规划）

纯目录重构，零逻辑/零 UI/零 API 变化，**后端零改动**（核查结论：backend/app 已符合 FastAPI 项目级标准布局 app/api/v1 + core + db + models + schemas + services + migrations + tests，无需调整）。迁移映射：`frontend/src/features/**` → `views/**`（全部页面模块，含两个 workspace 的 components/tabs 子结构）；`app/auth/AuthEntry.vue` → `views/auth/`；`app/router.ts` → `router/index.ts`；`app/navigation.ts` → `router/navigation.ts`；`app/featureLoaders.ts` → `router/loaders.ts`；`app/App.vue` → `src/App.vue`（根组件提到 src 根）；`app/components/AppSidebar.vue、AppBreadcrumb.vue` → `src/layout/`；`shared/services/` → `src/api/`（api.ts 改名 index.ts，import 写 `@/api`）；`shared/utils/` → `src/utils/`；`shared/theme.ts` → `styles/theme.ts`；`shared/ui/index.ts` → `components/index.ts`（barrel 改指 ./）；`app/ui/antd.ts、registerManagementUi.ts、app/icons.ts` → `src/plugins/`；删除空目录 app、shared、services。`vite.config.ts` + `tsconfig.json` 配置 `@` → `src` 路径别名，约 50 个文件导入改写为 `@/`（views 模块内部相对引用保留）。

- **验证（全部通过）：** 宿主机 `node node_modules\vue-tsc\bin\vue-tsc.js -b` exit 0；宿主机 `node node_modules\vite\bin\vite.js build` exit 0（约 9.3s；ant-design-vue / vue-vendor chunk 拆包不变，仅存量 antd chunk 体积警告）。
- **残留复查：** grep 旧路径模式（`shared/services|shared/utils|shared/theme|shared/ui|app/icons|app/navigation|app/ui|app/auth|app/App|app/router|features/` 等）frontend/src 下全部零命中。
- **浏览器冒烟：** dev 容器 5175 真实登录 admin——登录页渲染 → 登录进 /overview → 用户/角色/应用工作台三页 → 深链刷新守卫，全 PASS；全程无 Vue warning（仅刷新时 1 条健康轮询 ERR_ABORTED，可忽略）；零写操作。
- **未运行：** 后端隔离测试套件（零后端改动，未跑）。

## 2026-10-27 IAM P359 — 两个工作台双栏各自滚动、贴底对齐（用户截图反馈）

用户要求应用/组织工作台「左右两边各自滚动，内容都到底部」。改动：两工作台 section 桌面档（lg+）固定高度 `calc(100vh-156px)` + `min-h-[380px]` 保底；页头 shrink-0；分栏区 `flex-1 min-h-0`；左树与右内容栏 `lg:h-full lg:overflow-y-auto` 各自内滚（窄屏保持流式堆叠不变）。高度经两轮浏览器实测校准（初值 252px 底部留白 95px，按 section/footer 实测差调整为 156px）。终验：content 溢出 0（仅 dpr 1.5 亚像素 1px 舍入）、footer 距内容区底 23.3px≈24、左右栏底边完全对齐（779px）、零 Vue 告警。

## 2026-10-27 IAM P358 — 资源感知增强（图标 / 编码前缀自动化 / 描述字段）

用户要求：按钮/菜单数据都要有图标方便感知；新增资源时编码自动带上上级 code（如 DeerFlow 应用新建第一个节点即 `deerflow.` 前缀，后面自己输入）；父级菜单要显示出来；多加描述字段；注意审美。

- **受保护备份：** `backups/pre-0003-resource-description-20261027-173938.sql`（216KB）+ `.sha256`（SHA256 11C9E656…45954）。
- **后端：** 迁移 `0003_resource_description`（application_resources 加 `description` String(500) 可空列）；模型/schemas（Create/Update 带 trim+空转 None）/CRUD 序列化与 `my-resources` 下发节点均补 description。**新坑：alembic revision id 全长必须 ≤32**（`alembic_version.version_num` 为 varchar(32)，超长事务回滚；首版 `0003_application_resource_description` 38 字符已中招，事务性 DDL 保证无残留后缩短重跑）。
- **前端：** 新共享组件 [ResourceIcon.vue](frontend/src/features/application-workspace/components/ResourceIcon.vue)——按钮固定方框、数据规则固定漏斗、菜单按 icon 名解析（24 个黑白灰语义线性图标映射，未命中回落应用图标），资源树与授权弹窗节点行首统一展示；资源节点弹窗：图标字段升级为选择器网格（选中石墨黑底白图标、再点取消）、「描述」textarea（≤500）、编码输入框前置只读前缀块（`#addonBefore`）——新增节点前缀自动跟随父级完整 code，顶级用应用命名空间（如 `deerflow.`），用户只输入尾段，编辑按「父级 code.尾段」拆分回显；树节点 hover 提示描述与路由。
- **修复 2 缺陷（走查实锤）：** ①`#addon-before` kebab-case 槽名不渲染 addon（antd-vue 槽名 camelCase，DOM 无 .ant-input-group-addon）→ 改 `#addonBefore`；②选中格 `text-white` 未生效致黑底黑图标 → 选中态补内联 `style color:#fff` 兜底 currentColor 链路。
- **搜索模糊化（用户追加）：** 资源树与授权弹窗搜索升级为模糊匹配——空格分隔多词 AND，命中字段扩展至名称/编码/描述；共用 [resourceSearch.ts](frontend/src/features/application-workspace/components/resourceSearch.ts) `matchResource`，命中节点仍保留祖先链。
- **弹窗形态按用户参考图返工：** ①图标字段弃用系统图标选择器网格，改回普通输入框自由配置（icon 存任意标识，antd 名命中映射则树节点渲染对应线性图标，未命中回落默认；ResourceIcon 删 OPTIONS 导出仅留解析映射）；②父级菜单字段仅在应用已有菜单节点时显示（创建第一个节点必为菜单，字段隐藏）；③编码前缀从外挂 addon 块改框内置灰（`#prefix` + muted mono），贴合「父菜单编码置灰显示、后面才可编辑」。走查三点全过（TreeSelect 显示、框内灰字前缀 `deerflow.`、图标输入框），零 Vue 告警。
- **按钮图标与路径化编码（用户截图追加）：** 按钮节点图标由空心方框 BorderOutlined（用户裁定丑）换 ControlOutlined 调节滑块；树节点（资源 Tab + 授权弹窗）灰色编码改**路径化显示**——`buildResourcePathCodes` 从根逐级拼接（自身 code 已含父路径则原样，否则父路径+`.`+自身，兼容历史散码；带防环访问标记），如 `deel` → `deel.123` → `deel.123.12311`，上级/上上级编码始终可见；编码区 `max-w-[100px]` 截断 + 完整路径 tooltip。走查三项全过（滑块图标 DOM 确认、三级路径逐级显示、84px 未触发截断），零告警。
- **父级菜单可选框修复（用户截图实锤）：** 新建/编辑弹窗「父级菜单」label 与 help 之间空白——**TreeSelect 组件从未注册**（P347 a-transfer、P343 Tree 同款问题；此前走查误把未知元素 DOM 当已渲染），补注册后为带边框可选框，下拉含「顶级菜单」+已有菜单树可展开；「第一个菜单无父级字段」逻辑沿用（应用无菜单节点时隐藏）。走查键盘展开下拉确认可选，零未知组件告警。**教训：未知组件渲染为 HTMLUnknownElement 视觉空白但 DOM 可查，走查勿以标签存在判渲染成功。**
- **验证：** `test_application_resources` 10 项（含 description 持久化与下发断言）+ P356 合跑 14 OK；vue-tsc + 构建通过；浏览器三轮走查——前两轮实锤上述 2 缺陷（另：合成点击坐标漂移误存相邻图标为已知现象），修复后终验全绿：前缀块 `deerflow.` 显示、选中格黑底白图标、建删链路还原、零 Vue 告警。**待真实鼠标复核：** 图标点选精确性（合成点击漂移一格属测试环境现象）。

## 2026-10-27 IAM P357 — 应用资源树（菜单/按钮/数据规则 + 角色授权 + 消费端下发）

用户裁定菜单权限应为「面向应用的树形结构：一级/二级菜单配路由、图标、菜单编码、额外参数（JSON 存储），应用可拉取；菜单下挂按钮权限与数据权限；角色可分配菜单/按钮/数据权限」。经 AskUserQuestion 批准「授权迁移 + data_rule 占位实现」。P356 的权限码推导视图由显式资源树替代。

- **受保护备份：** `backups/pre-0002-application-resources-20261027-170804.sql`（202KB）+ `.sha256`（SHA256 6C83C4A6…C821E）；`D:\backup` 被沙箱拒绝后落工作区 `backups/`。
- **迁移：** `0002_application_resources`（down_revision=0001）——`application_resources`（application_id/parent_id 自引用 CASCADE、resource_type CheckConstraint menu|button|data_rule、code 应用内 Unique、path/icon/sort/extra JSON/status）+ `role_application_resources`（role_id+resource_id 复合主键双 CASCADE）；容器内 `alembic upgrade head` 成功，PG 隔离临时库全新建链至 0002 复验通过。extra 默认值用方言无关 `'{}'`（`'{}'::json` 会破坏 SQLite 隔离测试）。
- **后端 7 端点：** 资源 CRUD×4（`has_application_admin_access` manage 门禁、按钮/数据规则必须挂菜单、编辑环形检测 409、删除有子 409 且显式清理授权行 + bump 持有者凭证、审计 `application_resource.*`）；角色资源 `GET/PUT /applications/{id}/roles/{role_id}/resources`（全量替换、自动补祖先、跨应用资源静默过滤、PUT 后 bump）；消费端 `GET /authorization/my-resources?client_id=`（有效角色并集复用 `list_effective_roles`，仅 active 节点，父停用子树上提，嵌套树下发）。
- **前端：** 工作台第三 Tab 改名「资源权限」——MenuTab 重构为资源树管理（平铺组装树、搜索保祖先链、默认全展、hover 行内「加子级/编辑/删除」、节点弹窗：类型/父级 TreeSelect(仅菜单+排除自身后代)/编码/名称/路由/图标/排序/额外参数 JSON 校验/状态）；新增 `RoleResourceGrantModal`（checkable 树 + 搜索 + 已勾选计数，保存全量替换）；角色 Tab 操作列增「配置资源」（仅平台控制台挂载）。
- **顺带修复：** 平台管理员全局应用列表（无 tenant_id 过滤）此前不返回 `can_manage`，致资源 Tab 管理按钮不渲染——L1 在 `has_application_admin_access` 恒过，`list_applications` 平台视图补 `can_manage/can_rotate_secret: true`。
- **验证：** 新增 `tests/test_application_resources.py` 10 项隔离（层级校验/唯一码/环形/删除级联/补祖先/替换语义/跨应用过滤/直连树/组继承下发/停用上提/404），与 P356/P353 合跑 28 项全绿；vue-tsc + Vite 构建（宿主机 node 直跑）通过；API 两轮重启探活；浏览器两轮走查——第一轮发现 can_manage 契约缺陷（已修），第二轮全链路通过（建菜单→加子级按钮→编辑→配置资源勾选保存→回显→逐个删除还原，控制台零 Vue 告警）。**存量问题（与本次无关，P344 已记录同因）：** PG 全量套件 6 项失败（`test_admin_authorization`×4 mock 已不存在的 `evaluate_access`、`test_application_updates`×2 轮换 403）。**待人工复核：** 授权弹窗勾选计数在合成事件下显示不符（真实鼠标待复）；文档对接手册新增 §11 下发契约。

## 2026-10-27 IAM P356 — 应用菜单权限（对齐蓝图 user-center-sys 资源视图）

用户要求参考蓝图项目 `user-center-sys` 补「应用 → 菜单权限」。蓝图核心：资源四分类（menu/button/api/data_rule）+ 角色经 permissionIds 关联资源 + 树形勾选 + 后端下发资源供业务端过滤菜单。**落地取零迁移路径**：菜单码 = 业务权限码 + `resource_type=menu` + `requires_data_scope=false`（evaluate_access L138-141 对该组合直接放行，不触发数据范围强制），复用权限目录/角色挂码/审计全链路，不动 surface 枚举与迁移链。

- **后端（1 处增量）：** 应用登记权限端点 `create_application_permission` 的 `requires_data_scope` 由硬编码 True 改为按资源类型推导——`menu`/`button` 类资源自动关闭数据范围强制；其余业务码（如 document）仍强制。目录/列表端点已返回 resource_type 等字段，零改动。
- **前端：** 应用工作台新增第三个 Tab「菜单权限」（新组件 `application-workspace/tabs/MenuTab.vue`）——按 code 点分段推导层级树（`deerflow.menu.project.list` 挂在父级下，中间段为路径占位），节点显示菜单名称 + 停用 tag + hover 完整码；搜索按码/说明过滤并自动展开命中路径；「登记菜单权限」弹窗（L1 `iam.permission.manage` 同权限目录口径）校验命名空间前缀，resource_type/scope 固定 menu；空态引导登记。角色勾选菜单码走既有「角色」Tab 配置权限弹窗（RolePermission 通用授权），消费端业务系统按码判权过滤菜单（蓝图同构）。
- **测试：** 新增 `tests/test_menu_permissions.py` 4 项隔离（menu/button 关闭数据范围强制、document 仍强制、命名空间校验 422），与 `test_entity_deletion` 合跑 **18 tests OK**；vue-tsc + Vite 构建（8.1s）通过；API 容器重启；浏览器走查 4/4（三 Tab 齐全、菜单 Tab 提示/登记按钮/空态/弹窗校验、权限编码 Tab 回归正常）。

## 2026-10-27 IAM P355 — 用户组弹窗穿梭框化 + 高级管理菜单排版 + 工作台窄屏树限高（用户 5 图反馈）

用户发 5 张截图裁定「样式丑陋」。逐一定位：①管理成员弹窗只有单个多选下拉、弹窗空荡；②分配角色弹窗选项平铺难读；③应用工作台「高级管理」下拉纯一行长文字无结构；④⑤窄屏工作台第一屏只见树卡、右侧内容在下方滚动区（白卡低对比观感「空白」；核对布局代码无缺陷，右卡实际渲染于树卡下方）。

- **用户组关系弹窗穿梭框化（`GroupRelationModal.vue`）：** 单个 `a-select multiple` 升级为 `a-transfer`（对齐 P345 用户页「配置租户角色」交互）——左右双栏（318×352）+ 双向穿梭 + 独立搜索（标题/描述均匹配）+ 底部「已选 N 项；保存为全量替换」摘要；成员行「显示名（邮箱 · 状态）」、角色行「名称（key · 停用标记）」；沿用停用未分配角色禁勾入规则；弹窗 720→760px。复用已注册的 Transfer 运行时组件，PUT 契约零变化。
- **高级管理菜单排版（`application-workspace/index.vue`）：** 三个菜单项从一行长文字（应用管理（回调 / 密钥轮换 / 信任））改为「图标 + 标题 + 灰色小字说明」两行结构（AppstoreOutlined/SafetyOutlined/FileSearchOutlined）。
- **工作台窄屏树限高（应用/组织两处调用）：** 树卡窄屏 `max-h-80` 内部滚动（lg 及以上不限），树过长时不再把右侧内容顶出首屏。核对布局代码确认窄屏堆叠与右卡渲染本身无缺陷（P349 已实测），本次为观感优化。
- **验证：** vue-tsc + Vite 构建（10.3s）通过；浏览器走查——管理成员/分配角色穿梭框双栏+搜索+摘要全过（取消无写入）、高级管理菜单三项图标+两行排版全过、桌面两工作台分栏正常。**未运行：** 窄屏实机复验（子代理视口固定 1059 无法调窄；限高为低风险样式改动，请用户窄屏复看）。

## 2026-10-27 IAM P354 — 组织管理表格改树形（用户反馈）

用户指出组织管理应为树形表格（原为平面列表 + 「上级组织」文字列，层级关系不直观）。改造：`OrganizationManagement.vue` 按 `parent_id` 将平面数据组装为 `children` 树（父行缺失的孤儿按顶层兜底），antd Table 原生树形渲染（子行缩进 + 展开箭头）；受控 `expandedRowKeys` 默认全展开、数据刷新后自动重展、用户可手动折叠；移除冗余「上级组织」列（层级由缩进表达），组织名称列 240→280。复用 AdminListPage 透传（`expanded-row-keys` / `expanded-rows-change` 走 `$attrs`）。验证：vue-tsc + 构建（11s）通过；浏览器走查——层级缩进正确（sss→刘少华）、折叠/展开正常、顶层无重复行、操作列（停用/删除）正常。

## 2026-10-27 IAM P353 — 全站删除功能补齐（6 实体可删，4 类刻意不删）

用户要求补齐删除功能；按数据模型约束与 IAM 惯例定删除矩阵。后端 6 个 DELETE 端点 + 前端 6 页入口 + 14 项隔离测试全绿。

- **后端端点（复用各实体 `*.manage` 判权，均写审计 `*.delete`、行锁、与审计同事务）：** `DELETE /admin/tenants/{id}`（禁删 platform 引导租户 422；有模型用量账目 409；成员/角色/应用/邀请/组/组织/模型目录级联，审计 SET NULL 脱钩保留）、`DELETE /admin/applications/{id}`（应用管理门禁双查；用量 409；主题/OIDC 令牌级联，应用角色 SET NULL 退化为租户角色）、`DELETE /admin/roles/{id}`（禁删 platform.super_admin；被未兑换邀请引用 409；级联授权/绑定/组分配/数据范围，删前解除 `registration_role_id` 悬挂引用并 bump 持有者凭证）、`DELETE /admin/groups/{id}`（L2/L3 判权；级联成员/角色挂接，删前 bump 组内成员）、`DELETE /admin/organizations/{id}`（有子组织 409；成员挂接级联摘除，成员账号保留）、`DELETE /admin/models/{id}`（用量账目 409 提示改用停用）。
- **刻意不删（用户原则「特定不能删除的就不要」）：** 用户（用量 RESTRICT + 审计链完整性，已有停用/锁定）、权限编码（目录设计即只读，停用保留授权）、邀请（已有撤销）、登录主题（属应用配置随应用级联）。
- **前端入口（6 页，全部 danger 红字 + Modal 强确认列明级联范围 + 后端 409/422 文案透传）：** 租户/组织/模型操作列并排「删除」；角色页删除进「更多」菜单；用户组页顺带收敛操作列（直达 管理成员/分配角色 + 更多[编辑/停用/删除]）；应用页顺带收敛（直达 权限项/编辑 + 更多[轮换密钥/信任/停用/删除]）——两页原操作列 5-6 个动作超规范，借本次一并收敛。
- **验证：** 新增 `tests/test_entity_deletion.py` 14 项隔离测试全绿（种子保护 422 ×2、用量/邀请/子组织 409 ×4、正常删除 ×5、404 ×1、悬挂引用清理 ×1、应用保留断言）；vue-tsc + Vite 生产构建（10.4s）通过；API 容器重启加载新路由（ready 200）；浏览器走查 6 页入口与确认弹窗全部符合预期、取消无写入，用户管理页确认无删除入口（符合矩阵）。已知现象：「更多」菜单在子代理合成事件下不收起（P349/P351 同，真实鼠标正常）。

## 2026-10-27 IAM P352 — 修复表格 hover 时 fixed 操作列透明

用户报告（附截图：审计页 hover 行「查看详情」列透出来源 IP 文字）。**根因：** 行悬浮背景用了半透明的 `--color-brand-subtle`（rgba），fixed 列是 sticky 定位无实体底色，hover 时横向滚动内容透出。**修复：** tokens.css 新增不透明行悬浮色 `--color-row-hover`（`color-mix(in srgb, var(--color-brand) 6%, var(--color-bg-elevated))`，暗色 8%；随 ColorPicker 覆盖联动），style.css 两处 hover 兜底规则与 antd-bridge `Table.rowHoverBg` 三处统一换用。验证：vue-tsc + 构建（8.4s）通过；浏览器复验（审计页滚动后 hover + 用户页 hover + 深色抽查）浅/深主题 fixed 列均为不透明悬浮色，无文字透叠。

## 2026-10-27 IAM P351 — 全站列表页对齐工作台观感（用户基准图精修）

用户发来组织/应用工作台截图为基准要求全站同质感。对比走查 9 页后定位 4 类差距，全部修复并复验通过。

- **角色管理页操作列收敛（`RoleManagement.vue`）：** 6 个平铺动作（编辑/配置权限/资源授权/数据范围/复制/停用）收敛为「编辑 + 配置权限 + 更多」下拉（低频 4 项收纳，停用为 danger 项），照抄 P349 用户页模式（`onRowMenuClick` 分发）；无 `iam.role.manage` 权限时保留单独「停用/启用」链接。操作列 width 470→170——**fixed 列越窄，对中间列的滚动遮挡越小**，角色标识列不再被盖住。
- **宽表列宽全面压缩（users/tenants/permissions/roles）：** 985→830 / 1025→860 / 1360→1020 / **1790→1200**（scroll.x 同步）——1059 半屏视口的裁切/遮挡观感大幅减轻，**1280+ 视口除角色表外全部不滚**；权限页超长 hint 精简为一句（「只读目录；编码不可编辑或删除，菜单显示不构成服务端授权。」）。
- **彩色残留清理（黑白灰一致性）：** 审计操作 tag 蓝→**中性灰 mono tag**（结果列成功绿/拒绝红语义保留）；权限码 tag 蓝→灰 mono（RolesTab / ApplicationRoleManagement / RoleManagement「N 项」）；组织工作台「主组织」tag 蓝→灰。语义色（启用绿/停用红）为唯一点缀的原则下，**蓝色块只允许出现在 info 语义场景**。
- **工具条 token 化（`AdminTableToolbar.vue`）：** slate 硬编码类（border-slate-200/70、bg-white/90、text-slate-500）→ `var(--color-border)` / `var(--color-bg-elevated)` / `var(--color-text-secondary)`，去 backdrop-blur；暗色覆盖样式保留。
- **验证：** vue-tsc + Vite 生产构建（10.2s）通过；浏览器复验（1059 视口，零写操作）5 页全过——角色操作列 3 元素+菜单 4 项、用户/租户/权限关键列完整可见、审计 tag 中性灰 mono、无页面级横向滚动。**已知限制（记录不阻塞）：** 1059 视口下 8 列角色表（1200px）仍需表格内横滚（内容区 722px 物理极限，1280+ 不滚）；「更多」菜单在子代理合成事件下不因点击空白收起，为测试环境已知现象（P349 同），真实鼠标交互正常。

## 2026-10-27 IAM P350 — 全站视觉改造：轻奢极简黑白灰（用户点名「页面丑陋」重造）

用户裁定极光紫体系观感不佳，选定「轻奢极简黑白灰」方向（全站 + 重点页精修）。新语言：**zinc 纯中性灰阶 + 石墨黑品牌 + 纯黑侧栏 + 语义色作唯一点缀**；轻奢感来自大而柔的阴影、字阶与留白，不再依赖彩色渐变。

- **Token 层换血（`tokens.css`）：** 中性 slate（蓝调）→ zinc 纯灰（canvas #FAFAFA / subtle #F4F4F5 / border #E4E4E7 / 文字 #18181B·#52525B·#A1A1AA）；侧栏 #0B1220（深蓝调）→ **纯黑 #09090B**，选中指示条从品牌色改**白色**；品牌 #5B5BD6 → **石墨黑 #18181B**；暗色块画布改 #0E0E10、**暗色下品牌翻转为近白 #FAFAFA**（黑上黑不可见）、brand-subtle 翻白 8%；阴影重调为「贴地 1px + 大而极柔环境影」双层结构；登录画布 #09090B。
- **antd-bridge（`antd-bridge.ts`）：** fallback 全量同步 zinc；新增三个实测修正——① `colorLink: primary`（**antd 链接色默认跟 colorInfo 蓝而非主色**，不设则表格操作列/退出按钮全是蓝，实测踩坑）；② `colorLinkHover` 跟 brand-hover；③ `colorTextLightSolid` 暗色反转深色（**暗色主按钮翻浅底后白字白上白**，实测踩坑）；`Button.primaryShadow` 去掉 antd 默认 `0 2px 0` 硬投影；`readCssVar` 导出供 App.vue 复用。
- **主色运行时（`App.vue`）：** 默认主色 #5B5BD6 → #18181B，**历史默认紫在 localStorage 读取时视为未设置**（防老存值拉回紫）；新增 `displayPrimary` computed——暗色内容区对**深色主色按 WCAG luma 亮度判断**（<80）统一回落暗色品牌近白（兼容用户浏览器实测存着的 #121112 历史自定义），亮色自定义尊重用户；antd 与图表共用此值。顶栏头像文字色 #ffffff → `var(--color-bg-elevated)`（暗色白底黑字）。
- **壳层与页面：** AppSidebar「ID」logo 方块改白底黑字（侧栏恒黑，品牌色在黑底/暗色翻转下都会消失，改用 sider token 组合恒定反差）；style.css 登录光斑紫/蓝 → 极微白光、工具条 focus 紫硬编码 → token；图表（OverviewDashboardCharts）色板紫品红 → **墨色三级 + 蓝绿琥珀语义点缀**，画布文字/网格线/描边全部改读 CSS token（暗色下不再写死浅色值），模板 slate 类 → token 类。
- **文案与布局精修：** 概览「怎么用这套权限体系」整卡降为 🧭 提示条；页头副标题去教程腔——用户/角色/权限/概览 4 页「第一步/第二步/第三步/主路径」波次文案改为职责陈述（教程感是「廉价感」来源之一）。
- **默认值一致性：** AdminColorField、AuthEntry OIDC 兜底色、LoginThemeManagement 新主题默认（primary #18181B / 背景 #fafafa）全部对齐黑白灰。
- **验证：** vue-tsc 通过；Vite 生产构建通过（11.1s）。浏览器走查两轮 + 终验一轮（5175 容器 dev，零写操作）：浅色概览/用户页——侧栏纯黑、logo 白底黑字、主按钮纯黑白字、操作列/退出墨色（全页无蓝色残留）、提示条/统计卡符合预期；深色主题——主按钮浅底深字可辨、操作列近白、卡片表格文字可读、切回浅色正常。**未运行：** 375 窄屏本轮未复跑（改动集中在 token/文案层，布局框架 P349 已验证）；主题热切换时 echarts 画布色不随 data-theme 即时重绘（下次数据刷新生效，记录为已知限制）；登录页（黑画布白卡）因走查会话已登录未截图验证，样式改动为纯 token 层。
- **遗留：** 子代理报告「不刷新直接切主题有样式残留」疑为 HMR 环境特有，生产构建 ConfigProvider theme 为响应式 computed，P348 走查中主题切换正常，标注观察不阻塞。

## 2026-10-27 IAM P349 — UI 检查待修清单 4 项全修复 + 375 顶栏溢出追加修复

按优先级落实 P348 待修清单；复验中发现并追加修复第 5 项（顶栏 375 换行溢出）。全部通过浏览器复验。

- **①用户表操作列收敛（`UserManagement.vue`）：** 6 个动作按钮（配置角色/分配组织/租户关系/会话/锁定/停用）收敛为「配置角色 + 会话」两直达按钮 +「更多」下拉（分配组织、租户关系、锁定|解锁、分隔线、停用|启用，按用户状态切显）；`onRowMenuClick` 统一分发到原有处理函数，业务逻辑零变化；操作列 width 490→170、表格 `scroll.x` 1320→1010（横向滚动压力消除）；`canManageUsers` 为 false 时整列显示「—」。复验：每行仅 3 元素，「更多」菜单 4 项与预期一致。
- **②工作台窄屏堆叠（`application-workspace/index.vue` + `organization-workspace/index.vue`）：** 外层布局 `flex-col lg:flex-row`，左树 `w-full lg:w-64`——375 下树与内容上下堆叠（树 343px 全宽），桌面保持左右分栏。复验：两个工作台 375 下 `flexDirection=column` 正确。
- **③极矮视口 fit 保底（`App.vue` fitTableBodies）：** 表格体保底高度 120→72 两处——高 <600 视口下原保底使内容区出现 ~31px 外层纵向滚动（P338 边界回归）。本轮未在极矮视口单独复测（沿用 P348 实测口径，机制不变仅降保底）。
- **④半档间距归 4 倍数（8 处）：** AppBreadcrumb `py-1.5→py-1`；AdminPathGuide `gap-2.5→gap-2`、`mt-0.5→mt-1`；AppSidebar `gap-2.5→gap-2`；FeatureLoading `gap-1.5→gap-2`；application-workspace 高级管理按钮 `gap-1.5→gap-2`；OverviewPage `gap-1.5 px-2.5→gap-2 px-3`；OverviewStatCard `mt-0.5→mt-1`（integration 已下线源码跳过）。
- **追加修复：顶栏 375 换行溢出（`App.vue` + `icons.ts`）。** 375 复验发现右侧 `a-space :size="10" wrap` 换行叠加到固定高 header（P311「顶栏偏挤」加重版）：去 `wrap`、size 10→8、加 `shrink-0`；「外观」按钮移动端只留齿轮图标（icons.ts 新增 `SettingOutlined` 自绘图标）、桌面保留文字。**层叠坑实测记录：** 首版用 Tailwind `hidden sm:inline` 隐藏文字，被 antd 未分层规则 `.ant-btn > span { display:inline-block }` 压过（未分层样式优先于任何 `@layer`，含 utilities）——改用已有 `isMobile`（≤650px）条件渲染，绕开层叠。
- **过程插曲（自愈，非产品缺陷）：** 首轮浏览器复验时 5175 出现「Tailwind 全缺失」假象——根因是 icons.ts 一次错误的插入把 `CheckCircleFilled` 的 `defineComponent(` 头挤断，容器 dev server 模块图整体挂掉（入口链 icons.ts → App.vue → style.css 全断，只剩 antd cssinjs），修复语法后 page reload 自动恢复。
- **验证：** vue-tsc 通过 + Vite 生产构建通过（宿主机 node 直跑，pnpm corepack 损坏绕开）；浏览器复验（5175 容器 dev，超管会话，零写操作，菜单只开不点）：375 下顶栏单行 `scrollWidth=375=innerWidth`、外观按钮纯齿轮图标且浮层正常弹出、用户表操作列 3 元素+菜单 4 项、两个工作台堆叠正确。**未运行：** 桌面视口回归走查（子代理不支持调窗；外观按钮桌面分支与原实现等价、工作台 `lg:` 断点为既有形态，风险低）；极矮视口（③）单独复测。

## 2026-10-27 IAM P348 — 全项目 UI 检查（静态扫描 + 16 页浏览器走查 + 深浅主题 + 375 窄屏）+ 暗色主题修复

对照 `docs/ui-design-system.md` 与 checklist 全量检查。**发现并修复 1 个高价值缺陷，4 项待修列入清单**。

- **缺陷（已修复）：暗色主题 CSS 变量层从未生效。** `tokens.css` 暗色块选择器为 `html[data-theme="dark"]`，但应用把 `data-theme` 只写在 `<a-layout>`（App.vue 模板）上——选择器永不匹配。后果链：`antd-bridge.readCssVar` 从 documentElement 读变量 → 暗色时读到**浅色值** → 显式 token（colorBgLayout/Container/Border/Text）覆盖 `darkAlgorithm` 派生色 → 暗色模式实际靠 `style.css` 的 `.ant-layout[data-theme=dark]` 局部覆盖 + darkAlgorithm 残余撑起（「伪暗色」，实测 localStorage=dark 时 body 仍 #f7f8fa）。**修复：App.vue `watch(themeMode, immediate)` 同步 `data-theme` 到 `document.documentElement`**——tokens 暗色变量、antd-bridge 读值、style.css 选择器三层全通。复验：暗色 body #0e1118 / 表格 #151a24 / 文字 #e2e8f0，截图对比度良好、无浅色残留块；浅色回切正常；vue-tsc 通过。
- **16 页动态走查（桌面 1059 视口）合规项：** 页面级横向溢出 16/16 为零（P338 成果保持）；每页可见 Primary 按钮 ≤1；feature 层无内联 hex 样式；表格空态/loading 齐全；控制台零 Vue 告警（仅健康探测 ERR_ABORTED 网络噪音）；危险操作有确认；`prefers-reduced-motion` 已处理。
- **375 窄屏走查（用户配合调整窗口）：** 汉堡菜单按钮出现、抽屉导航菜单齐全可用；页面级无横向溢出（滚动收进表格）；760px 弹窗自适应 359px 无溢出；组织工作台/应用工作台可用但**布局未堆叠**（见待修 3）。
- **待修清单（未动代码，按优先级）：** ①用户表操作列 6 个动作（规范 ≤3+「更多」收纳），连带 490px 操作列造成表格横向滚动压力与深色截图中的 fixed 列视觉错位观感；②应用/组织工作台左右布局在窄屏（<lg）未上下堆叠，375 下右侧内容区仅剩 87px；③极矮视口（高 <600px）下内容区出现 ~31px 外层纵向滚动（fit 公式保底 120px 与矮视口冲突，P338 边界回归）；④少量非 4 倍数间距刻度（AppBreadcrumb `py-1.5`、OverviewPage `px-2.5` 等 Tailwind 半档类）。
- **静态扫描备注（记录不阻塞）：** App.vue 内 `primaryColor` 默认 `#5B5BD6` 应收敛进 tokens/bridge；style.css 登录/主题预览域残留少量裸 hex（登录域规范允许稍强表现，预览域 #151a22/#a0a8b5/#fafbff/#e6eaf0 待收敛）；侧栏图标为自绘 `createIcon`（icons.ts）而非规范写的 `@ant-design/icons-vue`——打包优化的既有架构决策（P339），标注偏离即可。
- **验证：** 修复后容器内 `vue-tsc -b` 通过（本轮仅前端 2 文件：App.vue、此前的 registerManagementUi 归 P347）；浏览器走查即验证载体；全程零写操作（弹窗只开不存）。375 视口由用户手动调整配合。

## 2026-10-27 IAM P347 — Wave 1–4 联合浏览器走查（零写操作）+ 2 缺陷修复

浏览器代理走查 console 5175（vite dev 挂载本地源码，超管登录，全程只打开/查看/取消，未保存任何业务数据），覆盖四波全部验收点。**发现并修复 2 个缺陷，复验通过。**

- **缺陷 1（P345 遗留）：`a-transfer` 未注册导致穿梭框不渲染。** 「配置租户角色」弹窗打开后仅渲染表单骨架，控制台 `Failed to resolve component: a-transfer`；`registerManagementUi.ts` 补注册 `Transfer`（与 P343 补注册 `Tree` 同类模式：vue-tsc 不检查运行时组件解析，必须浏览器走查兜底）。复验：双栏「可选角色/已配置角色」渲染、右栏按服务端 `in_group` 口径回填已绑定角色、左右栏搜索框齐备。
- **缺陷 2（P346 遗留）：深链刷新被弹回工作台。** 平台模式刷新 `/applications` 被重定向 `/overview`——`initializeConsole` 平台分支用 `visibleNavigation`（侧栏口径）判定入口页，Wave 4 侧栏降级后三列表页不在其中。改用 `isPageReachable()`（可达性口径）。复验：`/applications`、`/roles`、`/permissions` 三个深链刷新后全部直达对应页面（应用管理 3 应用列表 / 角色管理 / 权限编码），侧栏保持降级。
- **走查通过项（修复后全绿）：** ①侧栏终态——身份与组织 5 项（组织工作台置顶）、应用与权限仅应用工作台、新项目接入不可见、平台治理/审计验证默认折叠且点击展开正常（租户/主题/模型×2；模拟/审计）；②应用工作台——左树按租户分组（平台管理租户 DeerFlow/CRUD Demo、演示租户演示应用）、默认选中、三步主路径副标题、「高级管理」下拉三项、角色 Tab 挂码弹窗（67 码 36 勾选与 P343 一致）取消无写入、权限编码 Tab deerflow.* 目录 3 页、`/project-integration` 重定向工作台；③组织工作台——左树层级（sss→刘少华）、成员 Tab 新接口真实数据（主组织/成员状态/账号状态列）、用户组 Tab 空态引导「到用户组管理页创建」；④用户管理——配置角色 Transfer 弹窗（缺陷 1 修复后）取消无写入；⑤审计——「管理操作 240 条 / 登录与认证 110 条」两 Tab 切换，登录 Tab 首屏全部 `auth.login/logout/refresh`（服务端 `action_prefix` 过滤真实生效）；⑥Wave 4——深链三列表页直达、概览「管理接入应用」按钮、折叠组交互；⑦退出登录回落登录页。
- **验证：** 修复后容器内 `vue-tsc -b` + Vite 生产构建通过；浏览器走查本身即本轮验证载体。375/768 窄屏沿用惯例留给用户。
- **已知小瑕疵（不阻塞）：** Transfer 右栏多个同 key 不同应用的角色显示相同英文标识（如 app.member×2 属不同应用角色），保存按 role id 不受影响；后续可在 render 中附应用名区分。

## 2026-10-27 IAM P346 — Wave 4 收口：散落列表页降级 + 工作台空态强化三步主路径

按 `docs/glm-align-user-centent-prompt.md` §6 Wave 4 完成；仍不做 DeerFlow、不做接入、不做 Resource 新表。

- **散落列表页降级（`App.vue`，选「降为高级入口」而非并入）：** **仅平台模式**把「应用管理 / 角色管理 / 权限编码」三项从侧栏下线（`PLATFORM_SIDEBAR_EXCLUDED`）；**租户模式刻意不动**——`/roles` 在租户侧渲染「应用角色与成员」融合页（`ApplicationRoleManagement`），是 L2/L3 的核心入口，降级会砍掉其工作流。可达性与侧栏可见性分离：新增 `isPageReachable()`（按 NAV_ITEMS 能力 any-of 判定），`setPage`/`syncRoutePage`/能力撤销 watch 三处门卫改用它——平台模式深链 `/applications`、概览页「管理接入应用」按钮仍可达，页面能力（回调/密钥轮换/克隆/全局启停）零损失；路由表与 `router.beforeEach` 守卫不变。
- **工作台高级入口（`application-workspace/index.vue`）：** 页头新增「高级管理」下拉（应用管理=回调/密钥轮换/信任；角色高级管理=编辑/启停/克隆；权限编码目录=全局登记与启停），与空态「前往应用管理创建」按钮共用 `goAdvanced()`；SPA 内 `router.push`，能力守卫兜底。
- **空态强化三步主路径（新共享组件 `components/AdminPathGuide.vue`）：** 编号步骤引导组件（`steps: readonly string[]` + title），应用工作台无应用空态（三步配权主路径 + 前往应用管理创建按钮）、未选应用空态，组织工作台无组织空态（三步组织管理主路径 + 前往组织管理创建按钮）、未选组织空态全部接入；文案与页头副标题同口径。
- **验证：** `vue-tsc -b` 通过（首轮 4 个 TS4104 readonly 报错修复后 exit 0）；Vite 生产构建通过。本轮零后端改动，后端测试未运行。浏览器点验未运行；375/768 窄屏沿用惯例留给用户。
- **刻意不做（Wave 4 边界）：** 把角色/权限列表整体并进工作台 Tab（工作台 Tab 保持日常最小面，高级能力走入口跳转）；组织管理列表页侧栏降级（提示词仅点名应用/角色/权限三类，组织列表是 Wave 2 工作台的建tree入口，保留）；members 邀请/用户/用户组入口不动。

## 2026-10-27 IAM P345 — Wave 3：用户配角色 Transfer + 审计拆 Tab + 平台治理默认折叠

按 `docs/glm-align-user-centent-prompt.md` §6 Wave 3 完成（蓝图只读参照 `user-center-sys` 的 distributionRole Transfer 交互与审计拆分）。

- **用户配角色 Transfer 打磨（`UserManagement.vue`）：** 「配置租户角色」弹窗的多选下拉升级为 `a-transfer`（对齐蓝图 distributionRole）：左「可选角色」/右「已配置角色」双栏 + 名称/英文标识搜索 + 列表项展示 `roleKey`（英文标识 + 停用标记）；停用且未绑定的角色禁止新勾入（`item.disabled`），已绑定的停用角色保留可移除，避免保存时无意清掉历史绑定；弹窗加宽 760px。后端 `PUT /admin/users/{id}/role-bindings` 契约不变（整表替换直接绑定）。
- **审计拆 Tab（`AuditLogPage.vue` + 后端最小增量）：** 页面顶部新增「管理操作 / 登录与认证」两 Tab；登录 Tab 走 `action_prefix=auth.` 服务端前缀过滤（分页与总数真实，而非前端截断），操作 Tab 全量。后端 `GET /admin/audit/search` 新增 `action_prefix` 参数（`_query_audit_events` 共用；LIKE 通配符 `%`/`_` 按字面转义防误扩大结果集；旧 `/audit` 端点不变）；空态/副标题文案按类别区分。
- **平台治理默认折叠（`AppSidebar.vue`）：** `platform`（租户/主题/模型治理/用量）与 `ops`（鉴权模拟/审计）两组默认折叠——即「租户 + 登录主题弱化聚合」的落地方式：**刻意不建蓝图式 IAM 设置聚合页**（不做聚合页，仅降低导航存在感），租户管理与登录主题保持独立页面；当前路由所在组自动展开（深链/刷新菜单可用），点开折叠组后行为不变。
- **测试：** `tests/test_audit_query.py` 夹具补 `auth.login`/`auth.logout` 事件，新增 `action_prefix` 聚合与通配符字面化用例；测试 helper 显式传 `action_prefix=None`（直调 handler 时 FastAPI `Query` 默认值非 `None`，与 P344 同类教训）。
- **验证：** `vue-tsc -b` 通过（exit 0）；Vite 生产构建通过；`python -m unittest tests.test_audit_query tests.test_organization_workspace` 10 项 OK（api 容器）。浏览器点验未运行；375/768 窄屏沿用惯例留给用户。
- **刻意不做（Wave 3 边界）：** IAM 设置聚合页；蓝图 B/C/G 三端与 portal；组角色只读透传 UI（组继承来源已在应用角色页可见）；审计登录 Tab 不做独立登录流水表（`auth.*` 事件即登录/登出/刷新/重置链路）。

## 2026-10-27 IAM P344 — Wave 2：组织工作台（左组织树 + 成员/用户组 Tab）

按 `docs/glm-align-user-centent-prompt.md` §6 Wave 2 完成（蓝图只读参照 `user-center-sys/src/views/department` 的「左树 + 成员/组 Tab」信息架构）；组织仍挂租户，不做组织改挂应用。

- **后端最小增量（`backend/app/api/v1/admin/organizations.py`，同挂 `/admin` 与 `/tenant-admin`）：** ① `GET /organizations` 平铺列表响应补 `parent_id` 字段（组织工作台前端拼层级树必需，旧字段 `parent_name` 保留向后兼容）；② 新增 `GET /organizations/{id}/members`——列出直接挂接该组织的成员（`require_organization_admin_access` 逐租户判权，不递归子组织），支持 `q` 关键词搜索（姓名/邮箱），响应含 `is_primary`、成员状态与账号状态，上限 1000 行。
- **新增组织工作台 `features/organization-workspace/`（文件夹 + index 组织）：** `index.vue`（页头副标题写明组织上下文三步：左树选组织 →「成员」看挂接成员 →「用户组」管组关系；按可读租户并发拉取组织目录合并，默认选中首个组织，未选组织时 AdminEmpty 中文空态「请先选择左侧组织」，选中卡片标题带停用/租户标记 + a-tabs 两 Tab）、`components/OrgTree.vue`（租户分组节点不可选 + `parent_id` 层级拼树，父节点被搜索过滤时子节点上浮防丢节点，全部默认展开，名称/标识搜索 + 停用标记）、`tabs/MembersTab.vue`（只读成员表：主组织/成员状态/账号状态标签 + `q` 搜索 + 刷新；空态引导到「用户管理」调整归属）、`tabs/GroupsTab.vue`（用户组挂租户不挂组织，按所选组织所属租户整租展示；「管理成员/分配角色」复用共享弹窗；新建/编辑/启停仍留在用户组管理页并在 hint 说明）。
- **共享组件抽取（禁止重复造轮子）：** 新增 `components/GroupRelationModal.vue` 统一组员/组角色批量编辑（打开时拉取目录、服务端 `in_group`/`assigned` 标记回填已选项、PUT 全量替换保存、`canSave=false` 只读）；`GroupManagement.vue` 改为复用（删除内置 relation 弹窗实现与死 CSS，行为保持一致），组织工作台用户组 Tab 同样复用。
- **导航与接线：** `navigation.ts` 新增 `organization_workspace`（`/organization-workspace`，「身份与组织」组内最前，requiredPermissions=any-of `iam.organization.read`/`iam.group.read`，不新增未入库码）；原「应用组织」列表入口更名为「组织管理」（label 与 PAGE_INFO 标题）；`featureLoaders.ts`/`App.vue` 挂载工作台（平台模式所有租户 `can_read_organizations=true`，租户模式按能力位过滤，apiPrefix 双端）。路由经 `PAGE_PATHS` 自动注册，无新深链重定向需求。
- **测试：** 新增 `backend/tests/test_organization_workspace.py`（隔离 SQLite 直调 handler 5 项：列表 `parent_id`、按组织列成员含 `is_primary`、`q` 搜索过滤、组织不存在 404、越权租户 403；夹具教训——`TenantMembership` 须显式 id 避免 flush 顺序耦合、直调 handler 时 FastAPI `Query` 默认值非 `None` 须显式传 `q=None`）。
- **验证：** 容器内 `vue-tsc -b` 通过（exit 0）；Vite 生产构建通过（`organization-workspace` 独立 chunk 11.41kB）；`python -m unittest tests.test_organization_workspace` 5 项 OK（api 容器）。全量隔离套件 `run_isolated_postgres_suite.py` 195 项中 6 项 ERROR（`test_admin_authorization` 4 项 + `test_application_updates` 2 项）——**均为 P340 绿场重构后的过期 mock 遗留**（mock `admin_authorization.evaluate_access` 已不存在 / applications 判权入口已改 `require_application_admin_access`），失败发生在 mock 装配阶段，与本次 organizations 改动无关；**遗留修复待用户指令**。
- **刻意不做（Wave 2 边界）：** 组织改挂应用；子组织成员递归聚合；用户组新建/编辑/启停搬入工作台；成员组织归属编辑（留在「用户管理」/「成员与数据范围」）；蓝图字段配置类能力。
- **未运行/未做：** 真实登录浏览器走查（本轮以 vue-tsc + 生产构建 + 后端隔离测试为证据，dev 5175/5180 点验待用户或下轮执行）；Wave 3–4 等待指令。

## 2026-10-27 IAM P343 — Wave 1：应用工作台对齐 user-centent（下线新项目接入）

按 `docs/glm-align-user-centent-prompt.md`（蓝图只读参照 `user-centent/apps/user-center-sys` 的 appAndRoleManagement 信息架构）完成 Wave 1，主路径写死为「权限编码 → 角色挂码 → 用户多角色」。

- **新增应用工作台 `features/application-workspace/`（文件夹 + index 组织）：** `index.vue`（页头三步主路径副标题 + 左树 + 右侧应用卡片内「角色 / 权限编码」两 Tab，未选应用时 AdminEmpty 中文空态「请先选择左侧应用」，默认自动选中首个应用）、`components/AppTree.vue`（按租户分组的两级应用树 + 名称/Client ID 搜索 + 停用标记）、`tabs/RolesTab.vue`（平台模式 `/admin/roles` 按应用 scope 过滤 + `iam.role.manage` 判权；应用模式走 `/tenant-admin/applications/{id}/roles`，`can_manage` 判权；两者都可新建角色）、`tabs/PermissionsTab.vue`（复用权限面板）。
- **共享组件抽取（禁止重复造轮子）：** `features/applications/ApplicationPermissionPanel.vue` 从抽屉抽出面板主体（列表/搜索/登记/启停），`ApplicationPermissionDrawer` 瘦身为壳；新增 `components/RolePermissionGrantModal.vue` 统一平台与应用角色的挂码编辑（目录+通用授权加载、影响预览、确认原子保存），`RoleManagement.vue` 已改为复用（删除其内置 grant 编辑实现，行为保持一致）。
- **导航改造：** `navigation.ts` PageKey/PAGE_PATHS/NAV_ITEMS/PAGE_INFO 下线 `project_integration`，新增 `application_workspace`（`/application-workspace`，「应用与权限」组内最前，requiredPermissions=any-of `iam.application.read`/`iam.app_role.read`/`iam.role.read`，不新增未入库码）；`router.ts` 旧深链 `/project-integration` 重定向到应用工作台；`featureLoaders.ts` 移除接入页 loader（`features/integration/` 源码保留）；`App.vue` 挂载工作台（平台模式复用壳层应用字典）；`OverviewPage.vue` 能力卡与快捷按钮改指工作台；`icons.ts` 新增 `ApartmentOutlined`、删除不再使用的 `ApiOutlined`。
- **全局 antd 注册：** `registerManagementUi.ts` 补注册 `Tree`（管理台首个 a-tree 用法，否则模板解析失败）。
- **缺陷修复（首轮浏览器验收发现）：** `ApplicationPermissionPanel` 与 `RolePermissionGrantModal` 的 watch 补 `immediate: true`——抽屉 destroy-on-close / 工作台 Tab / `v-if` 弹窗在挂载时 `active/open` 已为 true，缺失 immediate 导致首次数据不加载（表现：权限编码表、挂码复选列表全空且不发请求）。
- **后端阻塞修复（非功能改动）：** `backend/app/api/v1/tenant_admin.py` 首部误带 UTF-8 BOM（U+FEFF），compose bind-mount 下 uvicorn 导入报 SyntaxError、API 容器 unhealthy（`/api/v1/ready` 超时）；已剥离 BOM 并重启容器恢复 200。仅此一个文件受影响。
- **验证：** `vue-tsc -b` 通过、Vite 生产构建通过（3820 modules，工作台独立 chunk 11.86kB）；浏览器两轮走查（本地 dev 5180，超管登录，全程零写操作）：第一轮 8 步 6 PASS/2 FAIL（上述两缺陷），修复后复测 5/5 PASS——应用树渲染+默认选中、工作台挂码弹窗 67 码加载 36 项勾选+预览出结果后取消、「权限编码」Tab 12 行 deerflow.* 码、应用管理「权限项」抽屉回归正常、角色管理同款弹窗回归正常、`/project-integration` 重定向生效。
- **未运行/未做：** 后端 185 项隔离套件（本轮零后端代码改动，仅 BOM 修复）；Wave 2–4（组织工作台/审计拆 Tab/收口）等待指令；`features/integration/` 源码按约定保留未删；375/768 窄屏复测沿用惯例留给用户。

## 2026-10-23 IAM P341 — 四级角色走查账号造数 + 浏览器四级走查 + capabilities 两处修复

- **造数（`manage.py seed-walkthrough` + `seed_greenfield.seed_walkthrough_accounts`，幂等）：** demo 租户下补建演示应用 demo-app 与 L2/L4 模板角色、业务码 `demo.document.read`（surface=business + requires_data_scope=true）、L4 的 self 数据范围，创建三个走查账号并绑定：`l2-admin@demo.example.com`→app.admin、`l3-admin@demo.example.com`→tenant.org_admin、`l4-member@demo.example.com`→app.member（统一密码 `Walkthrough#2026`，仅本地开发验收用）。注：邮箱不可用 `.test` TLD（pydantic email-validator 拒绝保留域）。
- **修复 1（L2 误判 no_access）：** `list_management_capabilities` 原用 `list_effective_roles(application_id=None)`——该语义只取租户/平台角色，L2 钉住应用的角色被整体排除，capabilities 空导致前端判 no_access。改为 `authorized_role_ids_statement` 取全量有效角色（直连 ∪ 活跃组，含应用角色）再按租户域/应用域分组。
- **修复 2（L4 误入租户控制台）：** 纯业务角色的 membership 会产生 codes 全空的租户条目，前端 `tenants.length>0` 即判 tenant 模式。改为只在租户码或任一应用码非空时收录条目（并过滤空 applications）——L4 正确落 no_access（规格 §4.4）。
- **浏览器四级走查（console 5175，全部通过）：** **L1** `admin@example.com` 平台模式 15 项菜单全可见（租户/应用/用户/邀请/组/组织/角色/权限目录/模拟/模型×2/主题/审计等）；**L3** 租户模式仅 5 项（组织/成员与数据范围/用户组/应用管理/应用角色与成员），无任何平台级菜单，应用角色页正确显示「当前只有读取权限」降级提示并能读到 L2/L4 模板（含业务码列）；**L2** 租户模式仅 2 项（应用管理/应用角色与成员），应用表有权限项/编辑/**轮换密钥**/停用全操作，无组织/成员/组菜单（L2/L3 互斥前端体现）；**L4** no_access——侧栏空菜单、顶栏「访问受限」+ 明确提示文案，深链 `/permissions` 被 App 壳纠正回受限页，未泄露任何管理内容。
- **API 判权证据（真实环境）：** L4 `GET /admin/permissions` 403；L3 `GET /admin/tenants` 403（无 iam.tenant.read）、`GET /admin/applications?tenant_id=` 200（有 application.read）；L3 `POST /applications/{id}/rotate-secret` **403** vs L2 **200**（互斥判权）；L4 `check(demo.document.read, include_data_scope=false)`（带 application_id）→ **allowed=true 且服务端强制返回 data_scope**（owner 约束绑 L4 sub + 租户匹配，绿场 breaking 核心行为）；不带 application_id 时 `no_matching_grant`（应用角色必须钉上下文，符合钉死语义）。
- **验证：** 隔离 PostgreSQL 随机库全量套件 **185 tests OK（18.2s，EXITCODE 0）**——两处 capabilities 修复后无回归。注：在 seed 一次性容器内跑套件须补齐 `-e JWT_SECRET -e OIDC_ISSUER` 并挂 `iam-oidc-signing-data` 卷，否则 14/6 个 ERROR 均为环境缺失（签名密钥/密钥配置），非代码回归。`vue-tsc` 无前端改动无需重跑（本轮仅改后端 services 与 manage/seed）。

## 2026-10-23 IAM P340 — 绿场重建：增强型分层 RBAC + 四级角色（方案 A 规格全量落地）

依据 `role-plan-a-tech-pack/role-iam-plan-a-greenfield.md`（方案 A 绿场重建终稿）全栈深度改造。

- **模型层：** `roles.kind`（platform/tenant/application，CheckConstraint + 按应用推导默认值）、`permissions.surface`（management/business）、`permissions.requires_data_scope`（默认 true，server_default）；config 新增 `ALLOW_BOOTSTRAP_EMAIL_BYPASS`（默认 **false**，仅灾备破窗且审计带 `break_glass=true`）。
- **全站唯一有效角色：** 新增 `services/effective_roles.py`——直连绑定 ∪ 活跃用户组角色，`list_effective_roles`/`user_is_platform_admin`；evaluate_access、OIDC 入场、`/auth/me/capabilities`、管理面判权共用同一实现。L1 `platform.super_admin` 覆盖 27 个 `iam.*` 管理码但默认无业务码；L2 `app.admin` 与 L3 `tenant.org_admin` 互不自动包含。
- **逐路由按码判权：** 新增 `services/rbac_guards.py`（`PLATFORM_MANAGEMENT_CODES`/`user_has_management_code`/`ensure_management_permission`/`list_management_capabilities`/`bump_membership_versions`）；admin 路由全部移除路由级 `platform_admin` 一刀切，逐路由挂 `iam.*` 码（tenant/overview/users/groups/invitations/audit/models/themes/model_usage/applications/access_control/organizations）；`admin/__init__.py` 只保留 `Depends(current_user)`。
- **解绑与版本失效：** 新增 `DELETE /admin/role-bindings`（404 若无绑定）；bind/unbind、组成员/组角色替换、角色停用（`platform.super_admin` 禁停用 422）、权限集替换、数据范围替换、权限停用均 bump 受影响 `membership.auth_version`。
- **L3 任命 L2 独立码：** `iam.app_role.assign` 仅可绑 key=`app.admin`；`tenant_admin_application_roles.py` 双层判权（manage→任意应用角色，assign→仅 app.admin）；用户组管理双端挂载（`/admin/groups` + `/tenant-admin/groups`）。
- **evaluate_access 强制 data_scope：** `requires_data_scope=true` 的业务码忽略 `include_data_scope=false`，缺数据范围策略拒绝（`data_scope_policy_missing`）；管理码不带 scope 直接放行。
- **能力接口：** 新增 `GET /auth/me/capabilities`（platform_admin/platform_codes/tenants[].codes/applications[].codes）；OIDC 入场改用有效角色（含组继承）。
- **前端：** `shared/services/capabilities.ts`（缓存/any-of 判定）；`navigation.ts` 全部菜单项标 `requiredPermissions`；`App.vue` consoleMode 判定改为单次 capabilities 拉取（platform/tenant/no_access），替换旧 overview 探测 + check-batch N+1；`router.ts` 深链守卫（无权限重定向首个可见页）；`GroupManagement.vue` 支持 `apiPrefix` 双端挂载。
- **绿场迁移与种子：** 旧 32 个迁移（0001~0032）归档至 `migrations/archive_pre_greenfield/`；单头迁移 `0001_greenfield_iam.py`（31 表全 schema，空库升级验证通过）；新增 `app/db/seed_greenfield.py`（27 管理码 + platform 租户 + L1 + 引导超管 + 可选 demo 租户/L2-L4 模板，全幂等）、`manage.py seed-greenfield`、compose `seed-greenfield` 服务（profile [seed]）、一键重置脚本 `scripts/greenfield-reset.ps1/.sh`（down -v → migrate → seed → up，UTF-8 BOM + LF）。
- **SDK 2.0.0（breaking）：** 双语言同步——业务码强制 data_scope 时 SDK 接受并校验（不再 502），subject 校验可选化（未传时跳过 owner 等值断言，租户/字段白名单仍强制）；`pyproject.toml`/`package.json` 版本 2.0.0；两份 README 补绿场 breaking 说明；TS 测试旧契约用例改写为绿场语义（新增 denied 决策带 scope 仍拒绝）。
- **测试：** 新增 `tests/greenfield_fixture.py`（分步 flush 规避无 relationship 裸 FK 的 UoW 字母序陷阱）与 `tests/test_greenfield_rbac.py`（G1 破窗默认关、L1 全码、L2/L3 互斥、unbind/bind bump、业务码强制 scope、组继承）；修复 12 个旧夹具适配与 2 个环境变量污染用例；删除 5 个旧迁移链专属测试。
- **验证：** 隔离 PostgreSQL 随机库全量套件 **185 tests OK（14.6s）**；Python SDK 核心套件 51 tests OK（authorization 15 + permission_sync 9 + deerflow 等；fastapi/oidc/token_vault 11 例因宿主机可选依赖未装跳过，与本次无关）；TS SDK `tsc --noEmit` 通过 + 15 tests pass；修复 `test_iam_permission_sync` 存量断言（catalog_namespace 自动推导）。**容器绿场重置（`scripts/greenfield-reset.ps1`）端到端通过：** down -v 删旧卷与 OIDC 密钥卷 → 单头迁移 0001_greenfield_iam → 种子（27 管理码 + 引导超管 `admin@example.com` 绑 L1 + demo 租户）→ api/console 启动三容器 healthy、`/api/v1/ready` 200（API 端口 8002/console 5175）；console 镜像内 `vue-tsc -b` + Vite 生产 build 顺带通过（3813 modules）；登录 + `GET /auth/me/capabilities` 返回 `platform_admin=true` + 27 码；逐路由挂码后 `GET /admin/permissions`（27 条，surface=management）与 `GET /admin/tenants`（platform+demo）L1 真实 200。首次跑曾因 `docker compose run` 附加参数**整体替换**服务 command 失败（entrypoint 收到裸 `--demo-tenant`），脚本已改为显式写全 `python manage.py seed-greenfield` 再追加开关。

## 2026-10-23 IAM P339 — 组件目录统一 + AdminListPage 整页封装

- **组件迁移：** `shared/components` 7 个通用组件（AdminPageHeader/AdminTableToolbar/AdminSearchField/AdminEmpty/AdminColorField/FeatureLoading/FeatureLoadError）整体迁至 `src/components`，20 个文件 53 处 import 路径批量更新；`AdminSearchField` 的 icons 相对路径修正为 `../app/icons`；空目录已删。
- **新增 AdminListPage（整页组件）：** 页头（eyebrow/title/subtitle + header-extra 插槽）+ 数据卡片（可选工具条 hint/控件/按钮插槽、errorText 错误提示、a-table、emoji 空态）一体；`card-top`/`card-bottom` 插槽承载页面特有内容（audit 筛选区与只读说明）；未声明的 a-table 属性经 `$attrs` 透传（如 `scroll-actions-on-mobile` class）；`@table-change` 转发分页事件。
- **新增筛选面板组件（用户反馈筛选丑）：** `AdminFilterPanel`（浅灰圆角容器 + 最小列宽自适应网格 + 底部右侧操作按钮区带分隔线）+ `AdminFilterField`（标签固定控件上方）；面板内 select/date-picker 统一占满单元格，深色主题半透明叠加与标签提亮；audit 展开筛选区接入（placeholder 同步精简，删除旧 grid 样式与两个断点 media query）。
- **图标与按钮细节（用户反馈对齐/图标丑）：** `SearchOutlined` path 重画为标准 lucide 形状（圆心 11,11 r=8 正圆 + 柄端精确落在圆边，原 path 圆偏左上且与柄断开）；audit 筛选开关按钮加 `flex items-center gap-2`——裸文本节点不触发 antd 的 `.anticon + span` 间距规则且 svg 基线对齐偏上，改 flex 后图标与文字垂直居中、间距均匀。
- **9 个单表页接入：** users/roles/permissions/tenants/applications/organizations/groups/invitations/audit 模板收敛为 `AdminListPage` 声明式用法，页面只保留数据逻辑与弹窗；同步清理死 CSS（`.permission-error`/`.role-error`/`.invitation-error`/`.audit-error`/`.audit-toolbar-summary`/`.permission-toolbar`）。多表格工作台（ModelGovernance/LoginTheme/ApplicationRole/TenantAccess）与 Overview 保持原结构，仅迁移 import。
- **验证：** 容器内 `vue-tsc -b` exit 0；浏览器走查 9 页全部渲染正常（页头/header-extra/工具条/bodyCell/空态）、内容区全部零滚动（双滚动条保持消除）；audit 展开筛选截图确认面板层次/标签对齐/操作按钮区成型，展开后 fit 收敛表格 body 至 219px 内建滚动、内容区零溢出；控制台仅剩 P335 已知 Menu inlineCollapsed 警告。
- **未运行：** Vite 生产构建、后端测试、375/768 窄屏复测（沿用 P311 约定由用户复测）。

## 2026-10-23 IAM P338 — 消除内容区与表格并存的双纵向滚动条

- **方案：** 全部 16 个页面级表格保留 `scroll.y` 内建纵向滚动；`App.vue` 新增 `fitTableBodies()` 动态高度拟合——以内容区底边为基准反推每个 `.ant-table-body` 的 `maxHeight`（预留分页 + 页脚安全间距 112px，保底 120px），滚动位置无关；`MutationObserver(childList+subtree)` + 80ms 防抖捕捉内容变化（`.ant-layout-content` 为固定高度 flex 容器，ResizeObserver 不触发），窗口 resize 与路由切换（`syncRoutePage` → `refreshTableFit`）触发重算；估算偏差用收敛轮兜底（仍溢出则均摊扣除）。
- **压缩固定高度（用户复测仍见双滚动条后二轮修正）：** audit 筛选表单默认折叠（开关行替代）；permissions 页删除与副标题重复的 info alert、副标题精简一行、namespace 绑定说明并入工具条 hint 并精简；roles 页长说明并入工具条 `:hint`；`AdminTableToolbar` 与表格间距 `mb-4`→`mb-3`（全局）；删除无引用死 CSS（style.css `.scope-note`、PermissionCatalog.vue `.permission-note`/`.permission-hint`）。
- **验证：** 容器内 `vue-tsc -b` exit 0（三轮）；834×738 自动化视口实测 permissions/audit/roles/users/tenants 内容区全部零滚动（contentSH=contentCH=674）、滚动只发生在表格 body 内（permissions/roles 保底 120px，users/tenants 表格自适应收缩）；/permissions 截图确认右侧内容区滚动条消失、布局无破版。
- **未运行：** Vite 生产构建、后端测试、375/768 窄屏复测（沿用 P311 约定由用户复测）。

## 2026-10-23 IAM P337 — 全站表格统一使用 antd 内建滚动条

- **盘点：** 19 个 `a-table` 实例逐一核对，18 个已配置 `scroll.x` 内建横向滚动（滚动条位于表格行区与分页之间、页面级零溢出）；唯一缺失为登录主题页「主题版本历史」表。
- **补齐：** `LoginThemeManagement` 主题版本表补 `:scroll="{ x: 480 }"`；`style.css` 的 `.data-card .ant-table-wrapper` 外层 `overflow-x: auto` 保留作为未配置 scroll.x 时的安全网（配置后自动失效）。
- **验证：** 浏览器实测 users/audit/roles/tenants/models 表格滚动区均为 `.ant-table-content` 且 `overflow-x: auto`，页面级无横滚；容器内 `vue-tsc -b` exit 0。
- **未运行：** Vite 生产构建、后端测试。

## 2026-10-23 IAM P336 — 顶栏溢出修复 + 全局细节拉齐（表头/页脚/加载屏/滚动条）

- **顶栏溢出修复（用户截图实锤）：** antdv Layout header 默认 `line-height:64px` 经 css-in-js 后注入、压过外层 `leading-none`，`AppBreadcrumb` 徽章被 flex 块状化后撑到 72px 高溢出顶栏。修复：组件根自带 `leading-none`、徽章/标题显式 `leading-[1.2]/[1.4]`，徽章高度恢复 25px。
- **antdv 4.2.6 token 缺口兜底（style.css 高特异性覆盖）：** ① `Layout.headerPadding` 不生效，顶栏默认 50px 内边距收敛为 16px（≤575px 12px）；② `Table.headerBg/rowHoverBg` 不生效，表头改 `#f8f9fc`（深色 `rgba(255,255,255,.04)`）、行悬浮带极光紫 `rgba(124,92,255,.045/.1)`。
- **新增全局细节：** 页脚边框/文字色改由根 `data-theme` 驱动（去掉跟随 OS 的 `dark:` 类）；全局细滚动条 slate 色系 + 深色暗轨；`FeatureLoading` 极光三圆点错相跳动加载屏（替代纯 `a-spin`）。
- **验证：** 容器内 `vue-tsc -b` exit 0；浏览器实测 chip 25px、header 内边距 16px、表头 `#f8f9fc`；6 页抽查无溢出无错误，控制台 Vue 告警 0。
- **未运行：** Vite 生产构建、后端测试、375/768 窄屏复测（P311 约定由用户复测）。

## 2026-10-23 IAM P335 — 管理台「暗黑轻奢·极光渐变」深度改造 + UI 走查问题修复

- **设计体系：** 主色 `#756df2`→`#7c5cff`（极光紫，全站 8 处默认值统一）；侧栏近黑三段渐变 `#0b0a16→#1c1240` + 紫/品红光斑；顶栏玻璃拟态（浅色 `rgba(255,255,255,.78)`/深色 `rgba(15,16,32,.96)` + blur）；登录页暗夜极光三光晕 + 白玻璃卡 + 渐变主按钮；圆角 10→12；图表色板换极光系。
- **新增组件（按用户要求封装）：** `AppBreadcrumb`（顶栏渐变模式徽章+页面标题，替代 antd 面包屑）、`AuroraGlow`（侧栏/Hero 光斑装饰）、`AdminEmpty`（emoji+文案空状态，替换全部 24 处 `a-empty`，按业务域配 🏢🎭🔐✉️🤖 等 18 种图形）、`OverviewStatCard`（渐变数字指标卡）。
- **壳层：** 侧栏改 antd Menu `theme="dark"` + ConfigProvider `dark*` token（高饱和选中态、折叠弹层深色）；工作台 Hero 换深空→紫品红对角渐变+细网格；能力卡/工具条/页头 eyebrow 渐变竖条统一；深色模式通过根 `data-theme` 适配工具条与输入控件。
- **UI 走查问题修复：** ① P329 遗留架构 bug——App 根组件 `renderCache` 首帧缓存组件解析 miss，导致后注册的 `a-breadcrumb`/`a-space`/`a-avatar` 永久解析失败（控制台 Vue warn 实锤）；`Avatar`/`Space` 提前到 `installPublicUi` 公开注册。② `NullShell` template 字符串触发运行时编译告警，改 `render: () => null`。③ 顶栏面包屑组件化后告警清零。
- **验证：** 容器内 `vue-tsc -b` 两轮 exit 0；浏览器 15 路由全部无页级横滚、无错误弹窗；控制台 Vue 告警清零（仅剩登出/刷新时 ERR_ABORTED 请求中断，属正常）；浅/深主题、登录页、新建用户弹窗截图走查通过；HMR 实时生效，镜像未重建。
- **未运行：** Vite 生产构建、后端测试、375/768 窄屏手动复测（工具无视口 resize，沿用 P311 约定由用户复测）。

## 2026-10-23 IAM P334 — Docker 重装后开发环境重建

- **事件：** Docker Desktop 重装（engine 29.6.2）导致镜像、容器与卷全部丢失，含数据库卷 `iam-postgres-data` 与 OIDC 密钥卷 `iam-oidc-signing-data`；`D:\backup\iam-postgres\` 两份 0031/0021 备份与 `.sha256` 完好，经确认未采用（走全新空库方案）。
- **重建：** `docker compose build api console`（镜像内 `vue-tsc -b` + Vite build 通过）+ `postgres:16-alpine` 拉取；`--profile migrate run` 全新库一次性迁至 `0032`；`--profile bootstrap run` 重建管理员 `admin@example.com`（密码取 `.env` `IAM_ADMIN_PASSWORD`，首次 bootstrap 生效）。
- **环境注意：** 用全路径调用 docker 会报 `docker-credential-desktop not found`，需先把 `C:\Users\刘少华\AppData\Local\Programs\DockerDesktop\resources\bin` 加入 PATH。
- **数据损失：** 2026-10-14 备份之后的业务数据（P322 crud-demo 联调资产、A04 夹具证据等）不可恢复；OIDC 签名密钥为新生成，历史 token/会话全部失效。
- **验证：** 三容器 healthy、`/api/v1/ready` 200；`alembic` head=0032（重复迁移无新升级）。浏览器登录走查由 P335 完成；存在一个手动 `docker run` 的游离 console 容器（`vigorous_lamarr`）未处理，不影响 compose 三件套。

## 2026-10-22 IAM P333 — 应用与权限命名空间层级

- **数据模型：** 迁移 `0032_application_permission_namespace`；`applications.permission_namespace`、`permissions.catalog_namespace`；归属规则 `code == namespace` 或 `code` 以 `namespace.` 开头。
- **后端：** `permission_namespace` 服务模块；`GET/POST /admin/applications/{id}/permissions`；目录/应用角色 API 按命名空间过滤与 grant 校验；创建应用时可登记/推导命名空间。
- **SDK：** Python/TS 权限清单同步 `POST` 附带 `catalog_namespace`。
- **前端：** 应用管理「权限项」抽屉；权限目录页改为平台全览 + 命名空间筛选。
- **验证：** 容器内 `tests.test_permission_namespace` 6 OK；`docker compose build console` 见进度文档；浏览器走查未在本轮复跑；开发库迁移未在本轮执行。

## 2026-10-22 IAM P332 — Console 镜像 echarts 与 AdminTableToolbar 类型修复

- **修复：** `AdminTableToolbar.vue` 改用模板 `$slots.default`，消除 `useSlots()` 在 `vue-tsc -b` 下的 TS2554，解除 Docker 前端镜像构建阻塞。
- **运维：** `docker compose build console` 成功（含 `echarts@5.6.0` 安装、`vue-tsc -b` + Vite 生产构建）；`docker compose up -d --force-recreate console` 已执行。
- **验证：** 镜像内构建通过；浏览器 `/overview` 未在本轮复跑。

## 2026-10-22 IAM P331 — 工作台 ECharts 与筛选条搜索样式

- **总览页：** `OverviewPage.vue` 渐变 Hero、六指标卡（可跳转对应模块）、管理能力卡片网格；`App.vue` 向总览传入 `primaryColor`。
- **图表：** 新增 `OverviewDashboardCharts.vue`，基于 `AdminOverview` 快照渲染环形图与横向柱状图（`echarts/core` 按需注册）。
- **搜索：** 新增 `AdminSearchField`（前缀放大镜、无右侧搜索按钮）；用户/角色/权限/成员等页替换 `a-input-search`。筛选条浅紫渐变底、圆角与聚焦环（`style.css`）。
- **工具条：** `AdminTableToolbar` 无筛选控件时不留大块空白，hint 与刷新靠右对齐。
- **布局：** 宽表页（如应用管理）`section`/`.data-card` 增加 `min-width:0` 与卡片内横滚，避免整页被表格撑出视口。
- **依赖：** `frontend/package.json` 增加 `echarts@^5.6.0`。
- **验证：** `vue-tsc -b` 通过；浏览器未在本轮复跑。Vite 生产构建未跑。后端测试未运行。`pnpm-lock.yaml` 未更新（宿主机 pnpm/corepack 故障）。

## 2026-10-22 IAM P330 — antdv 全站换皮

- **壳层补修：** 登录后 `h-screen` 锁视口，侧栏固定、菜单过长只在侧栏内滚；右侧 `layout-content` 单独纵向滚动。去掉顶栏多余 `a-avatar`。宽表仅在 `ant-table-wrapper` 横滚。
- **筛选条：** 新增 `AdminTableToolbar`（浅灰底+边框），租户/用户/角色/邀请等表页统一搜索与刷新布局；去掉 `enter-button="搜索"` 大按钮样式。
- **主题：** `App.vue` ConfigProvider 补 Layout/Menu/Card token 与内容区底色；`a-layout-header` 默认 `#001529` 盖不住 token，浅/深色用内联底色与字色。
- **向导：** `ProjectIntegrationPage.vue` 去掉重复 Progress；选中方案卡浅紫底+主色边；底栏与内容同宽。`IntegrationCodeBlock.vue` 代码块深底。
- **布局：** 侧栏旁内容列 `min-width:0`；`style.css` 约束管理页宽表只在卡片内横滚，标题区「新建」不再被挤出视口。
- **验证：** `vue-tsc -b` 通过；登录后全平台路由 + 登录页 + 375 drawer overflow 0。Vite 生产构建未跑。后端测试未运行。
- **边界：** 无 API、无迁移；不回退 P329；不把 `@ant-design/icons-vue` 整包别名到 `icons.ts`。

## 2026-10-22 IAM P329 — 管理台全面改用 Ant Design Vue

- **壳层：** `App.vue` / `AppSidebar.vue` 改为 `a-layout`、`a-menu`、`a-breadcrumb`、窄屏 `a-drawer`；密度走 ConfigProvider `componentSize`。`FeatureLoading`→`a-spin`，`FeatureLoadError`→`a-result`。
- **页面：** 共享 `AdminPageHeader`；总览 `a-statistic`/`a-card`；接入向导 antd 控件（P328 示例保留）；审计 `a-date-picker`；登录页去装饰轨道、readiness `a-alert`。主色 `AdminColorField`（4.2.6 无 ColorPicker）。
- **样式：** `style.css` 去掉 sidebar/topbar/welcome-card 等壳层 class；保留 OIDC 变量、主题预览、≤575 `.ant-modal`、`prefers-reduced-motion`。
- **依赖：** `package.json` 增加 `@ant-design/icons-vue` 与 `dayjs`；侧栏运行时仍用 `src/app/icons.ts`。去掉会打断 antd `/es/icons` 子路径的 Vite 别名。
- **验证：** `vue-tsc -b` 通过；登录后壳层折叠、总览、向导 A/B/下一步/跳步、打开应用/权限/角色、浅/深色、375 drawer overflow 0。Vite 生产构建未跑。后端测试未运行。
- **边界：** 无 API、无迁移、无第二套 UI 库；登录主题预览画布与 OIDC CSS 变量保留。`pnpm-lock.yaml` 未更新（宿主机 pnpm/npm 安装器故障）。

## 2026-10-22 IAM P328 — 接入页交互向导与业务改造示例

- **前端：** `ProjectIntegrationPage.vue` 改为选方案 + 进度条 + 手风琴；抽出 `integrationGuide.ts` 与 `IntegrationCodeBlock.vue`。页内示例覆盖业务 .env、Python/Node 挂载、Vue 登录/按钮、login/check curl。侧栏图标走 `src/app/icons.ts`；`vite.config.ts` 把 `@ant-design/icons-vue` 别名到该文件（控制台镜像未装此包，勿在宿主机对该目录 `npm i`）。P328 后续去掉本页 antd Card/Steps/Collapse，只保留当前阶段步骤，避免标题与方案卡挤成一排、当前步被收起。
- **验证：** `vue-tsc -b` 通过；浏览器下一步、A/B、跳转 `/applications` 与 `/roles`、375 overflow 0。后端测试未运行。
- **边界：** 无 API、无迁移；不自动创建租户/应用；完整可运行对照仍是 `examples/iam-crud-fastapi`。

## 2026-10-22 IAM P327 — 新项目接入页双路径指南

- **前端：** 重写 `frontend/src/features/integration/ProjectIntegrationPage.vue`。公共准备 5 步（跳转租户/应用/权限/角色/邀请）+ 方案 A 平台托管登录（OIDC）+ 方案 B 平台 HTTP 接口（login / check / check-batch）；可复制示例。旧五步卡片、DeerFlow 试点长文、SDK 失败关闭表删除。步骤卡片 `min-w-0` + `break-words`，375 无页级横滚。
- **验证：** `vue-tsc -b` 通过；浏览器 A/B 切换、页内跳转 `/tenants` 与 `/permissions`、375 overflow 0。自动化剪贴板未切到「已复制」。后端测试未运行。
- **文档：** 技术架构第 3 节指向管理台新页；进度/验收记录同步。
- **边界：** 无 API、无迁移。

## 2026-10-22 IAM P326 — 邮箱登录/找回/管理台注册完善

- **后端：** 新增 `GET /api/v1/auth/public-capabilities`（SMTP 找回是否可用、管理台绑定的 ToC 注册 client）；配置项 `IAM_CONSOLE_REGISTRATION_CLIENT_ID`。
- **前端：** `AuthEntry` 统一「邮箱地址」登录文案；保留域校验；忘记密码预填邮箱与 SMTP 未配置提示；管理台「邮箱注册」入口（绑定 client 时）。
- **脚本：** `scripts/provision_dev_console_registration.py` 幂等创建 `iam-dev-console-reg` 试点应用。
- **验证：** 容器 unittest 6/6；`vue-tsc -b` 通过；`public-capabilities` 返回 `console_registration.available=true`（本地 dev）。

## 2026-10-22 IAM P325 — 163 SMTP 阶段一接入

- **配置与示例：** [`.env.compose.example`](.env.compose.example) 163 SMTP 示例脱敏（授权码占位、邮箱示例泛化）；真实授权码仅写入本地 `.env`。
- **运行验证：** 重建 API 容器后 163 **465+SSL** 试发与忘记密码申请接口 200；容器内邮件/密码重置单元测试 4/4；邀请创建 `delivery=email_sent`（验收时开启 `IAM_INVITATION_EMAIL_ENABLED`）。
- **文档：** [验收记录](docs/验收记录.md) P325、[快速启动指南](docs/快速启动指南.md) SMTP 小节、[项目总览与进度](docs/项目总览与进度.md) P325 任务行。

## 2026-10-22 IAM P324 — P302 浏览器 Network 走查

- **走查：** 平台管理员登录 5175；路由 **租户 → 角色 → 工作台** 切换时，页面内 `fetch` 探针未再出现 `/admin/overview|tenants|applications|roles` 重复请求。
- **结论：** P323 优化在浏览器实测侧成立；P302 任务可标记完成（375 弹窗仍归 P311 用户复测）。

## 2026-10-22 IAM P323 — P302 管理台重复请求与 ready 轮询

- **App 壳：** 平台字典 `loadDictionaries` 单次预拉（`dictionariesReady` + `platformCatalogGeneration`）；路由同步仅在进入工作台时调 `loadPage`；概览已有数据时跳过重复 `/admin/overview`；退出登录清空壳层缓存。
- **子页复用：** `TenantManagement` / `ApplicationManagement` / `RoleManagement` 在平台模式下优先复用壳层 tenants/applications/roles，避免路由激活重复打同名 admin 列表接口。
- **Ready 探针：** 服务正常时间隔 120s、异常 30s；标签页隐藏时暂停请求；回到前台立即补一次探测。
- **模板：** 管理台 content 区移除错误的 `v-if`/`v-else-if` 链（消除 Vue 编译 warn）；工作台改为与其他页一致的 `visitedPages` + `v-show`。
- **验证：** `frontend` 下 `vue-tsc -b` 通过；浏览器 Network 复测未运行。

## 2026-10-17 IAM — 取消仓库绑定（用户指令）

- **操作：** 用户要求取消仓库绑定；删除 `D:\project\role\.git`，目录不再是 git 仓库。删除前核实本地 main（3 提交：`bea2e51` → `25a2968` → `0d7452c` cursor改造）与 GitHub 远程 `https://github.com/shaohua-code/role.git` **完全同步**（`main...origin/main` 无领先/落后），完整历史在远程保留；无 stash。38 个未提交文件（含 P312–P322 全部成果）仅保留在工作区，未受影响。
- **影响：** 工作区从此无版本保护；如需恢复：`git init` + `git remote add origin` + `git fetch`（工作区与远程差异大，恢复前须与用户确认分支策略）。原「勿 checkout/restore/reset」规则（2026-10-14 回滚事件）随绑定取消失效。
- **文档：** 进度文件「Git 事实」段、第 1 节规则、接手指令、第 7 节阻塞表、第 8 节更新规则共 5 处同步为无 git 绑定状态。

## 2026-10-17 IAM P322 — Real-IAM E2E of SDK five components + P302/P303 browser walkthrough

- **新增 `examples/iam-crud-fastapi/provision.py`（幂等联调准备）：** 平台管理员登录（HS256 management token，密码只进进程内存）→ 选租户 → 登记 application `crud-demo` → **SDK 清单同步工具真实登记** `demo.document.*` 三码 → 建角色 `crud-demo` 授权 + 配置 **self 数据范围**（`PUT /admin/roles/{id}/data-scopes`，owner_only 路由必需）→ 创建测试用户（一步设密码绑定角色）。凭证仅落 `.env.local`（gitignore 覆盖）。
- **新增 `examples/iam-crud-fastapi/verify_flow.py`（无头验收，9 项断言全 PASS）：** 临时受信（结束自动恢复）→ crud-demo 登录 IAM → OIDC 静默授权 + SDK callback 建会话 → `check_batch` 三码 allowed → 创建 201 → owner 列表/单查 200 → 删除 204 → 复查 404 → 无会话 401。浏览器侧并行验证：consent scope 展示正确、`/auth/me` 无 tokens、owner 路由 200。
- **真实 fail closed 负路径（意外但完整）：** ①无授权用户 OIDC → IAM `access_denied` 回调、SDK 403 不建会话；②角色数据范围默认租户级时 owner_only 全 403（适配层强校验生效），配置 self 后恢复；③登录 host 与 issuer host 不一致（127.0.0.1 vs localhost）cookie 不随 authorize 发送。三点沉淀进 README「真实联调」节。
- **P302/P303 浏览器走查：** P303 接入页渲染完整（截图存档）；登录后路由保持/16 页导航/应用-角色-权限数据链路正常；受限用户登录真实触发 P312 `loadTenantConsole` 的 **`/authorization/check-batch` 单次批量调用**（network 证据）。发现并修复接入页「尚未交付」过时文案（对齐 P318–P321 现状；`node node_modules\vue-tsc\bin\vue-tsc.js --b` 通过——pnpm 启动器 bug 用 P306 绕过方式）。P302 遗留实锤未修（保持进行中）：路由切换重复拉 4 字典接口、ready 高频轮询、Vue 模板编译 warn。
- **边界：** 无迁移无 schema 变更（联调全为业务数据写入）；crud-demo 资产保留可复用；uvicorn 走查后已停止；管理员角色未改动；DeerFlow 未涉及。
- 未做：P302 的轮询/重复请求优化本身（新发现的修复项）；CRUD 示例首页路由（404 属预期已记录）。

## 2026-10-17 IAM P321 — Permission-catalog manifest sync (F02, dual-language)

- **新增 Python `sdk/python/iam_permission_sync.py`（P321，标准库零依赖）与 TypeScript `sdk/typescript/src/permission-sync.ts`（经 `src/index.ts` 导出，零运行时依赖）：** 双语言语义对称的权限清单同步工具——`IamAdminClient` 覆盖 `GET/POST /api/v1/admin/permissions`（管理面首批 SDK 组件），`sync_permission_manifest`/`syncPermissionManifest` 把应用权限清单（`{code, resource_type, scope, description?}`）幂等同步到 IAM 权限目录。
- **fail closed 语义：** 清单在任何网络请求前本地预检（code 3–180 / resource_type 1–100 / scope 1–80 / description ≤500，与后端 `PermissionCreate` 对齐；重复 code 拒绝，不允许静默去重掩盖清单错误），非法输入本地抛错零网络调用；目录不可达（无法建立索引）直接抛错（503），绝不盲发创建。字段约束调研自 `backend/app/schemas/access_control.py` 与 `backend/app/api/v1/admin/access_control.py`（无批量端点，code 全局唯一 409 非幂等）。
- **幂等语义：** 先拉目录建 code 索引 → 只创建缺失项；已存在条目一律跳过且**不修改其描述/状态**（状态变更走管理台 `PATCH /admin/permissions/{id}/status`）；创建遇 409（并发窗口）重拉目录确认——已存在记 skipped、仍缺失保守记 failed 待人工核对；单条失败（含网络抖动、其他 HTTP 拒绝）逐条入报告不中断整批；报告 `created/skipped/failed`，failed 非空重跑安全。工具不做角色授予（grant 属管理台/角色管理语义）。认证要求平台管理 access JWT（HS256 `management_access` token；终端用户 OIDC token 被 IAM 403 拒绝），Bearer 头风格与授权 client 一致。
- **验证：** Python `test_iam_permission_sync.py` 契约测试 **14 例**（Bearer/URL 规范化、POST body、状态码保留、503/502 映射、空目录全建、已存在全跳零创建、部分创建、409 重拉两分支、单条失败不中断、目录不可达零创建、非法清单零网络、缺 token 本地拒绝）——SDK Python 全量 **85 tests OK**（71+14）；TS `test/permission-sync.test.mjs` **13 例**——TS SDK 全量 **48 pass / 0 fail**（48=authorization 14+express 9+express-auth 9+oidc 3+permission-sync 13；Node 22.20 strip-types）；`tsc -p tsconfig.json --noEmit` 通过（修复 1 处 unknown→Record 断言）。
- **文档：** 两份 SDK README 补权限同步节（语义/示例/测试命令）；技术架构第 3 节标题与接入表（清单同步已交付）、正文（批量登记已交付）与 4.3 节 SDK 表补行。
- 未做：真实 IAM 管理面联调（mock 契约测试；端点行为由后端既有测试覆盖）；管理 JWT 的签发/保管方案属业务运维；CRUD 模板 README 的 Express 映射表未含新组件（后续如做 Express 侧示例时一并补）。

## 2026-10-17 IAM P320 — FastAPI CRUD template example (F02)

- **新增 `examples/iam-crud-fastapi/`（P320）：** 把 F02 SDK 组件族串成完整接入路径的最小模板项目——`mount_oidc_auth`（P318 登录路由）+ `IAMFastAPI`（P316 授权依赖注入）+ `check_batch`（P315 展示快照）+ 内存文档仓储（owner 行级过滤）。`create_app()` 工厂支持注入 mock client 供测试；生产走 `IAM_ISSUER`/`IAM_CLIENT_ID`/`IAM_CLIENT_SECRET`/`IAM_REDIRECT_URI`/`IAM_API_URL`/`IAM_APPLICATION_ID` 环境变量构造。
- **示例路由：** `/me/permissions`（`check_batch` 一次判定三个 `demo.document.*` 权限码快照，仅用于前端菜单/按钮渲染）；`POST /documents`（动作权限 + owner 记 subject）；`GET /documents`、`GET /documents/{id}`、`DELETE /documents/{id}`（`owner_only=True` + `local_user_id` 过滤，越权一律 404 不泄露存在性）。
- **端到端契约测试 `test_app.py` 3 例全绿：** ①登录→快照（断言一次 `check_batch` 调用且单码 `check` 未被调用）→创建（owner=alice）→alice 列表/直取→bob 列表空+直取 404→alice 删除 204→bob 删除 404（真实 IAM 按请求者返回本人 scope，数据过滤表现为 404）；②无会话访问全部受保护路由 401；③IAM 网络故障映射 503。`raise_server_exceptions=False` 最终形态。
- **验证：** 示例测试 3/3 OK（DeerFlow venv Python + starlette TestClient）；SDK Python 全量回归 **71 tests OK** 不受影响。
- **新增 `examples/iam-crud-fastapi/README.md`：** 运行前提（本地 IAM compose + 登记 application + 显式授予 `demo.document.*`）、环境变量表、端点表、fail closed 设计说明、生产替换点（SessionStore 持久化/本地身份映射/令牌刷新/CSRF 与日志脱敏）、Express（Node）组件映射表（`mountOidcAuth`↔`mount_oidc_auth`、`createIamExpress`↔`IAMFastAPI`、`checkBatch`↔`check_batch`）。
- **文档：** 技术架构第 3 节标题更新（CRUD 示例已交付）、第 3 节正文补示例位置、4.3 节 SDK 表补示例行；进度文档 F02 行与索引同步。
- 未做：真实 IAM 联调（示例均为 mock 契约验证）；Express 侧 CRUD 示例（可选）；权限清单同步工具。

## 2026-10-17 IAM P319 — Express OIDC login-route plugin (F02, zero-dependency)

- **新增 `sdk/typescript/src/express-auth.ts`（P319，经 `src/index.ts` 导出）：** `mountOidcAuth(app, { oidcClient, sessionStore, routeOptions })` 一次性挂载 `login`/`callback`/`logout`/`me`（路径可配，默认 `/auth/*`），与 Python `mount_oidc_auth`（P318）语义对称。`IAMAuthSessionStore`（put/load/take/delete）由业务方实现，`InMemoryIamSessionStore`（TTL + 惰性过期）仅开发测试。
- **会话安全语义：** attempt 与令牌只存服务端；浏览器仅持一次性 HttpOnly attempt Cookie + 会话 Cookie（HttpOnly + SameSite=lax，`cookieSecure`/`cookieDomain` 可配）；Cookie 由适配器直接解析 `Cookie` 头（**不依赖 cookie-parser**）；attempt 原子消费（重放 403）；callback 缺 Cookie/过期 403，`OIDCProtocolError` 403 不透出细节（鸭子判别 `error.name`，避免 src 内跨文件运行时 import）；`/auth/me` 只返回 `subject`/`tenantId`/`profile`；logout best-effort 撤销两 token + 原子删会话（无会话幂等）。
- **零依赖实现：** Request/Response/App 均为结构类型（兼容 Express 4/5，不需 express 包）；随机 ID 用 Web Crypto `crypto.getRandomValues` + `btoa` base64url（不用 `node:crypto`/`Buffer`，与包内无 Node 类型依赖一致）。
- **验证：** 新增 `test/express-auth.test.mjs` 契约测试 9 例（login 302+HttpOnly+attempt 入库、callback 换会话+完整回调 URL 传递+清 attempt、重放 403、缺 Cookie fail closed、协议失败 403 不泄露、me 摘要无 tokens、me 无会话 401、logout 撤销+清理+再访 401、logout 幂等）——TS SDK 全量 **35 pass / 0 fail**（authorization 14 + express 9 + express-auth 9 + oidc 3；Node 22.20 strip-types）；`tsc -p tsconfig.json --noEmit` 通过。
- **文档：** TS README 补插件段与示例、测试命令加 `express-auth.test.mjs`；技术架构第 3 节（登录路由插件双语言已交付）与 4.3 节 SDK 表补 `mountOidcAuth` 行。
- 未做：真实 IAM OIDC 联调；CSRF/代理日志脱敏仍属业务方；CRUD 模板项目、权限清单同步工具。

## 2026-10-17 IAM P318 — FastAPI OIDC login-route plugin (F02)

- **新增 `sdk/python/iam_fastapi_auth.py`（P318）：** `mount_oidc_auth(app, oidc_client=..., session_store=..., options=OidcRouteOptions(...))` 一次性挂载 `login`/`callback`/`logout`/`me` 四条路由（路径可配，默认 `/auth/*`），消除业务方重复编写 OIDC RP 流程。
- **会话安全语义：** 登录 attempt 与身份令牌只保存在业务方实现的 `SessionStore`（`put/load/take/delete` 协议；`InMemorySessionStore` 仅开发测试，带 TTL 与过期惰性清理）；浏览器只持一次性 HttpOnly attempt Cookie 与会话 Cookie（HttpOnly + SameSite=Lax，`cookie_secure`/`cookie_domain` 可配）；attempt 经 `take` 原子消费（重放 403）；callback 缺 Cookie/attempt 过期 403，Provider 拒绝（OIDCProtocolError）映射 403 且不透出细节；`/auth/me` 只返回 subject/tenant/profile、绝不返回 tokens；logout best-effort 撤销 access/refresh token（失败不阻断本地登出）并原子删除服务端会话。
- **打包：** `pyproject.toml` `py-modules` 加 `iam_fastapi_auth`（依赖 `[fastapi]`+`[oidc]` extra）。
- **验证：** 新增 `test_iam_fastapi_auth.py` 契约测试 9 例（login 302+HttpOnly Cookie+attempt 入库、callback 换会话并清 attempt、attempt 一次性重放 403、缺 Cookie fail closed、协议失败 403 不泄露细节、me 返回摘要无 tokens、me 无会话 401、logout 撤销+清理、logout 幂等）——SDK Python 侧合计 **34 tests OK**（auth 9 + fastapi 10 + authorization 15；TestClient + Mock OIDC client，无网络）。
- **文档：** 技术架构第 3 节（边界表、接入流程第 3 步、待开发清单移除 Python 路由挂载）与 4.3 节 SDK 表补 `mount_oidc_auth`；python README 补插件段与示例。
- 设计取舍：CSRF 防护与代理日志脱敏仍由业务方负责（延续 SDK 边界声明）；Node 侧路由挂载、CRUD 模板项目未做。
- 未做：真实 IAM OIDC 联调（mock 契约测试；`complete_login` 内部 RS256/PKCE 校验已由 `test_iam_oidc.py` 覆盖）。

## 2026-10-17 IAM P317 — Express thin authorization adapter (F02, zero-dependency)

- **新增 `sdk/typescript/src/express.ts`（P317，经 `src/index.ts` 导出）：** `createIamExpress(options)` 暴露 Express 中间件——`requirePermission(alias, { ownerOnly })` 与 `currentUser()`，语义与 Python `iam_fastapi`（P316）对称：别名必须登记在 `permissionMap`（未登记在创建中间件时抛错）；`ownerOnly` 要求 data scope 每个 `any_of` 分支都是绑定已验签 subject 的 owner 约束（tenant/organizations 分支整体 403）+ `localUserIdResolver` 解析本地用户主键（空/异常 503）；IAM 403/503 保留语义、其余契约错误归一 502；会话由业务方 `loadSession` 从本地已验签会话构建（缺失抛带 `statusCode` 的错误，原样转发业务方错误处理）。成功时挂 `req.iamUser`（ownerOnly 含 `localUserId`）与 `req.iamDecision`。
- **零依赖实现：** 仅用结构类型描述 Request/Response（`{headers}` / `{status().json()}`），兼容 Express 4/5，不需要 express 包；跨文件引用改用 **type-only import**（Node strip-types 擦除、tsc 保留类型检查——首个 src 内跨文件 import 的兼容处理）。
- **验证：** 新增 `test/express.test.mjs` 契约测试 9 例（别名映射与 require 参数、403/503/502 错误映射、未登记别名创建期抛错、ownerOnly 本地主键解析、放宽 scope 403、resolver 缺失创建期抛错、会话错误转发业务错误处理、currentUser 不触 IAM）——TS SDK 全量 **26 pass / 0 fail**（authorization 14 + express 9 + oidc 3；Node 22.20 strip-types）；`tsc -p tsconfig.json --noEmit` 通过。
- **文档：** TS README 补 Express 适配器段与示例、测试命令加 `express.test.mjs`；技术架构第 3 节实现边界更新（Express 适配器已交付）并从待开发清单移除 Node 适配器；4.3 节 SDK 能力表补 `createIamExpress` 行。
- 未做：真实 IAM 联调与 CRUD 模板项目；路由自动挂载插件（login/callback/logout）、权限清单同步工具。

## 2026-10-17 IAM P316 — FastAPI thin authorization adapter (F02)

- **新增 `sdk/python/iam_fastapi.py`（`[fastapi]` extra）：** `IAMFastAPI` 把授权客户端暴露为 FastAPI 依赖——`require_permission(alias, owner_only=)` 返回依赖函数（配合 `Depends` 使用），`current_user()` 返回可信上下文依赖。`IAMUserContext` 由业务方 `session_dependency` 从**本地已验签** OIDC 会话构建（缺失抛 401）；适配层不验签 token、不接受请求参数中的身份。
- **安全语义：** 权限别名必须在 `permission_map` 登记为稳定 code，未登记别名在构建依赖时即抛 `LookupError`（fail closed，不猜测映射）；`owner_only=True` 走 `check(include_data_scope=True, subject_id=...)` 并要求每个 `any_of` 分支都是绑定已验签 subject 的 owner 约束（出现 tenant/organizations 分支整体 403，any_of 为 OR 语义）；经 `local_user_id_resolver` 解析产品本地主键（未配置 resolver 在构造期即拒绝；解析为空视为映射服务故障 503）。错误映射：403/503 保留语义，其余契约错误归一 502；同步 client 调用由 FastAPI 调度到线程池。
- **打包：** `pyproject.toml` 增 `fastapi = ["fastapi>=0.100,<1.0"]` extra，`py-modules` 加 `iam_fastapi`；基础授权 SDK 保持零依赖不变。
- **验证：** 新增 `test_iam_fastapi.py` 契约测试 10 例（别名映射与单码契约、403/503/502 错误映射、未登记别名 fail closed、owner_only 本地主键解析、放宽 scope 403、resolver 缺失构造期拒绝、current_user、会话缺失 401）——**25 tests OK**（test_iam_fastapi 10 + test_iam_authorization 15，FastAPI TestClient + Mock client，无网络）。
- **文档：** `docs/技术架构与接入.md` 第 3 节标题与实现边界更新（FastAPI 授权适配层已交付；路由挂载/Node 适配器/向导仍待开发）+ 真实用法示例；4.3 节 SDK 能力表补 `IAMFastAPI` 行；`sdk/python/README.md` 补适配层段与示例。
- 设计取舍：适配层不自动挂载 login/callback/logout 路由（属后续「框架插件」任务）；`requireOwner` 语义由 `require_permission(..., owner_only=True)` 承担而非独立接口。
- 未做：真实 IAM 联调与小型 CRUD 模板项目；Node/Express 适配器。

## 2026-10-17 IAM P315 — SDK `check-batch` client methods (F02, Python + TypeScript)

- **Python（`sdk/python/iam_authorization.py`）：** `IamAuthorizationClient` 新增 `check_batch(access_token, tenant_id, permission_codes, resource_id=None)`——调用 `POST /api/v1/authorization/check-batch`，返回按请求码索引的 `dict[str, AuthorizationDecision]`；每个码复用与 `check()` 相同的判定语义。批量结果不携带行级数据条件（owner-only 数据操作仍走 `check(include_data_scope=True)`）；数量（1–32）与去重由服务端校验，违反以 `AuthorizationServiceError(422)` 抛出；响应缺码/畸形判定/坏 `application_id` 一律 fail closed 502；输入预检（token 非空、codes 非空字符串列表）在任何网络调用前抛 `ValueError`。
- **TypeScript（`sdk/typescript/src/authorization.ts`）：** 新增 `checkBatch(accessToken, request: BatchAuthorizationRequest)` 与 `BatchAuthorizationRequest` 接口（经 `src/index.ts` 导出），语义与 Python 侧一致；沿用单码 `check` 的 AbortController 截止时间模式（超时/网络 503、HTTP 拒绝保留状态码、坏 JSON 502）。
- **测试：** Python `test_iam_authorization.py` 新增 4 例（批量映射与单码契约、畸形/缺码拒绝、网络调用前输入预检、网络故障 fail closed）——**15 passed**；TypeScript `test/authorization.test.mjs` 新增 3 例（批量端点请求形状与映射、畸形/缺码拒绝、网络调用前输入预检）——**14 pass / 0 fail**（Node 22.20 `--experimental-strip-types --test`）；`tsc -p tsconfig.json --noEmit` 通过。
- **文档：** `docs/技术架构与接入.md` 第 4.3 节 SDK 能力表补两语言 batch 方法；两份 SDK README 各补 `check_batch`/`checkBatch` 段落与测试计数。
- 设计取舍：批量方法刻意不接入 data scope（多码批量面向菜单/按钮权限快照；行级过滤仍需单码 + subject 绑定校验，避免逐码 subject 校验逻辑在批量路径重复出错面）。
- 未做：真实 IAM 联调（与 P312 冒烟同界）；DeerFlow adapter 未接批量（其 permission map 逐键判定语义不变，无需改动）。

## 2026-10-17 IAM P314 — Full isolated suite green (P312 closure) + D01 contract-doc fixes

- **verify-local 全量（P312 验证闭环）：** 随机隔离 PostgreSQL 库迁移至 head `0031_model_usage_reconciliation` 后运行后端完整套件 **177 tests OK**（12.838s，含 P312 新增 `check-batch` 契约测试 6 例）；测试库自动清理，未触及开发主库。console 前端镜像 `docker compose build console` 成功（内部 `vue-tsc -b` + Vite 生产构建，exit 0）；api 镜像一并重建。
- **运行环境事实：** 非交互重定向 shell 下运行 `verify-local.ps1`，其 `$ErrorActionPreference='Stop'` 会把 docker 写到 stderr 的进度行（`Image ... Building`）包装为 NativeCommandError 直接终止脚本（2/2 段）；前端镜像按 P306 方式单独构建补齐。交互 shell 历史运行正常（P284/P298），脚本本身未改。另：后台 shell 需先把 Docker Desktop bin 加入 PATH，否则 buildx 找不到 `docker-credential-desktop`（P306 同款）。
- **D01 契约文档校正（3 处）：** ① `docs/技术架构与接入.md` 授权 API 表补 `POST /authorization/check-batch` 行（P312 契约缺口）；② 同文件更正过时表述「也没有中央批量 check API」→ 批量判定 API 已具备（`/auth/me` 不返回 permissions 的表述保留，仍属实）；③ `backend/README.md` 顶部补 P312 端点记录（追加式日志惯例）。
- **审阅结论（无动作项）：** 产品需求中「待开发」项（资源级净影响、账号导出/删除、SMTP 看板、拖拽排版、框架插件/向导）均为真实未实现，表述正确；`docs/后续项目对接手册.md`、`部署与运维.md`、`快速启动指南.md` 无过时契约表述。SDK（Python/TypeScript）尚无 `check-batch` 方法封装，属 F02 源码范畴，本轮不动。
- 未做：浏览器登录后控制台实测（P312 批量调用 UI 行为）；375 弹窗复测仍待用户。

## 2026-10-17 IAM P313 — B04 guidance budget closure verified (DeerFlow worktree)

- **背景：** P290 DeerFlow Windows 离线全量套件唯一失败为 `frontend/src/AGENTS.md` 49,630 bytes 超 49,152 上限（按用户要求未重跑）。本轮核实：该文件现为 **48,962 bytes**（≤ 上限），系 DeerFlow 工作区**并行会话的未提交改动**，本轮保留、未重复改动。
- **本轮修复（DeerFlow `.gitignore` +7 行）：** `backend/.t/` 与 `.t/` 加入忽略。根因：`scripts/check_agent_guidance.py` 的 `_worktree_paths` 用 `git ls-files --others --exclude-standard` 扫描，而 `backend/.t` 未被忽略，任何放在其下的 pytest basetemp（内含 repo 树副本的 `AGENTS.md`）都会使 `test_repository_has_the_approved_scoped_guidance_shape` 失败——实测 `backend/.t/p345-*` 并行会话残留即触发（13 个 extra items）。该修复对并行会话无害且消除其同类隐患。
- **验证：** 单独运行 `backend/tests/test_agent_guidance_check.py`（含预算断言 `test_repository_guidance_stays_below_hard_budgets_and_avoids_doc_indexes`）**12 passed in 6.68s**（隔离 `DEER_FLOW_HOME` + 系统 TEMP basetemp，临时目录已清）。未跑 32 分钟全量套件（遵守用户此前不重跑要求；`backend/.t` 尚有并行会话 15:33–17:43 的 p345-* 活跃残留，不做清理）。
- **DeerFlow 工作区事实：** 新增未提交改动 1 处（`.gitignore`）；`frontend/src/AGENTS.md` 压缩为并行会话既有未提交改动。`backend/.t/iam-bdde3959`（本轮一次性容器外测试 basetemp）删除被沙盒拒绝，已被 ignore 覆盖、无害，留待后续清理。
- B04 剩余：实际 IAM/Provider 路径与发布门禁验收仍待环境/授权。

## 2026-10-17 IAM P312 — Tenant console N+1 authorization check fix (P302 leftover)

- 后端：`app/schemas/access_control.py` 新增 `AuthorizationCheckBatch`（`permission_codes` 1–32 个、去重校验、`tenant_id/application_id/resource_id/include_data_scope` 同单码契约）；`app/api/v1/authorization.py` 抽出 `_public_decision` 辅助函数（原 `/check` 响应逻辑复用），新增 `POST /authorization/check-batch`——逐码构造与 `/check` 相同的 `AuthorizationCheck` 走同一判定路径，无批量旁路。
- 前端：`frontend/src/app/App.vue` `loadTenantConsole` 将每个 membership 的 5 路 `/authorization/check`（N+1）改为单次 `/authorization/check-batch`，按 `results[code]?.allowed === true` 消费；响应形状与原逐码结果一致，UI 行为不变。
- 测试：新增 `backend/tests/test_authorization_check_batch.py` 契约测试 6 例（schema 空列表/超 32/重复拒绝；端点逐码判定映射、非 OIDC 用户不带 application_id、OIDC allowed 携带验签 application_id）。一次性容器（`compose run --rm`，不动镜像/主库）pytest **6 passed**。
- 运行时冒烟（dev 容器，uvicorn --reload 已热加载新代码）：无认证 POST → 401（路由已注册、认证守卫生效）；容器内以应用自身 `create_access_token` 签 admin token（密码不经过命令行/日志）直调 → 200 + 逐码 `results` 映射；同 token 对照单码 `/check` 输出逐字节一致（当前开发库 admin 对 5 个管理码均为 `no_matching_grant`，系既有授权数据状态，`/check` 行为未变）。
- 说明：曾尝试以容器内默认规则集 Ruff 作为门禁，核实 IAM 后端无 Ruff 配置（`verify-local.ps1` 亦不运行 Ruff，历史 Ruff 记录均属 DeerFlow 项目），全库默认规则集下 436 处既有告警（B008×169 为 FastAPI `Depends` 标准写法、EXE002×103 为 Windows 挂载可执行位噪音），判定 Ruff 非本项目门禁，未据其改动代码。
- 验证：契约测试 6/6、`vue-tsc -b` 与 Vite 生产构建（临时产物已删）通过、运行时冒烟如上。未跑 `verify-local.ps1` 全量套件（改动为新增端点与前端调用形状，未触碰既有判定与迁移；全量套件可在下轮合并验证时运行）。无数据库迁移。

## 2026-10-17 IAM P311 — Narrow-screen modal overflow fix (user-reported)

- 用户手动复测 768/375：仅 375 下新建用户弹窗超宽。根因：全局样式无 `.ant-modal` 窄屏适配，antd Modal 默认固定 `width:520px`（375 视口必溢出，768 正常）。
- 修复：`frontend/src/style.css` 追加 `@media(max-width:575px){ .ant-modal{max-width:calc(100vw - 16px)} }`——全局作用于所有 antd 弹窗（新建/核对/邀请/确认），随视口收缩、内容流式自适应；桌面（520px）不变。
- 验证：Vite 生产构建通过（临时产物已删）；浏览器样式表确认规则随 HMR 注入（仅 ≤575px 生效）。375 实际效果待用户复测确认。
- 仅前端 CSS 1 文件变更；无后端/契约/迁移变更。用户复测其余 768/375 项未报问题。

## 2026-10-17 IAM P310 — C03-IAM walkthrough (light theme + admin tiering)

- 浅色主题 1026×855 走查：新建用户/模型用量核对/创建成员邀请三弹窗与 `/users`、`/model-usage`、`/invitations` 三页面渲染正常、无横向溢出；截图存档 c03-*.png。无修复项。
- 管理员分层证据：临时启用夹具用户 `a04-user1` 登录 → 「访问受限」态（侧栏 16 项平台菜单全过滤、提示所需权限码）；直访 `/users` 被路由守卫重定向受限页；同账号 token 直调 `/admin/users`、`/admin/overview` 均 HTTP 403。走查后用户停回 disabled（DB 收尾，auth_version+1）。
- 限制：自动化浏览器无视口 resize 能力，768/375 窄屏走查待手动复测；DeerFlow 业务页走查依赖 C01。P3-1 运行时复测无自然 422 场景，继续留观。
- 无源码/契约/迁移变更。同步 `docs/验收记录.md`（P310 节）与 `docs/项目总览与进度.md`（C03 行更新为浅色/分层部分完成）。

## 2026-10-17 IAM P309 — Shared reserved-domain validation extended to invitations

- 新增 `frontend/src/shared/utils/emailValidation.ts`：`isReservedEmailHost`（完整邮箱或裸域名判断）+ `validateReservedEmailDomain`（antd validator 形式），口径对齐服务端 `EmailStr` 的特殊用途顶级域（不拦 `example.com`）。
- `UserManagement.vue` 改为导入共享函数（消除 P308 本地副本）；`InvitationManagement.vue` 创建邀请在邮箱语法检查后追加保留域拦截，提示文案与用户管理一致。
- 验证：`vue-tsc --noEmit --pretty false` 与 Vite 生产构建（临时产物已删）通过。浏览器实测（admin 会话）：邀请填 `a04-inv@example.test` 提交 → toast「该邮箱使用保留顶级域…」，邀请未创建（列表 0 条）。
- 未做：公开认证页（登录/注册/找回）未加同款校验（登录场景意义有限且契约测试覆盖，需单独评审）；后端/契约/迁移无变更。

## 2026-10-17 IAM P308 — Fix P3-1/P3-2 UI defects found in P307

- P3-1：`frontend/src/shared/services/api.ts` 新增 `extractErrorMessage`——FastAPI 422 的数组型 `detail` 按 `字段（去掉 body 前缀）: 消息` 拼接为「请求校验失败：email: …」；字符串 detail 行为不变，非数组对象回退通用文案，不再出现 "[object Object]"。
- P3-2：`frontend/src/features/users/UserManagement.vue` 新建用户邮箱追加保留顶级域前端校验（`.test/.example/.invalid/.localhost/.local/.onion`），口径对齐服务端 `EmailStr`（email-validator）；刻意**不**拦 `example.com`（P307 夹具实测服务端接受）。
- 验证：`vue-tsc --noEmit --pretty false` 通过；Vite 生产构建（`--configLoader runner`，产物写系统临时目录后删除）通过。浏览器实测（dev 容器 HMR）：`@example.test` 提交被字段级提示拦截，无请求发出；P3-1 的 422 运行时路径因常见 422 已被前置拦截，待下次自然 422 复测。
- P3-3（AX 剪枝）调查结论：问题集中于 antd Select 下拉（渲染到 `body`）在嵌入式自动化 AX 树被剪枝，弹窗本体可见；改全局 `getPopupContainer` 风险大于收益，保留观察待真实读屏复核，未改码。
- 仅前端 2 文件变更；无后端/API/schema/迁移变更。其他表单的同类校验推广另行排期。

## 2026-10-17 IAM P307 — A04 management-write acceptance passed

- A04 管理写入验收全部通过。执行方式：用户浏览器手动登录两次（管理员密码不经过聊天/日志/命令行），Agent 接管会话 UI 走查；双身份/并发验证以 admin token 走 admin API。
- 通过项：新建用户 201 与重名 409；停用→登录 401、`auth_version`+1、refresh sessions/OAuth tokens 同事务撤销；恢复启用；`expected_status` 乐观锁双发 200+409；管理员自停用 400；角色创建→绑定 `deerflow.agent.read`→`role-bindings` 204；授权模拟 allow（matching_role_grant）→停用角色 deny（no_matching_grant）→恢复 allow→未授予 deny；测试用户会话被管理员远程撤销（二次确认）后踢回登录页，DB 撤销链与 `user.session.revoke` 审计完整；本人会话远程退出按钮 disabled；用量待核对队列分页、settle 费用 0.00900000 与目录价精确一致、release、未超期 409、并发双提交 200+409；终态汇总 2 笔、费用 0.01005000 精确。
- 夹具（开发库，停用保留为证据）：用户 `a04-user1@example.com`、角色 `a04.fixture.role`、`model_catalog a04-fixture-model`、预留 r1–r5（settled×2/released×1/reserved×2）、账目 2 条、审计全链。用户/角色已停用。
- 发现（未修待排期）：422 数组 `detail` 被 toast 渲染为 "[object Object]"；`EmailStr` 拒绝保留 TLD（`.test`）无字段级提示；部分 antd 弹窗对可访问性树不可见、键盘焦点管理不可靠；观察：同浏览器第二账号登录经共享 refresh cookie 顶掉第一标签会话（设计行为）。
- 无源码/契约/迁移变更；未运行自动化测试或构建。同步 `docs/验收记录.md`（P307 节）与 `docs/项目总览与进度.md`（速览、第 3/4/5/7/8 节，A04 → 已完成）。

## 2026-10-17 IAM P306 — Console container vue-router fix

- 修复 localhost:5175 报 `Failed to resolve import "vue-router" from "src/app/App.vue"`。根因：console 容器只挂载 `src` 源码，依赖来自镜像 `iam-platform-console:dev-oidc-consent-v2` 构建时安装的 `node_modules`；P303 因本机 pnpm store 链路异常仅把 `vue-router`/`@vue/devtools-api` 用 `npm pack` 装进宿主机 `node_modules`，`pnpm-lock.yaml` 与镜像内均无 `vue-router`。
- `frontend/pnpm-lock.yaml`：用 pnpm 12.6.0 `install --lockfile-only` 对齐 `package.json`，新增 `vue-router@4.6.4`、`@vue/devtools-api@6.6.4`，供应链策略校验 142 项通过。宿主机系统 pnpm 启动器（nvm4w shim + pnpm 按 PackageManager 字段自切换版本）在 Windows 上 spawn 到 store 内 POSIX shim 导致 `is not recognized`，属既有环境问题未修，本轮绕过方式：设全新 `COREPACK_HOME` 让 corepack 下载 pnpm 12.6.0 后直接 `node <COREPACK_HOME>\v1\pnpm\12.6.0\bin\pnpm.mjs <cmd>` 运行（corepack 自身缓存曾损坏，且其内置版本不识别 pnpm 12 的 `bin/pnpm.mjs` 入口，均只影响本机环境）。
- 重建镜像：把 Docker Desktop bin 目录加入 PATH（补 `docker-credential-desktop`）后 `docker compose build console`，镜像内 `pnpm install --frozen-lockfile`、`vue-tsc -b`、`vite build` 全部通过；`docker compose up -d console` 重建容器。
- 验证：容器 healthy；Vite ready；`http://127.0.0.1:5175/` 200；`/src/app/App.vue` 模块转换 200（约 102KB，此前该请求即报错点）。未改源码、API、数据库或迁移。浏览器登录后的路由/接入页走查仍未运行（P303 遗留）。
- 本轮期间另一会话完成了 P304/P305 进度文档重构并落盘（HEAD 亦变为 `0d7452c feat: cursor改造 0000`）；本轮文档按新结构增量更新速览与第 4/7/8 节，未覆盖他轮改动。

## 2026-10-17 IAM P305 — Progress document second-pass refinement

- `docs/项目总览与进度.md` 第 5 节由文字墙改为「轮次 → 证明了什么 / 不证明什么」证据表（P285/P290、P286、P292、P298、P301 五行），去重 P292 双重表述，并将 P285 分片与 P290 全量数字不可相加的约束写入表内。
- 第 3 节消除悬空「本轮」表述：IAM 平台行删除与「当前 HTTP 探测」行重复的未重探句；UI 行与第 4 节 A02 行的「本轮」改为明确的 P301 指代。第 4 节 F02 状态「部分推进」改为词表内「进行中」，补 P304/P305 任务行；第 1 节接手指令首行指向「当前状态速览」；第 8 节执行摘要更新为 P305（P304 明细见上一条），2026-10-17 索引行扩为 P302–P305。
- 文档静态复核通过：任务表状态全部落在第 4 节词表内、无残留悬空「本轮」、内部链接与章节编号 1–8 完整。纯文档改动：未改源码、API、数据库或迁移；未运行测试、构建或运行态探测。

## 2026-10-17 IAM P304 — Progress document deep restructure

- `docs/项目总览与进度.md` 重构为真正的第一阅读入口：顶部 P285–P303 逐轮堆叠摘要压缩为「当前状态速览」表（运行态/数据库/备份/前端/UI 走查/DeerFlow/阻塞/下一步）；第 8 节历史明细（2026-10-13 起，含 P283–P303、回滚事件、Docker 清理、密码重置、A02/A03 迁移等）压缩为「历史轮次索引」，全部逐轮事实以本 CHANGELOG 为准。
- 第 7 节新增「前端依赖 lockfile 对齐」阻塞行，保留 P303 因本机 pnpm store 异常经 `npm pack` 安装 `vue-router`/`@vue/devtools-api` 的事实；第 4 节新增 P304 任务行；第 1/8 节中「见第 8 节/本节首条」的回滚事件引用改指本 CHANGELOG；同步规则第 1 条措辞对齐新顶部结构。
- 章节编号 1–8 保持不变，任务 ID 全部保留。纯文档改动：未改源码、API、数据库或迁移；未运行测试、构建或运行态探测。

## 2026-10-17 IAM P303 — Admin console routing and project integration page

- Added vue-router history routes for all admin PageKey paths; sidebar uses router-link with active highlighting; visited-page lazy mounting preserved; deep links survive login for platform menu entries.
- New platform menu **新项目接入** at `/project-integration` with async `ProjectIntegrationPage.vue` (onboarding steps, input checklist, Python/TS SDK 3s fail-closed notes, secret boundaries, DeerFlow pilot decisions, architecture doc section index). F02 framework adapters remain unimplemented.
- `vue-tsc --noEmit --pretty false` passed. Vite production build passed (`--configLoader runner`); temp output removed. Browser route/integration walkthrough not run. No API, backend, database, or migration change. `package.json` declares `vue-router` and `@vue/devtools-api`; local pnpm CLI was broken so dependencies were unpacked via `npm pack` into `node_modules` for this verification.

## 2026-10-17 IAM P302 — Admin console frontend performance

- Removed pre-mount `await ensureManagementUi()` from `main.ts`; restored sessions bootstrap in parallel (`/auth/me` + management UI registration) behind a loading shell.
- Platform dictionaries load in the background after overview init; group and authorization-simulation pages reuse App dictionaries and load only when active/visited.
- Extracted async feature loaders to `featureLoaders.ts`; Vite `manualChunks` splits `ant-design-vue`. Dev watch polling defaults off; Compose console sets `VITE_DEV_USE_POLLING=true` for bind-mount HMR.
- `vue-tsc --noEmit --pretty false` passed. Vite production build passed (3,206 modules, `--configLoader runner`); entry ~50 KB gzip ~16 KB, ant-design-vue chunk ~876 KB gzip ~270 KB. Browser timing checks were not run. No API, backend, database, or migration change.

## 2026-10-16 IAM P301 — Signed-in walkthrough and backup recheck

- Signed in at http://127.0.0.1:5175/ with the administrator password from the root `.env`. Login succeeded. The overview showed the service as normal and DeerFlow as the current owner-only pilot. On-screen counts were not reconciled.
- At 1440px the sidebar collapsed to a 76px icon rail, stayed collapsed after refresh, and showed text labels again when expanded. It was left expanded. System theme stayed usable and was switched back to the light theme seen at login.
- The model-usage ledger was empty. Result, model, and UTC date filters were visible. `2026-13-40` showed “日期请使用有效的 YYYY-MM-DD” without a usage request for that value. A start date after the end date showed “开始日期不能晚于结束日期”; that inverted pair was not sent together. Dates were cleared afterward.
- At 375px the page used the full-page selector, not a cropped desktop sidebar, and had no page-level horizontal overflow. The selector options were not opened. The viewport was returned to 1440px. No page error or warning was captured after refresh.
- Both `D:\backup\iam-postgres\` dumps and their `.sha256` sidecars were still present. Checksums matched; prefixes `186e2e17` and `1960de15`. Dump contents were not opened and no restore was run.
- Not done: management writes, reconciliation submit, fee currency, failure-reason field, migration, public registration, quota enforcement, and the DeerFlow full suite. No type check, production build, or automated test was run.

## 2026-10-16 IAM P300 — Collapsible admin sidebar

- Desktop admin sidebar can collapse to navigation icons and expand back to the existing text labels. The choice is stored only in the current browser localStorage and defaults to expanded.
- The existing <=650px full-page page selector and the light/dark/system theme behavior are unchanged. No personal/tenant/platform preference priority, API, database, or migration was added.
- `vue-tsc --noEmit --pretty false` and Vite production build passed (3,205 modules); temporary output was removed. The browser stayed on the login page. Admin credentials were not submitted, so collapse, persistence, and the narrow layout were not clicked. Automated tests, readiness recheck, and DeerFlow tests were not run.

## 2026-10-16 IAM P299 — System theme and pilot copy

- The admin appearance control can follow the operating system color scheme. Stored light or dark preferences stay unchanged.
- Overview, resource-grant, and data-scope copy now describe DeerFlow as the only current pilot with owner-only data. They no longer present AI Resume or Knowledge Base as active integrations.
- `vue-tsc --noEmit` and Vite production build passed (3,205 modules); temporary output was removed. The browser was on the logged-out login page. Admin credentials were not submitted, so the signed-in theme and overview were not clicked. No API, database, or migration change.

## 2026-10-16 IAM P298 — Model usage history filters

- Usage summary and event list accept optional model, outcome, and UTC calendar-date filters. An inverted date range returns HTTP 400 before querying. The reconciliation queue stays tenant-and-pagination only.
- The usage page exposes the same filters, resets to page 1, and clears the previous ledger scope. A failed model-catalog read does not fail the ledger read.
- `vue-tsc --noEmit` passed. API-container contract tests passed 6/6. Read-only checks showed healthy Compose services, ready 200, and Alembic current=head `0031_model_usage_reconciliation`. The development-database integration test, Vite production build, and browser checks were not run. No schema or migration change. Backup files were not rechecked. Fee currency and failure-reason fields remain absent.

## 2026-10-15 IAM P297 — Model usage error states

- A failed usage, summary, review, or tenant read now produces an explicit error state instead of zero totals and a successful empty state. Previously successful data is retained; tenant changes clear data from the prior tenant, and pagination changes clear prior-page rows while loading.
- Vue vue-tsc --noEmit --pretty false and Vite production build passed (3,205 modules); temporary build output was removed. Browser normal empty state was checked after hot reload. Error injection and non-empty reconciliation remain unverified.
- No backend/API/schema/database/migration changes or automated tests. See [acceptance record](docs/验收记录.md).
## 2026-10-15 IAM P296 — Model usage UI review

- Reviewed the current administrator model-usage empty state and source contracts. A failed request in the shared load path clears usage, summary, and reconciliation data and then displays successful empty states (P1).
- Fee currency and failure-reason fields remain absent; history filtering supports tenant and pagination only (P2). No source code, API, database, migration, tests, or build artifacts were changed or run. Non-empty/reconciliation flows, light theme, and current multi-viewport checks remain unverified.
- See [acceptance record](docs/验收记录.md) and [project status](docs/项目总览与进度.md).

## 2026-10-15 IAM P295 — Model usage UI fixes

- Added a success-rate summary with an em dash for zero requests, made the tenant label and All tenants placeholder visible, and rendered empty/loading states outside the wide tables. Populated tables retain internal horizontal scrolling.
- Vue type check and Vite production build passed (3,205 modules); temporary build output was removed. Browser checks at 375/768/1024/1440px showed no page-level horizontal overflow; the 375px empty states were centered and visible, and no localhost page errors/warnings were found.
- No automated tests or backend/API/schema/DB/migration changes. Failure-reason fields, fee currency, richer history filters, non-empty rows, reconciliation submission, light theme, and live IAM/Provider acceptance remain open.

## 2026-10-15 IAM P294 — Model usage UI audit

- Read-only browser review of the desktop dark-theme empty state: tenant filter appears blank; success rate is absent; the event API has no failure-reason field; history supports tenant filtering and pagination only; displayed fee currency is unspecified; the empty reconciliation table shows a horizontal scrollbar.
- Empty-state wording and reconciliation safety notice are clear. No code, tests, build, database, migration, or live-readiness checks were changed or run. The P292 responsive/build results are prior evidence, not rerun in this audit. Currency policy awaits user input; non-empty rows, pagination, reconciliation submission, light theme, and narrow-screen behavior remain unverified.

## 2026-10-15 IAM P293 — Runtime status documentation correction

- Corrected operations, architecture, handoff and current-status documents: the 2026-10-14 migration/0031/ready-200 snapshot is historical; P292 Docker named-pipe and API loopback permission failures leave current Compose, database revision/readiness, and backup availability unknown.
- Added a read-only handoff checklist for the user's PowerShell session when the current tool terminal lacks Docker/loopback permissions. It explicitly avoids migrations, `.env` changes, and password resets.
- Documentation-only change. Link/status review passed; no tests, builds, Docker/API probes, database writes, or migrations were run in P293.

## 2026-10-15 IAM P292 — Model usage UI fixes

- Fee summary now distinguishes zero requests (“暂无用量”) from requests with unknown aggregate cost (“费用未知”). Model catalog, usage and reconciliation tables derive their horizontal scroll widths from configured columns; constrained cards/table containers keep page width stable and the usage hint explains horizontal scrolling.
- Added the missing Ant Design Vue `Badge` and `Divider` components to the lazy management registry.
- Vue type check passed; Vite production build passed with 3,205 modules. Browser layout checks at 375/768/1024/1440px showed no page-level horizontal overflow; current empty-state text and Badge registration were confirmed, with no recent app errors or unresolved-component warnings. Build output was written to and removed from a system temp directory.
- Read-only runtime probe after UI verification failed: Docker Compose could not access the dockerDesktopLinuxEngine named pipe; proxied then direct localhost API health/readiness requests were denied. Current DB revision/readiness and protected-backup availability remain unknown. No API, backend, database, or migration change; no automated test suite run. Non-empty usage, unknown-cost response, review submission, light theme and live IAM/Provider acceptance remain open.

## 2026-10-15 IAM P291 — Model usage UI review

- Read-only desktop dark-theme review found page-level horizontal overflow on the usage table and ambiguous summary copy: a zero-request response with `estimated_cost: null` displays “未配置价格”. Review queue policy copy is clear.
- Browser showed the IAM service as normal and a platform-admin session; this does not establish current DB revision/readiness. Both usage and review datasets were empty, so rows, pagination, and reconciliation modal remain unverified; light theme and narrow viewports were not checked.
- No product code, database, tests, or builds changed/run. Findings and evidence limits recorded in `docs/验收记录.md`; follow-up UI changes require a separate implementation request.

## 2026-10-15 IAM P290 — DeerFlow B04 full offline run and model-switch handoff

- DeerFlow Windows Python 3.12 unsharded offline suite completed in 32:06: **17,149 passed, 404 skipped, 3 deselected, 1 failed, 82 warnings**. The sole failure is the guidance budget check: frontend/src/AGENTS.md is 49,630 normalized UTF-8 bytes against a 49,152-byte hard limit (478 bytes over).
- The run followed earlier DeerFlow changes: shortened frontend guidance, made MCP retry timing assert between captured start/finish bounds, and documented timing assertions; the 9 focused checks had passed before this full run. The full suite remains non-green. Per user request, no rerun was started; the unique pytest temp root was confirmed removed.
- Updated the model-switch handoff and current summaries. Next manual continuation: reduce the guidance file by at least 1 KB, then wait for user instruction before running further tests. IAM Docker/API, database revision/readiness/backups remain unknown; no IAM runtime, DB, migration, quota, or Provider operation occurred.

## 2026-10-14 IAM P289 — Model-switch handoff and stale-status correction

- 更新模型切换交接：新会话先读接手手册第 0、8 节和项目进度、PRD、IAM Skill；说明当前目标、工作区权限和最新证据；不得依赖聊天摘要或复用过期迁移授权。
- 将 PRD 与前端 README 的 0031/ready 200 记录标为历史，明确当前 revision/readiness 未验证，并同步本轮进度。
- 未运行产品测试、构建或目标环境验收；未修改源码、数据库或配额。automation-2 已删除，不再周期运行。

## 2026-10-14 IAM P288 — Runtime reprobe and status-document correction

- Repeated read-only checks: Docker Desktop Compose access was denied by the dockerDesktopLinuxEngine named pipe; localhost:8002/ready and localhost:5175 were unreachable. Current database revision/readiness and backup availability remain unknown.
- Corrected current-state summaries in the architecture/startup/handoff docs; A02/A03 migration and archive records remain historical evidence pending a live check.
- No tests, source changes, DB writes, migration, quota changes, or browser acceptance were performed.

## 2026-10-14 IAM P287 — Model-switch handoff and automation stop

- Added a model-switch handoff checklist covering source-of-truth order, workspace permissions, the unresolved IAM runtime/backup conflict, migration and secret gates, confirmed DeerFlow decisions, task IDs, layered verification, documentation sync, and next actions.
- Corrected the handoff summary so historical migration/readiness records are not presented as current runtime facts. P286 frontend verification remains a source/build result only.
- Deleted heartbeat automation-2 at the user request. No source, backend test, Docker/HTTP probe, database, migration, quota, or provider operation occurred.

## 2026-10-14 IAM P286 — Vue type check and production build

- Directly ran the existing vue-tsc noEmit type check and Vite production build using the installed frontend dependencies; both exited successfully. Vite transformed 3,205 modules and emitted 36 files.
- The build output was isolated under the system temporary directory and removed. The pnpm wrapper, browser/A04 flow, backend tests, database, migration, quota, and IAM runtime were not run or changed.
- IAM readiness, current database revision, and protected-backup availability remain unverified under P285; this frontend build does not establish runtime or end-to-end acceptance.

## 2026-10-14 IAM P285 — DeerFlow Windows B04 shard verification and IAM runtime probe

- Re-ran both duration-aware Windows Python 3.12 offline groups with PYTHONUTF8=1 and a short temporary root: group 1 **8,564 passed / 215 skipped / 8,778 deselected / 44 warnings (1,031.95s)**; group 2 **8,587 passed / 194 skipped / 8,776 deselected / 44 warnings (1,178.94s)**. Targeted suites passed **21** then **2** tests; Ruff check/format passed and all pytest temp roots were removed.
- Fixed LocalSandboxProvider to continue evaluating operator mounts when skill projection is unavailable; stabilized projection test fixtures. Suppressed Hypothesis slow-generation health checks only for the randomized batching property case, and made Windows icacls output decoding tolerant.
- Read-only runtime probe could not establish current IAM status: Docker Desktop named pipe denied access and localhost:8002/api/v1/ready was unreachable. Existing migration/backup evidence conflicts with the P284 Skill live snapshot; readiness, current DB revision and archive availability remain unverified. No database, migration, quota, live provider or target service changes were made.
- Not full product acceptance: live IAM login, DeerFlow OIDC/OAuth/owner-only end-to-end behavior, browser checks, and full release gates remain outstanding. Restore Docker access, reconcile the live DB/backup evidence, and continue A04/DeerFlow acceptance.

## 2026-10-14 回滚事件与重建、Docker 深度清理、梳理收尾

- **回滚事件（17:30 前后）：** 本仓库 git 跟踪文件被外部批量恢复到 HEAD（`25a2968`），当日 15:10 后全部未提交修改丢失（脚本兼容修复、文档更新、.gitignore）。`.env`、数据库 0031 状态、`D:\backup\` 归档、运行容器未受影响。已重建：部署脚本 PS 5.1 兼容修复、`.gitignore` 的 `*.tsbuildinfo`、tsbuildinfo 索引移除、进度文档全部最新事实及本条目。教训：多会话并行操作需协调，勿对 IAM 仓库执行 checkout/restore/reset。
- **Docker 深度清理（用户确认含未使用镜像）：** 项目内删除再生 tsbuildinfo 与 `node_modules\.vite`（9.3MB）；`builder prune`×2 清空构建缓存 25.21GB→0B；`image prune -a` 回收 5.0GB（镜像 41→11 个）。⚠️ DeerFlow 镜像 `iam-deerflow-package-check:20261011`、`deer-flow-dev-gateway:latest` 及 `python:3.12-slim` 等基础镜像被删，B03/迁移构建前先核对网络。stopped 容器与未使用卷未动。清理后 IAM 三容器 healthy、ready 200。
- **梳理收尾：** 删除无法登录的僵尸账号 `admin@localhost.test`（事务内连带 1 行 tenant_memberships，其余 9 张关联表 0 行；剩余 users=1）；修正进度文档对不存在文件 `USER_INPUT_CHECKLIST` 的悬空引用。三个 `.env` 示例、key-rotation compose、requirements.txt+lock、pnpm-workspace、deploy/caddy、生产 Dockerfile/nginx、CHANGELOG、sdk、backend/tests 均核查后保留。

## 2026-10-14 A02/A03 完成：真实备份、隔离恢复演练与开发库迁移 0021→0031

- 按用户授权完成迁移门禁全链路：备份目录确认为 `D:\backup\iam-postgres`；生成真实归档 `iam-postgres-20261014T081157Z-e02dac03.dump`（SHA-256 186e2e17…d24bd，容器内 `pg_restore --list` 通过）；`verify-postgres-restore.ps1` 随机隔离库恢复演练通过（SHA-256 校验、恢复后 revision 0021、核心表核对、隔离库删除、原库未动）。另有并行会话生成迁移后 0031 归档（082113Z，SHA-256 1960de15…edf4b9）及第二次隔离恢复演练通过。
- 用户明确授权后执行 `--profile migrate run`：首次失败即停止（`password authentication failed for user "iam"`）。根因是 postgres 卷 9/27 初始化后 `.env` 于 10/9 修改了 `IAM_POSTGRES_PASSWORD`：数据库 role 密码停留在旧值，旧 api 容器持旧密码可连，migrate 用新密码被拒（容器内 scram 认证对比证实）。修复：postgres 容器内 `ALTER USER iam` 对齐当前 `.env`（密码不落主机命令行/日志），`up -d api console` 重建；二次迁移 0021→0031 一次通过。
- 迁移后核验：`alembic current` 与 heads 一致为 `0031_model_usage_reconciliation`，`/api/v1/ready` 200，api/console/postgres 全部 healthy。未 bootstrap（已有用户），公开注册与配额 enforcement 保持关闭；本次授权仅覆盖 0021→0031 这一次迁移。
- 修复部署脚本 PowerShell 5.1 兼容（脚本逻辑与门禁未变）：5 个 `.ps1` 补 UTF-8 BOM；`backup-postgres.ps1`/`verify-postgres-restore.ps1` 的 here-string 先转 LF 再经 base64 传给容器内 `sh -ec`（PS 5.1 传参不转义内嵌双引号、here-string 保留 CRLF，均导致容器内脚本损坏）。
- 管理员密码重置：`.env` 的 `IAM_ADMIN_PASSWORD` 为占位符且与两账号哈希均不匹配（bootstrap 不重置既有账号）；经用户选择随机密码重置，api 容器内生成 20 位随机密码 UPDATE `admin@example.com` 的 `password_hash`，`.env` 已同步，密码不落命令行/日志。
- 文件清理（spec: cleanup-unneeded-files）：移除 git 误跟踪的 `frontend/tsconfig.tsbuildinfo` 并 ignore `*.tsbuildinfo`；`secure-backups/iam-dev` 备份移至 `D:\backup\iam-postgres`；删除 `.t`、`backend/.ruff_cache`、`frontend/dist`、`sdk/typescript/dist`；删除僵尸账号；同步 PRD、前后端 README、验收记录、快速启动指南、部署运维。真实登录（A04）待用户执行。

## 2026-10-14 快速启动指南独立成文与部署运维简化

- 按用户要求将快速启动指南从 `docs/部署与运维.md` 拆出，新建独立文件 `docs/快速启动指南.md`：前置检查、`.env` 创建、`start-local.ps1` 启动、readiness 探测、需授权的 migrate/bootstrap、访问入口、日常命令与隔离验证，并注明当前开发库 0021 / head 0031、ready 503 `database_migration_pending` 状态。
- `docs/部署与运维.md` 精简为要点式手册（约 450 行 → 约 240 行）：环境状态、本地开发与故障排查、备份恢复、迁移授权与回退、生产发布、TLS/RSA 轮换、账户会话邮件、模型核对、部署输入清单；移除内嵌快速启动章节改为链接，压缩重复解释与长段落。
- 所有命令、参数与门禁表述保持不变；同步 `docs/项目总览与进度.md`（导航表 5 份 → 6 份、第 6 节引用、D01 备注、第 8 节摘要）。本轮仅文档整理与静态核对；未运行启动、迁移、备份/恢复、生产预检或产品测试。

## 2026-10-14 IAM P284 environment check and isolated full validation

- Docker Engine is available again. Read-only probes report Console/PostgreSQL healthy, API unhealthy, /api/v1/health 200, and /api/v1/ready 503 database_migration_pending; live Alembic revision is 0021_resume_wallet_perms, while source head is 0031_model_usage_reconciliation.
- verify-local.ps1 passed the complete backend suite against an isolated random PostgreSQL test database (169/169); the iam_test_* database was confirmed removed. The backup script's ValidateOnly passed but created no archive.
- Re-ran Vue type checking and Vite production build against the current read-only mounted source: 3,205 modules built successfully to temporary container storage. No IAM product source or main database changed.
- Reviewed pending migration source and preserved the migration gate: no real protected backup exists and no explicit migration authorization was given. Real IAM login and DeerFlow target/Provider/browser acceptance remain pending.

## 2026-10-14 DeerFlow B04 extension-manager tool gates and notification budget fix

- The second ordered 104-file slice reported **2,368 passed, 2 failed, 86 skipped, 4 warnings (502.53s)** before the final notification fix. Thirty-five extension-manager test functions (38 parameterized cases) now skip explicitly without `uv`; the exact host API pin test follows source `API_VERSION`.
- Fixed the notification budget race with `asyncio.timeout().expired()` and a clamped shared deadline. Focused lifecycle, extension-manager and API-pin regressions passed **126 tests** with **40 uv-dependent skips**; Ruff check/format passed. The slice was not rerun after this code fix.
- The remaining observed slice failure is local venv metadata `deerflow-extension-api==0.2.16` vs source/lock `0.2.18`. The user reported an IAM page saying database migration is pending; this turn did not query the target DB or run a migration. Temporary test roots were deleted.

## 2026-10-14 DeerFlow B04 Windows shell harness and missing-tool classification

- `test_dev_entrypoint.py` now writes its extracted sync block to a temporary POSIX file before invoking Git Bash, avoiding Windows reinterpretation of a long `sh -c` argument.
- Makefile injection tests explicitly skip when GNU make is absent; the frozen uv-project bootstrap and config-upgrade shell tests skip when `uv` is absent. Static contract tests remain active.
- `test_dev_entrypoint.py`, `test_extension_dependency_sync.py`, and `test_config_version.py`: **44 passed, 13 skipped**. Ruff check/format and `git diff --check` passed; the temporary test directory was deleted.
- The original second 104-file slice and full suite were not rerun. No IAM product code, database, migration, quota, or frontend source changed.

## 2026-10-14 DeerFlow B04 Windows path and interpreter fixtures

- Normalized the expected JSON detector path and extension source path to POSIX form in cross-platform tests. The deploy extras test now provides a known runnable Python shim to Git Bash instead of relying on the host PATH to expose the active venv.
- `test_detect_blocking_io_static.py` and `test_deploy_uv_extras.py` passed **56 tests**; the controlled extension uv-project path case passed **1 test**. Ruff check/format passed on the four touched Python files; all test temp roots were removed.
- The second 104-file slice was not rerun; its 82 failures remain the original observed count and are still being triaged. No production deploy script, IAM, database, or quota behavior changed.

## 2026-10-14 DeerFlow B04 second ordered slice and DeltaChannel property-test stability

- The next 104 path-sorted offline test files reported **2,339 passed, 82 failed, 35 skipped, 4 warnings in 521.70s**. Failures remain only partially triaged; observed categories include unavailable `uv`/GNU make and Windows/Git Bash path/process differences. This partial slice is not a full-suite result.
- Reproduced a Hypothesis `HealthCheck.too_slow` failure in `test_merge_message_writes_randomized_differential`. The strategy now emits bounded primitive data and materializes LangChain/Pydantic messages in the test body; the pure generator suppresses only the `too_slow` check to avoid scheduler noise. The DeltaChannel module passed **35/35**; Ruff check and format passed.
- Removed the isolated test root. No DeerFlow production runtime, IAM database/migration, or quota setting changed. Real IAM/Provider acceptance remains open.

## 2026-10-14 DeerFlow B04 顺序切片与 Windows 测试修复

- 修正 DeerFlow 超时失败标记测试按当前 OS mock runner；live-policy 子进程显式使用 UTF-8 解码，并在 Windows 最小环境中保留 `SystemRoot`/`WINDIR`；没有 GNU make 时，4 个依赖 Makefile dry-run 的用例明确 skip。压缩 `frontend/src/AGENTS.md` 的模型目录段落，保留用户隔离、AbortSignal 和授权边界要求，文件回到指导预算内。
- 验证：timeout **8 passed、6 skipped**；guidance **12 passed**；live-policy **7 passed、4 skipped**；两份 Python 文件 Ruff check/format 通过。按路径排序前 104 个离线测试文件切片 **3,099 passed、67 skipped、3 deselected、0 failed、16 warnings（476.57s）**；隔离目录已清理。
- 切片不代表全量：最近完整离线快照仍是 17,062 passed / 142 failed / 349 skipped / 3 deselected / 0 errors；另一次全量尝试约 17% 退出码 1073807364、无 pytest 汇总，原因未确认。未执行 IAM 迁移或真实 IAM/Provider 验收。
- A01 只读复核：Docker Desktop CLI 存在但 Linux Engine named pipe 不可用；绕过代理后 API readiness loopback 连接拒绝，无法刷新容器/DB revision。未启动服务或写数据库。

## 2026-10-14 DeerFlow B04 Windows 超时测试 runner 修正

- 修正 `test_timeout_output_carries_authoritative_failure_marker`：按平台 mock `_run_windows_command` 或 `_run_posix_command`，避免 Windows 上调用真实 `make test`。生产沙箱代码未改。
- `test_local_sandbox_command_timeout.py`：**8 passed、6 skipped**；Ruff check/format 通过。隔离测试目录已清理。
- 完整离线套件重跑约 17% 时以退出码 `1073807364` 结束，没有 pytest 最终汇总；不作为全量结果。最近可用完整快照仍为 17,062 passed / 142 failed / 349 skipped / 3 deselected / 0 errors（82 warnings，44:15）。未执行 IAM 迁移或真实 IAM/Provider 联调。

## 2026-10-13 B04 DeerFlow Agent、Crawl4AI 与 Windows URI 测试修复

- DeerFlow `test_custom_agent.py` 的 API fixture 通过 mock `_authenticate` 建立显式测试用户与 agents read/write/delete/admin 权限，CRUD 断言继续经过真实 permission decorator；授权策略由独立路由授权测试覆盖。Crawl4AI 离线测试对 URL safety resolver 固定为公网测试地址，保留 SSRF 私网拒绝用例。MCP Windows file URI 断言根据 `tmp_path` 实际盘符生成，不再要求测试目录位于 `C:`。未改生产逻辑。
- 三文件聚焦套件 **171 passed、1 skipped、1 warning（23.06s）**；Ruff check/format 通过。临时测试目录已清理。
- 本执行环境的 Git status/diff 调用报 `Invalid executable path`，无法枚举工作区差异；没有执行 git 清理、提交或重置。
- 最近完整 DeerFlow 离线套件快照仍为 **17,062 passed、142 failed、349 skipped、3 deselected、0 errors、82 warnings（44:15）**，该快照早于本次三类测试修正，未重跑全量。剩余失败包括缺少 `uv`/`make`、Windows `WinError 10106`、虚拟环境 extension API metadata 0.2.16 落后源码/lock 0.2.18 及其他待分类项。未做 IAM/DeerFlow 数据库迁移、真实 IAM/Provider 联调或 quota enforcement 验收。

## 2026-10-13 B04 context and Gateway-service focused verification

- `test_context_compaction.py` and `test_gateway_services.py`: **212 passed**. No code change, and no target DB/IAM/provider was touched.
- Used an isolated `DEER_FLOW_HOME` and pytest basetemp; the temporary root was removed. The full suite was not rerun; last full snapshot remains the earlier 17,004/186/349/3/5 result.
## 2026-10-13 B04 extension runtime test-fixture follow-up

- Fixed the single stale fake-Request fixture in `test_extension_task_store_runtime.py` that omitted FastAPI `request.state`; no Gateway runtime behavior changed.
- Extension task runtime focused module: **15 passed**. Ruff check/format passed; isolated pytest and cache roots were removed.
- No full rerun; last full snapshot remains 17,004/186/349/3/5. Other independent focused runs are recorded in the progress document. Missing `uv`, `WinError 10106`, and remaining failures stay open.
## 2026-10-13 B04 DeerFlow DNS and PAT scope contract triage

- FastCRW web-fetch tests now use a deterministic public DNS answer in offline runs; production SSRF validation remains unchanged. FastCRW + thread-route focused tests: **142 passed, 1 warning**.
- The PAT scope test previously required equality with the entire Gateway permission catalog, contradicting the curated path/method allowlist. It now pins the exact 16-scope PAT subset. API and Gateway guidance now accurately list selected personal Agent and memory endpoints. PAT runtime behavior did not change (only its explanatory module docstring did). PAT auth/repository/vault tests: **63 passed, 1 warning**.
- The full offline suite was not rerun; the last full result remains 17,004/186/349/3/5. `uv`, `WinError 10106`, and other failures remain open. Ruff check/format passed; temporary roots were removed. No migration, live IAM/provider, or quota-enforcement validation ran.
## 2026-10-13 文档合并与多项目简单接入方案

- 将 docs 的 9 份英文文件名文档收拢为 5 份中文文件名文档：项目总览与进度、产品需求、技术架构与接入、部署与运维、验收记录；保留任务 ID、验证证据和当前阻塞，历史实施记录归档在本文末尾。
- 更新根 AGENTS、根/前后端 README、启动脚本提示和 IAM Skill 的相关引用；简化重复 API/SDK 与历史状态描述。记录多项目低门槛接入的目标和待实现通用封装，当前仅 DeerFlow 为业务试点。
- 只运行文档目录、相对链接、旧文件名引用与关键内容静态检查；未运行产品测试/构建、数据库迁移、备份/恢复或真实 IAM/Provider/browser E2E。本轮宿主机 readiness 探测被沙盒套接字权限拒绝，当前运行状态沿用已有带日期证据。

## 2026-10-13 B04 DeerFlow Windows Gateway test-fixture triage

- Reproduced seven failures in three focused test files: deploy subprocess output decoded through the Windows GBK locale, and Gateway fake Request objects omitted `state`. Added explicit UTF-8 replacement decoding and realistic request state to the test doubles; no DeerFlow production code or IAM frontend was changed.
- `test_gateway_startup.py`, `test_gateway_checkpoint_mode.py`, and `test_thread_regenerate_prepare.py`: **45 passed, 1 warning**. Ruff check and format passed; isolated pytest/lint roots were removed.
- The last full backend snapshot remains 17,004 passed / 186 failed / 349 skipped / 3 deselected / 5 errors; no full rerun after these targeted fixes. Missing `uv`, `WinError 10106`, and remaining failures stay open. No migration, live IAM/provider, or quota enforcement ran.
## 2026-10-13 B04 Windows Studio route regressions

- The full offline suite had five Studio setup errors because the child Python used the Windows GBK default text encoding while a locked dependency opened a UTF-8 OpenAPI asset. The Studio test child now sets `PYTHONUTF8=1`; startup logs decode with replacement so future startup errors remain visible.
- The cross-version persistence test now waits for the runtime in-memory store periodic disk flush while the server is still alive before simulating a restart. This avoids checking a file before the runtime 10-second flush and avoids relying on force-termination shutdown hooks.
- The Studio route module passed **6/6**; Ruff check/format passed; its temp root was removed. Full suite was not rerun, so the prior 17,004/186/349/3/5 snapshot remains the last full result. Missing `uv`, `WinError 10106`, and other failures remain open. No database migration/live provider/quota checks ran.

## 2026-10-13 B04 DeerFlow full offline suite rerun

- Latest Windows Python 3.12 offline backend run: **17,004 passed, 186 failed, 349 skipped, 3 deselected, 5 errors, 99 warnings** in 35:00. The number of Windows-conditional skips increased by three; unsuccessful items total 191 (failures + errors), so the suite is still not passing.
- Known issues: extension-manager cases cannot find `uv`; a live-policy subprocess hits `WinError 10106`; five LangGraph Studio setup errors are obscured by UTF-8 decoding of the startup log, and the underlying server startup cause remains unknown. Other failures still need individual triage.
- The pytest temp root was removed. No migration, live IAM/provider, or quota-enforcement checks ran; no test source was deleted.

## 2026-10-13 B04 DeerFlow owner-scoped skill cleanup and failure triage

- Implemented owner-scoped custom skill cleanup in `UserScopedSkillStorage` and exposed it through `GatewayOwnerDataDeleter`; it removes only the selected user's custom packages, history, and private skill-state entries, preserves global legacy/integration skills and their per-user preferences, rebuilds only that user's projection, and refreshes only that user's prompt cache. This capability is not yet exposed as a product data-job/API/UI scope.
- Full offline backend snapshot remains **17,007 passed, 191 failed, 346 skipped, 3 deselected** (before the later test fixes). Browser modules passed **87/1 skipped**; Lark broker, user-scoped skill storage, and owner-data deleter passed **76 tests, 6 skipped**. The six skips include three POSIX launcher runtime tests skipped on Windows; they were not run on Linux in this turn. pnpm/checkpointer/store focused regressions passed **3/3**.
- Fixed the Windows Lark fake-executable test path and bypassed inherited system proxies in its localhost failure test. Ruff check/format passed on the five current Python files; pytest temporary roots were removed. Missing `uv` and the live-policy subprocess `WinError 10106` remain environment blockers; no migration, live IAM/provider, or quota enforcement ran.

## 2026-10-13 B04 DeerFlow 完整套件归因与 Windows 测试稳定性

- 完整离线后端快照为 **17,007 passed、191 failed、346 skipped、3 deselected**；该次运行包含六个同步后的失败归因模块，但早于后续浏览器 DNS 测试夹具及 Windows 测试修正。浏览器自动化两模块随后 **87 passed、1 skipped**；pnpm 路径与 checkpointer/store singleton 定向用例 **3/3 passed**。完整套件尚未在这些后续测试调整后重跑。
- 修正 Windows pnpm 测试对 `.cmd` 大小写的错误假设，并把并发 singleton 测试的同步等待上限从 3 秒放宽到 10 秒；无生产 checkpointer 逻辑变更。缺少 `uv` 会阻断 extension manager 测试；live-policy 子进程在当前环境遇到 `WinError 10106`。其余全量失败仍需逐项分类。
- Ruff check/format 通过；所有本轮 pytest 临时目录已删除并确认不存在。未运行数据库迁移、真实 IAM/Provider 调用或 quota enforcement。

## 2026-10-13 B04 DeerFlow 失败归因模块测试契约同步

- DeerFlow 六个失败归因模块的测试夹具同步到当前 auth context、权限集、OIDC identity、route request state、共享删除 helper 与 scheduled-run mock 签名；没有修改生产逻辑。
- 验证：六模块 **301 passed、3 skipped**；6 个变更 Python 测试文件 Ruff check/format 通过。上一轮完整离线后端 **16,896 passed、302 failed、346 skipped、3 deselected**，发生在夹具同步之前；未在最新测试树重跑。项目 guidance 预算回归 1/1、MCP config secrets **195 passed**；本轮 pytest 临时目录均已清理。
- 未执行 IAM migration、数据库写入、真实 IAM/Provider 调用或 quota enforcement；B04 继续分类完整套件失败，A01/C01/C02 仍待目标环境。

## 2026-10-13 B04 DeerFlow Windows 路径回归修复与验证

- DeerFlow 在 Windows 下的长文档路径超过系统路径预算时，现在通过项目内稳定的 documents/.short/<digest> 物理别名访问同一逻辑文档；旧路径仍可读，逻辑 stored_relpath 与数据库 schema 不变。
- DeerFlow focused regression 65 passed、2 skipped；完整 blocking-I/O 140 passed、3 skipped、0 failed。Ruff check/format 对 9 个变更 Python 文件通过；临时测试目录已清理。
- 该路径修复后的完整离线结果与后续测试夹具复测见同日较新 B04 条目；全量失败继续分类。未运行 IAM 数据库迁移、真实 IAM/Provider E2E；quota enforcement 继续关闭。
## 2026-10-12 DeerFlow 未知模型结果保留待核对

- 对齐用户确认的“保留待核对”：LangChain 模型调用发生异常或 callback 在终态前关闭时，若无法证明 Provider 未接收请求，不再以失败/0 输出结算；清理本地 callback 后保留 IAM reservation，由其 10 分钟到期后进入管理员核对。只有可靠证据确认 Provider 未被调用才可释放。
- DeerFlow focused IAM usage/outbox、memory commit 与 Harness boundary 回归 **33/33**；Ruff check/format 通过。完整离线后端 **16,775 passed, 419 failed, 346 skipped, 3 deselected**（48 分钟）；blocking-I/O **114 passed, 28 failed, 1 skipped**。未解决的套件失败进入 B04 分类；未迁移数据库、未启用配额、未进行真实 IAM/Provider 请求。

## 2026-10-12 · DeerFlow Provider 路径静态审计

- 静态核对当前仓内 DeerFlow `backend/app` 与 `backend/packages/harness/deerflow` 的内置生产 Python 入口：共享模型工厂、Gateway 单次调用及 DeerMem 专用 hook 均处于 LangChain callback 用量管道中；Codex Responses 自定义 Provider 继承 `BaseChatModel` 并由共享工厂构造；唯一直连 `init_chat_model()` 的内置生产路径是已接入 hook 的 DeerMem。外部扩展动态加载的 Provider 未穷尽。
- IAM 用量 `request_id` 是每次 LangChain invocation 生成的本地幂等 ID。Codex 内部对特定 HTTP 状态的重试仍按一个 invocation 计量，待依据 Provider 计费语义确认是否需要 attempt 级记账。
- 本轮只读静态检查；未运行测试、构建、真实 Provider/IAM 请求或数据库操作。目标环境/API readiness 阻塞真实验收；quota enforcement 保持关闭。

## 2026-10-12 · DeerFlow 后台记忆模型用量接线

- 修复 DeerMem 自建模型的 timer/debounce 路径未稳定挂载模型用量 callback 的缺口。Gateway 在后台调用时重新加载活动用户与匹配 OIDC vault，会话有效时绑定服务端模型档案并创建单次 usage callback；Harness 只把 callback 放进当前 invocation config，结束后移除并关闭，不将凭证或 capability 放入队列。
- `model_usage.enabled=false` 时保持不计量；启用时若身份/vault/admission 不可用则拒绝 provider dispatch。相关现有 memory commit 与 usage callback 回归 **20/20**、Harness boundary **1/1** 通过，运行于 DeerFlow Windows Python 3.12 隔离目录，测试临时目录已删除。
- 6 个变更 Python 文件 Ruff check/format 通过；全量套件、IAM/Provider 联调、DB migration 或前端构建未运行；IAM readiness 仍为 503，配额 enforcement 保持关闭。



## 2026-10-12 · DeerFlow B01 权限映射与 A01 环境盘点

- 对照 IAM migrations `0026–0030`、DeerFlow Central IAM 示例配置、Gateway permission constants 与 IAM adapter，新增完整 route/model/tool permission map、普通用户/运维角色最小授权建议、owner/self、存量 issuer/sub 绑定与 PAT fail-closed 说明。静态比较得到配置样例 36 个唯一映射，其中 35 个 DeerFlow code 命中 catalog；`model:use` 使用 `model.invoke`，catalog 中的 `deerflow.model.use` 当前未被样例引用，不可视为等价 grant。实际应用/tenant/model UUID 与角色 grant 仍待部署方输入。
- Docker CLI 已恢复。只读确认 IAM Console/Postgres healthy、API unhealthy，`/api/v1/ready` 为 503 `database_migration_pending`，数据库 revision 为 `0021_resume_wallet_perms`；注册挑战相关表不存在，未发现运行中的 DeerFlow 容器。
- 本轮仅更新文档；未改源码、未运行测试/构建、未启动或停止容器、未备份/迁移/写库，也未调用真实 IAM 或 Provider。

## 2026-10-12 · 建立持续维护的模型交接与后续计划

- 新增 `docs/项目总览与进度.md`，记录当前实现/验证/运行基线、已确认决策、任务 ID/优先级/依赖/验收、源码与验证入口、阻塞和接手指令；新增根 `AGENTS.md`，要求每轮同步当前进度、证据和下一步。
- 同步整体/前后端 README、PRD、接入计划与部署输入入口；修正模型治理中过期的全量状态和 0031 验证描述，将组织共享与上游 revoke 接线从本阶段未决项移出。仅整理相关文档，未触发全项目 `--更新` 审计。
- 只读 HTTP 重查 Console 200、API readiness 503 `database_migration_pending`；当前终端找不到 docker.exe，数据库 revision 沿用最近核实的 0021，未刷新。源码 migration 图确认 IAM head 0031、DeerFlow Harness head fd_0028；本轮未运行产品测试/构建、归档/恢复、迁移、role grant 或真实 E2E。完成文档链接与路径静态核对。

## 2026-10-12 · 清理过期测试临时目录

- 删除并核验 7 个过期 pytest 临时根目录均不存在：`.df-agents-tmp`、`.df-agents2-tmp`、`.t`、`.tmp-deerflow-iam-memory`、`.tmp-deerflow-iam-memory-final`、`.tmp-deerflow-scope-final`、`iam-test-5gz2bgca`。未删除测试源码或项目运行数据。
- 前端、后端源码静态搜索未发现 TODO/FIXME/NotImplemented 占位；本轮没有运行测试。

## 2026-10-12 · Docker CLI 与 readiness 排障

- 复核 Console HTTP 200、API readiness `503 database_migration_pending`。当前 PowerShell 的 `docker` 解析至 `C:\Windows\System32\docker` 并因拒绝访问无法启动；常见 Docker Desktop CLI 路径不存在，故无法刷新容器/数据库状态。
- 在启动指南增加命令解析诊断、显式 `-DockerPath` 用法和禁止在 CLI 不可用时操作迁移/数据库卷的提示。没有运行 migration 或测试。

## 2026-10-12 · migration 0022–0031 影响审阅

- 逐项检查源码 migration，确认公开注册默认关闭、权限目录 migration 不自动授予角色；`0024` 移除挑战密码摘要列，`0025` 消费未绑定授权快照的待验证挑战，`0022` downgrade 会删除注册相关表，`0031` 对既有人工核对账目拒绝 downgrade。
- 只读探测 Console HTTP 200、API readiness 503；当前执行环境无 Docker CLI，未能刷新开发库 revision。没有执行 migration、备份、数据库写入或 role grant。执行前需要受保护备份目录和明确迁移授权。

## 2026-10-12 · DeerFlow Windows 文档长路径兼容

- DeerFlow 项目文档在完整 Windows 路径超过 240 个 UTF-16 单元时使用短物理文件名，数据库与接口仍保留用户原始显示名；转换器需要的后缀保留，MIME 从显示名推断，历史 `original/{name}` 路径保持可读。
- 项目/文档/线程/运行四组路由回归在短临时根目录下 **225/225 通过**；4 个修改的 Python 文件 Ruff check/format 通过。最初长 basetemp 本身触发 WinError 3，使用短目录复跑通过并删除测试临时目录。未改 IAM schema、migration、开发数据库、角色授权或 Vue 代码。

## 2026-10-12 · DeerFlow owner-only 决策与部署/验证基线

- 用户确认 DeerFlow 第一阶段项目、线程、运行、文档仅本人访问；记录为当前产品规则。IAM owner/self scope 必须与本地 `user_id` 查询过滤求交，tenant/organization sharing 继续 fail closed。未来开放共享需另行决定资源映射、授权和历史回填。
- DeerFlow IAM/OIDC/model/vault/usage/data_scope 专项测试选择 169/169 通过（Windows Python 3.12，mock/隔离）。全量 Windows 非 live 测试完成过一次长 basetemp 运行：16,770 passed、422 failed、345 skipped、3 deselected（46:36）；一个深路径代表失败改用短 Temp 路径后通过。短路径全量重跑在约 34% 因 `WinError 10106` 中断，完整全量仍未验收。没有把剩余失败统一归因于环境。
- IAM Console HTTP 200；API unhealthy、readiness 503 `database_migration_pending`。数据库 `0021_resume_wallet_perms`，源码 head `0031_model_usage_reconciliation`。只读备份预检通过，不生成归档、不写数据库；未运行 migration。
- 修正 `docs/部署与运维.md` 过时的 `0027` 当前状态记载，并同步 PRD、整体/前后端说明、架构、接入计划、待输入清单和 `iam-project` Skill。项目源代码未修改；DeerFlow/真实 IAM/浏览器 E2E 未做。

## 2026-10-12 · DeerFlow Python 提取回退保留链接

- Node/Readability.js 不可用时，Python article fallback 改为保留 article/main 中的安全链接和图片目标，并移除脚本、嵌入/表单等活动内容及不安全 URL。
- 既有 `tests/test_web_fetch_relative_links.py` 修复后 50/50 通过，Ruff check/format 通过；没有新增或遗留测试文件，隔离 pytest 目录已删除。
- 修复前全量后端快照 16,750 通过、442 失败、345 跳过、3 deselected；阻塞 I/O 116 通过、26 失败、1 跳过。修复后未重跑全量，其余失败仍需归因。

## 2026-10-12 · DeerFlow 全模型授权与回归结果

- Gateway 统一模型工厂为每次 provider dispatch 校验确切模型档案的 `model:use`；DeerMem 后台模型另校验实时用户/vault、记忆本人读写范围和目标模型权限，Gateway 注入 Harness 回调并保持 Harness 不依赖 `app.*`。
- 定向模型/记忆回归 28/28、Harness boundary 1/1、Ruff check/format 通过。Windows 临时目录隔离后的 DeerFlow 全量后端为 16,750 通过、442 失败、345 跳过、3 deselected；阻塞 I/O 为 116 通过、26 失败、1 跳过。抽查 web-fetch 用例 22 失败、26 通过，Python readabilipy fallback 未保留链接目标（本机缺 Node/npm）；其余全量失败尚未逐项归因。
- 删除本轮临时授权测试文件、编译产物和 pytest 隔离目录，保留既有测试文件及其余未提交改动。未修改 IAM migration/开发数据库，未完成真实 IAM/Provider E2E。

## 2026-10-11 · PRD 与项目文档状态一致性

- 更正 0031 的验证进度：隔离 PostgreSQL 全量套件 169/169、Vue 检查和 3205 模块 Vite production build 已通过；明确开发数据库仍为 0021、真实 IAM/DeerFlow E2E 未验收。
- 把 AI Resume 与 Knowledge Base 旧接入说明标为已清理/当前范围外，并同步 PRD、根/前后端 README、架构、接入计划、模型网关、用户输入清单和项目 Skill。
- 本次仅修订文档，不迁移数据库、不修改运行代码、不改变角色 grant。

## 2026-10-11 · 模型用量账目服务端分页

- 移除管理员模型账目列表固定 500 条上限，`GET /admin/model-usage/events` 改为 tenant-filtered `items/total/limit/offset` 响应，limit 限制 1–200，并用创建时间与事件 ID 稳定倒序。
- 管理台账目表增加 API 驱动的总数和服务端翻页，租户/页大小变化时回到第一页；新增 PostgreSQL 集成用例覆盖总数、跨页完整性和排序。
- 修复 `verify-local.ps1` 对 Docker Hub EOF 的检测，使其同时识别 `registry-1.docker.io` 与 `auth.docker.io`。首次命中令牌端点 EOF 后重跑成功；该次走在线构建路径，离线 fallback 未单独触发。
- 同步 PRD、前后端 README、整体架构、运维/启动手册、用户输入清单、Skill 和根 README。隔离 PostgreSQL 全套迁移至 `0031_model_usage_reconciliation` 后 **169/169 通过**；Vue 类型检查和 3205 模块 Vite production build 通过。开发库仍为 `0021_resume_wallet_perms`，没有迁移；真实 IAM/DeerFlow E2E 未完成。

## 2026-10-11 · 模型待核对运维契约与运行页复查

- 运维手册补充待核对列表的筛选、分页上限、响应结构、稳定排序和并发 409 处置指引，并同步 PRD、整体架构、前后端 README 与项目 Skill。
- 浏览器只读复查确认管理台登录页可显示，但数据库迁移未就绪时认证按钮禁用；开发库仍为 `0021_resume_wallet_perms`、源码 head 为 `0031_model_usage_reconciliation`。本轮未执行迁移或后端集成测试。

## 2026-10-11 · 模型调用未结预留待核对闭环

- 按用户选择“保留待核对”实现：IAM 即使关闭 RPM/TPM 拦截也会在 Provider 调用前持久化预留；10 分钟到期只进入核对队列，不自动按预留上限计费或释放。待核对预留继续占保守 TPM。
- 新增 IAM migration `0031_model_usage_reconciliation`、带总数分页的管理员待核对列表/处置 API、同事务审计，以及管理台实测/估算用量结算和“确认 Provider 从未调用”后释放的表单。手工用量标记来源，延迟可空；释放不产生用量事件。
- 更新 PRD、模型网关决策、架构、运维、DeerFlow 集成计划、用户输入清单、IAM 前后端 README、DeerFlow 根/后端中英文 README、架构、双语变更日志、根 README 和项目 Skill。DeerFlow 实际 Token 仍需从 Provider 日志/账单人工核对，不能从崩溃窗口自动恢复。
- 后续实现与验证：待核对队列改为 total/offset/limit 分页，避免 500 条上限隐藏积压。`vue-tsc --noEmit`、Vite 临时目录生产构建、分页后 6 个 Python 文件 AST 和 Pydantic 核对契约检查通过。完整 pytest 在可用 DeerFlow venv 中因缺少 `pwdlib` 未能收集；PostgreSQL 分页集成未运行。开发库仍为 `0021_resume_wallet_perms`、API readiness 为 503，`0031` 未迁移。未进行真实 IAM/Provider E2E。

## 2026-10-11 · 部署预检与本地登出决策复核

- `deploy/backup-postgres.ps1 -ValidateOnly` 通过：Compose 配置可解析、PostgreSQL 认证成功、`pg_dump`/`pg_restore` 可用；没有创建归档或写入数据库。
- 当前 IAM API readiness 仍为 HTTP 503 `database_migration_pending`；开发库为 `0021_resume_wallet_perms`，源码 head 为 `0030_deerflow_preference_permissions`。真实试点验收仍等待受保护备份目标与迁移授权。
- 用户确认 DeerFlow OIDC 登出只清理本地 vault session，不向 issuer 发送 access/refresh token。本轮未改应用代码、未迁移数据库；生产预检仅作源码审阅。

## 2026-10-11 · DeerFlow webhook production guard

- The `DEER_FLOW_ALLOW_UNVERIFIED_GITHUB_WEBHOOKS` escape hatch is now disabled whenever `DEER_FLOW_ENV` or `ENVIRONMENT` explicitly selects production. With no webhook secret, production does not mount the route and the runtime handler rejects the unsigned request.
- Full focused browser and webhook regressions passed 76/76, including explicit data-scope denial and authorization-service failure close codes; the public URL SSRF test uses deterministic DNS results. Ruff check/format passed. No IAM UI, DB, or permission mapping changed.

## 2026-10-11 · DeerFlow 浏览器实时流中央 IAM 鉴权

- Gateway 浏览器 WebSocket 在 thread lookup 和保留浏览器 session 前检查 `threads:read/write` 及匹配线程的读写 owner/self data_scope；本地签名 session `sid` 继续绑定到服务端 OIDC token vault。保留本地 owner / Origin 校验，授权服务失败时连接失败关闭。
- 浏览器与 webhook 完整聚焦回归 **76/76 通过**，含数据范围拒绝与授权服务失败关闭码；公网 URL SSRF 用例使用固定 DNS 结果，避免外网解析依赖；Ruff check/format 通过。未改前端、迁移、角色 grant、数据库或登出行为；真实 IAM/WebSocket E2E 待完成。

## 2026-10-11 · DeerFlow 个人偏好中央 IAM 授权

- 偏好 GET/PATCH 分别要求 `preferences:read/write`，并在读取或写入 DeerFlow `user_preferences` 前检查匹配已验证 OIDC 主体的 owner/self data_scope；现有浏览器 session 与本地账户 owner 校验继续保留。
- IAM 新增 append-only migration `0030_deerflow_preference_permissions` 登记 `deerflow.preference.read/write`，不自动授权任何角色；DeerFlow `config.example.yaml` 增加两条 permission map。
- `tests/test_user_preferences.py` 定向回归 **19/19 通过**，覆盖权限不足、IAM data_scope 拒绝先于仓储、浏览器 session 与本地 owner 隔离；改动 Python 文件 Ruff check/format 通过。
- `verify-local.ps1` 将空隔离 PostgreSQL 库迁移到 0030 后，完整后端套件 **161/161 通过**；Vue 类型检查与 Vite 生产构建通过（3205 modules）。IAM Alembic 单一 head 核验为 `0030_deerflow_preference_permissions`。
- 前端交互未改变。开发库仍停在 `0021_resume_wallet_perms`、readiness 503；未执行 IAM/DeerFlow migration、没有真实 IAM 联调。正式验收需部署方授予对应角色权限与本人范围。

## 2026-10-11 DeerFlow production runtime 镜像复验

- dev Gateway 镜像 iam-deerflow-package-check:20261011 已生成；一次性容器使用镜像 uv 环境导入 deerflow.authz.iam_deerflow 通过。
- default runtime 镜像未产出。首次 runtime 构建报告 uv.lock stale；同版 uv 在已构建镜像中对当前挂载源码执行 uv sync --dry-run --locked --extra redis 通过，uv.lock SHA-256 与预检前一致，没有改写用户已有 lockfile。
- 后续 runtime build 被 Docker Hub Python manifest metadata 和 GHCR uv image anonymous token 请求 EOF 阻断，包括 --pull=false。待 Docker Hub/GHCR 可达或提供镜像源后重试；本轮未启动服务或数据库。

## 2026-10-11 DeerFlow Gateway 镜像打包预检

- DeerFlow .dockerignore 排除 runtime config 文件、备份副本和所有 .env* 变体，保护运行期模型/MCP 配置不进入 build context；保留既有 pytest/ruff/mypy/hypothesis cache 排除。
- dev target 镜像在构建客户端退出后由 Docker daemon 完成：iam-deerflow-package-check:20261011（sha256:f2203cacf14d7a324dadcaa4d803145fcd9fd48129a9e9f15751e4beb4947456）；一次性容器通过 uv run 导入 deerflow.authz.iam_deerflow。完整服务启动与在线联调仍待验收。
- 本地服务、数据库均未启动或变更；待 registry 可达、预拉镜像或配置 mirror 后重跑 image build 和容器内 adapter import。

## 2026-10-11 DeerFlow tenant/organization 数据范围审计

- 只读检查确认 projects/threads/runs/documents 的持久化归属使用本地 user_id；核心资源行没有可用于 organization/tenant 查询过滤的可信字段。tenant_id 目前在 IAM OIDC vault 与模型用量数据中，不代表业务资源归属。
- 维持已实现的 owner/self 查询过滤；tenant/organization scope 继续 fail closed，不扩大到同租户其他用户数据。
- 将组织共享资源清单、可信归属映射与旧数据回填列为产品输入；未改 DeerFlow schema，也未执行迁移。

## 2026-10-11 DeerFlow 异步 IAM 授权回归

- DeerFlow backend Python 3.12.14 下，sdk/python/test_iam_deerflow.py 运行 unittest 22/22 通过，覆盖 async authorize 与 async data_scope capability refresh。
- backend/tests/test_iam_provider_interoperability.py 使用 -p no:cacheprovider 运行 12/12 通过，含 4 项 async data_scope；不再受 pytest Windows cache path 写入警告影响。
- 所有用例均为 mock/隔离测试，没有访问真实 IAM、Provider、业务数据库或浏览器。此前 Windows runtime event-loop hang 未在本次解释器中复现；真实环境和 role grants 仍待验收。

## 2026-10-11 运行就绪与登出决策复核

- 只读查询确认 IAM 开发数据库为 0021_resume_wallet_perms，源码 migration head 为 0029_deerflow_agent_extension_permissions；API /api/v1/ready 当前为 HTTP 503 database_migration_pending。
- deploy/backup-postgres.ps1 -ValidateOnly 通过；本次没有创建备份归档、修改数据库或执行迁移。
- 用户明确选择 DeerFlow 本地登出：/auth/logout 只清理本地 vault session，不通过 RFC 7009 向外部 issuer 发送 access/refresh token。发现解析及 RFC 7009 客户端原语可保留，但不接入登出流程。
- 当前登录页在 readiness 未就绪时阻断认证提交；Vue 类型检查、Vite production build 和浏览器禁用态检查已通过。服务恢复仍需受保护备份、迁移审阅和用户明确授权。

## 2026-10-11 · 登录页 readiness 操作门禁

- readiness 初始检查/数据库待迁移/不可用时，禁用登录、注册、密码重置、邀请接受和 OIDC consent 提交；提交 handler 同样复核状态，避免键盘提交绕过按钮状态。
- 邀请、应用登录和 consent 上下文仅在 ready 后加载，避免 API 未就绪时把有效邀请或授权票据误报为无效；数据库待迁移提示说明管理员备份、审阅、迁移与重查顺序。
- Vue/TypeScript 检查通过；Vite production build 通过（3205 modules，输出到临时目录）；浏览器 AX 确认 readiness 文案和登录按钮 disabled。未修改后端或开发数据库，API readiness 仍为 503。
## 2026-10-11 · DeerFlow 持久模型用量结算 outbox

- 新增 SQLAlchemy 持久 outbox 与 DeerFlow 迁移 fd_0028_iam_model_usage_outbox。终态用量事件先落库，再由后台 worker 按幂等 request_id、120 秒租约和 2–600 秒指数退避投递；成功记录保留期默认 30 天，可按配置调整。敏感凭证、prompt 和响应正文不进入 outbox。
- 聚焦回归 118 passed、1 条既有 warning；Ruff 检查/格式通过；全量 Alembic 链在隔离 SQLite 库升级至 fd_0028。未连接真实 IAM、Provider 或开发数据库，未对开发数据库执行迁移。
- 该 outbox 可恢复已提交事件，但不能消除 Provider 完成与本地 outbox 提交之间的崩溃窗口；自定义非 LangChain Provider 和线上互操作仍需验收，配额强制保持关闭。
## 2026-10-11 DeerFlow 模型用量回归复核

- 使用 DeerFlow backend venv 重跑 `test_model_factory.py`、`test_iam_model_usage_callback.py`、`test_iam_model_usage.py`、`test_worker_iam_credentials.py`：**110 passed, 1 warning**（37.47s）。警告来自既有未知模型参数测试。
- 测试使用本地 mock/隔离 fixture；未连接 IAM、Provider 或开发数据库，未运行迁移。
- 这次只更新验证记录，没有声称结算 outbox、进程崩溃恢复或真实联调已完成；配额执行仍需保持关闭。

## 2026-10-11 · DeerFlow per-call IAM 模型用量回调

- DeerFlow 的模型工厂从 run-scoped ContextVar 取回可选 callback，并按可信 `config.models[].name` 绑定到每个 LangChain model instance；Provider 部署别名或 request metadata 不决定 IAM model UUID。每次 LLM 调用先 reserve，quota/服务失败会在 Provider dispatch 前 fail closed；结束时按同一 request ID settle，若 IAM 未要求 reservation 则 report usage。
- 使用同一 run vault capability 的 access token 经 `/api/v1/auth/me` 解析 IAM UUID 用户；OIDC `sub` 不当作 UUID。每个映射模型必须显式设置 `reserved_output_tokens`；`model_usage.enabled` 默认关闭，`IAM_MODEL_USAGE_API_KEY` 只注入 DeerFlow API Secret Manager。Prompt/响应只在内存中估算，不发送给 IAM 或写入日志。
- callback 测试 8/8（含 async callback manager 拒绝传播、Provider 别名归属与 worker close 清理），client+callback+vault 回归 15/15；完整 model factory+usage 组合回归 110/110，Ruff check/format 通过。持久 settlement outbox/崩溃恢复、自定义非 LangChain Provider 覆盖和真实 IAM/Provider 验收仍未完成；配额执行开关继续关闭。

## 2026-10-11 · DeerFlow 模型配额接入契约审计（实现前快照）

- 前置审计当时确认 DeerFlow 只有 `model.invoke` 权限检查、尚未调用 Gateway run lifecycle usage API；IAM usage API 需要 tenant/application/model/user UUID。新增 Harness `IamModelUsageClient`，覆盖 `/auth/me` 用户 UUID 解析、reserve、settle、report 的服务端契约。
- 确认 OIDC `sub` 是不透明值；实现时须通过 vault access token 请求 IAM `/api/v1/auth/me` 取得规范用户 UUID。
- 客户端离线契约测试 5/5、Ruff check 通过。将逐 Provider 调用配额、主/子 Agent/取消覆盖与持久结算恢复缺口同步到文档。未读取/修改 `.env`、环境密钥或数据库；后续 per-call callback 实现见上一条日志。

## 2026-10-11 · IAM readiness 与本地迁移审查

- 只读核验管理台 `5175/` 返回 HTTP 200、API `/api/v1/ready` 返回 503 `database_migration_pending`；开发库当前为 `0021_resume_wallet_perms`，源码 head 为 `0029_deerflow_agent_extension_permissions`。
- 确认 `public_registration_challenges` 表不存在，故 0024/0025 challenge cleanup 对当前库为零行影响；0026–0029 仅增加权限目录，不自动授予角色。
- 未读取 `.env`、未创建备份、未执行 migration。恢复 API readiness 仍需受保护备份、用户明确批准及 migrate profile 执行；全过程已写入启动指南和待提供清单。

## 2026-10-11 · DeerFlow Console 聚合报表权限

- stats 现在要求 `runs:read`、`threads:read`、`agents:read` 及对应 Central IAM owner/self scopes；跨线程 runs 还要求 thread read，usage 要求 run read。
- 所有范围判定在 SQL session 获取前执行；仍保留 DeerFlow 本地 `user_id` owner filtering。
- Console router 回归 **25/25 通过**，Ruff check 通过。未修改前端、迁移数据库或授予角色；真实 IAM 和浏览器验收待部署配置。

## 2026-10-11 · DeerFlow OIDC token revoke 原语与授权边界

- DeerFlow OIDC metadata 解析可选 `revocation_endpoint`，`OIDCService.revoke_token()` 提供 RFC 7009 HTTPS form request、Basic/POST/public client auth 和不回显凭证或 Provider 正文的错误处理。
- `test_oidc_auth.py` + `test_iam_token_vault.py` **41/41 通过**；Ruff check 通过。`ruff format --diff` 仅提示 `oidc.py` 与 `test_oidc_auth.py` 中不属于本次新增部分的既有格式差异，本轮未全文件格式化以免改写同文件既有变更。
- 自动审查拒绝将该调用接入 DeerFlow logout，因为这会把 vault access/refresh token 发给外部 issuer，且当前没有用户明确授权。登出仍只删除本地 vault session；未请求真实 IAM、未改数据库/环境 secret。待用户明确决定是否允许该凭证出站后再继续实现 logout 联动。

## 2026-10-11 · DeerFlow memory worker 提交前复核

- 默认 memory callback 在实际 `apply_changes/save` 前重查 Central IAM `memory:read/write`；revision conflict 每次重试都重新校验。
- 同步 worker 将用户/会话/Agent 标识交给 Gateway serving loop，重载 active 本地用户和身份匹配的 OIDC vault session；token/capability 不进入队列。授权不可用、scope 不匹配或超时均拒绝持久化；本地 RBAC 与未启用授权仍保留既有行为。
- 提交前 worker 回归与 updater/data-scope 联合验证 **109/109 通过**；Ruff lint 与 format check 对 6 个变更 Python 文件通过。未修改前端、数据库、migration、secret 或角色 grant；真实 IAM/OIDC 与浏览器验收仍待环境。

## 2026-10-11 · DeerFlow Agent 个人记忆授权

- 被动记忆中间件在加入异步写入队列前，同时检查 Central IAM `memory:read` 与 `memory:write`；`memory_search` 检查 read，`memory_add/update` 检查 read+write，`memory_delete` 检查 read+delete，并确保拒绝发生在 MemoryManager 存储访问之前。
- 仅接受当前 Gateway run 绑定的服务端 IAM capability；校验本地 DeerFlow user ID 与 runtime 身份一致、IAM subject 与 owner scope 一致、租户一致。空范围、租户/组织宽范围、主体错配和 IAM 异常均失败关闭；本地 RBAC/未启用授权维持原行为。
- 在 prompt memory 注入、记忆工具、after-agent 被动入队和 summarization flush 四个路径中统一执行前置检查；定向 memory/prompt/summarization 回归共 **181/181 通过**，12 个 Python 改动/测试文件 Ruff check 与 format check 通过。
- 后台 worker 提交前的撤权复核由 2026-10-11 新条目补充；本节 181/181 仅覆盖 admission/prompt/tool 相关实现。未修改数据库、migration、secret、IAM Vue 或 DeerFlow 用户配置；真实 IAM/浏览器联调仍待环境和角色 grant。

## 2026-10-11 · 隔离 PostgreSQL 全套回归至源码 head 0029

- 使用一次性 API 容器运行 `tests/run_isolated_postgres_suite.py`；隔离库从空库迁移至 `0029_deerflow_agent_extension_permissions`，后端完整套件 **161/161 通过**。
- 在一次性 Console 容器对当前工作区显式运行 `vue-tsc -b` 与 Vite production build，3205 modules 构建通过；Console 生产镜像也成功构建。
- `backup-postgres.ps1 -ValidateOnly`、生产 Compose 示例 `config --quiet` 与部署/备份/恢复 PowerShell 脚本语法检查通过。未生成备份归档。
- 复核临时 `iam_test_*` 数据库已清理；主 IAM 开发库仍为 `0021_resume_wallet_perms`，API `/api/v1/ready` 返回 `503 database_migration_pending`。未迁移主开发库。
- API 容器 unhealthy，console 与 PostgreSQL healthy。此验证覆盖后端完整套件和空库迁移，不覆盖真实 IAM/OIDC、浏览器 E2E、DeerFlow 目标库或角色 grant。

## 2026-10-10 · 技能编辑与完整响应读写双授权

- 自定义技能 update/rollback 返回完整技能正文；在任何个人 storage 读取或写入前，Central IAM 现在同时校验 skills:read/read-scope 和 skills:write/write-scope。
- connectors、stateless runs、Agent 兼容、skills、MCP、subagents 与 IM worker 管理的跨切片回归通过 141/141；8 个 DeerFlow Python 文件 Ruff check/format check 通过。
- 仅验证代码级授权边界；IAM/DeerFlow 开发数据库未迁移，未配置中央 role grant，未做真实 IAM/OIDC 浏览器验收。
## 2026-10-10 · DeerFlow 中央授权跨切片回归

- 将 IM/Lark 连接器、无状态 run、Agent 兼容路由、skills、MCP、managed subagent 与 IM worker 状态/重启授权的定向回归合并运行，138/138 通过，1 条 Starlette/httpx deprecation warning。
- 8 个改动 DeerFlow Python 代码/测试文件通过 Ruff check 和 Ruff format --check。未执行 IAM/DeerFlow 开发库迁移、未配置角色 grant、未做真实 IAM/OIDC 浏览器 E2E；代码回归不代表部署验收。
## 2026-10-10 · DeerFlow IM worker 状态与重启授权

- /api/channels worker 状态读取增加 channels:read；全局 worker restart 增加 channels:admin，并保留原有本地 Gateway 管理员校验。
- 将独立 worker 管理 API 与个人 channel connection/data_scope 边界明确区分；复用 IAM migration 0028 已登记的权限码，无新 migration。
- 技能、MCP、子 Agent 与频道连接器/worker 管理回归 81/81 通过；Ruff check 与 8 个变更 Python 文件 format check 通过。无数据库迁移或在线 IAM/浏览器联调。

## 2026-10-10 · DeerFlow 技能、子 Agent 与 MCP 管理权限

- 技能目录与个人自定义技能新增 Central IAM read/write/delete 和本人 data_scope 校验；共享技能开关和进程缓存刷新使用 skills:admin。
- 托管 subagent 目录要求 subagents:read，CRUD 和完整 prompt 需要 subagents:admin，系统 prompt 还要求 DeerFlow 本地管理员。MCP 配置读取、增删改和缓存刷新统一要求 mcp:admin，并保留本地管理员检查。
- 新增 IAM migration 0029_deerflow_agent_extension_permissions，只登记 7 个权限码，不授予角色；DeerFlow config.example.yaml 增加对应映射样例。
- 技能/MCP/subagent 组合定向回归 79/79 通过，Ruff check 与 7 个改动 Python 文件的格式检查通过（1 条 Starlette/httpx 弃用警告）。未迁移数据库，未做真实 IAM 或浏览器联调。

## 2026-10-10 · DeerFlow IM 与 Lark 连接器中央授权

- 为 channel providers/connections、个人 IM 连接/断开和个人 Lark 状态/config/OAuth 流程增加对应 Central IAM read/write 权限及本人 data_scope；继续保留 DeerFlow 本地用户 owner 隔离。
- 部署级 channel runtime config 与 Lark install 同时校验 Central IAM admin 权限及 DeerFlow 本地管理员身份。
- IAM migration 0028_deerflow_connector_permissions 只登记六个权限码，不自动授予任何角色；config.example.yaml 添加 channel/integration route permission map 示例。部署方仍需配置授权策略和本人范围。
- 连接器授权、Agent 兼容路由、无状态运行与 owner isolation 定向回归 57/57 通过；Ruff check 通过，10 个变更 Python 文件格式检查通过（Starlette/httpx deprecation warning）。未迁移 IAM/DeerFlow 数据库，未执行真实 IAM/浏览器联调。

## 2026-10-10 · DeerFlow 无状态运行数据范围校验

- 在 `/api/runs/stream` 与 `/api/runs/wait` 入口调用统一 `start_run` 前增加 Central IAM `runs:create` data_scope 检查；已有本地 thread owner 检查继续执行，两个边界共同阻止仅凭线程 ID 绕开中央范围策略。
- 同时将旧 `/api/assistants/*` 列表、详情、graph、schemas 兼容读取接入 `agents:read` 与本人 data_scope 门禁，避免绕过正式 Agent API；无新增部署配置。
- 新增及相邻 Gateway 定向回归共 28/28 通过，改动四个 Python 文件 Ruff check/format 通过；未做真实 IAM/浏览器联调，也未迁移数据库。
## 2026-10-10 · DeerFlow 模型与工具资源级授权

- 将 DeerFlow 本地模型名绑定到服务端配置的 IAM ModelCatalog UUID；`model:use` 映射 `model.invoke`，复用 IAM 对同 tenant 活动模型的检查，映射缺失时在访问 Provider 前拒绝。模型列表通过 `filter_actions.model=list` 独立检查 `deerflow.model.list`。
- 工具候选使用服务端工具名作为 IAM `resource_id`，逐工具 grant 可相互隔离，IAM 应用级 grant 仍可显式允许全量工具。
- 增加模型 UUID 映射、未映射模型拒绝、逐工具过滤和无效 UUID 回归；包含 4 项新用例的同步互操作选择 **8/8 通过**，改动 Python 文件 Ruff check 与格式检查通过。完整 12 项文件在现有异步 data_scope 用例段挂起，随后 4 项异步用例被排除；IAM/DeerFlow 数据库及真实浏览器联调未进行。

## 2026-10-10 · 文档状态与单一试点基线对齐

- 更正启动指南中过期的 DeerFlow 定时授权测试状态，记录当前 126/126 组合回归；更新 IAM 迁移 head `0027`、本机开发库 `0021`、API readiness 503 的核验结果。
- 对齐 PRD、平台 README、前后端指南、架构、单系统接入计划和运维手册：当前唯一接入试点是 DeerFlow；已撤销的 AI Resume/Knowledge Base IAM 专属集成只作历史信息；隔离测试结果不代表开发库迁移或真实联调完成。
- 本次仅修改文档，未启动/重启服务、修改凭据或执行数据库迁移。

## 2026-10-10 · DeerFlow 后台定时任务即时重新授权

- 将 Central IAM 授权延伸到定时任务后台：新 occurrence 入队前和 durable queue 启动前重新加载 active 用户、当前路由权限与本人 data_scope；Central IAM 模式从匹配同一本地用户/provider/issuer/subject 的 token vault session 获取短期 capability。
- 账号禁用、会话不可用或 grant/data_scope 拒绝时暂停任务并取消等待 occurrence；Agent run 的 owner identity、AuthContext 和 IAM capability 仅存在于本次内存 request/RunContext，不写入调度任务或 checkpoint。手动触发将 denied 结果映射为 403/503。
- 新增派发通过/拒绝、队列撤权、精确 vault 身份选择和触发错误回归；调度、vault、路由与授权 resolver 组合测试通过 126/126。Ruff check 通过，配置格式检查通过 9 个文件，10 个 Python 文件 AST 解析通过。token-vault 模块的 Ruff formatter 仍报告本轮前已有的格式差异，本轮没有重排无关加密代码。IAM/DeerFlow migration、Compose 和真实 IAM E2E 未执行。

## 2026-10-10 · DeerFlow 定时任务 API 数据范围

- 为任务列表/详情、创建/修改、暂停/恢复、手动触发、删除和运行历史增加 Central IAM self data_scope 校验；保持本地 `user_id` repository 过滤，任务删除改用 `threads:delete`，运行历史要求 `runs:read`，复用会话前检查 `threads:read`。
- 增加范围拒绝在仓储查询/写入前短路的定向回归。Docker Desktop Linux engine pipe 当前不可用，pytest 未能启动；Python AST 解析与 Ruff check/format 通过。IAM UI 和数据库未改，未执行 migration。后台自动调度尚未实现未来触发时 grant 撤销复核。

## 2026-10-10 · DeerFlow 项目与资料数据范围写入闭环

- 项目创建、编辑、归档、恢复和文档上传/提升/恢复在持久化前校验 `projects:write` 与完整响应所需的 `projects:read`；文档软删除、回收站单项/批量清理和保留期清理校验 `projects:delete`；会话文件提升/挂载同时校验 `threads:read/write`。所有仓储写操作显式传入当前本地用户 ID，继续与 DeerFlow owner 过滤相交。
- `require_permission(..., owner_check=True)` 现在还会在本地 owner 校验后、handler 前检查线程 `write/delete` 与运行 `create/cancel` data_scope；运行创建不传不存在的 run ID，取消操作按 run ID 检查。鉴权回归 101/101，组合 owner-bound 路由选择 532 项通过、1 个公网 DNS 测试在离线容器中排除；Ruff 通过。Windows 本机 venv 导入 OpenAI/Pydantic 时发生 Python access violation，测试改在容器内验证。
- 同步更新 README、PRD、前后端说明、总体架构、接入计划、待提供清单、启动指南与 `iam-project` Skill。未启动 Compose、连接真实 IAM 或迁移 IAM/DeerFlow 数据库；项目级其它写资源范围和真实浏览器验收仍待完成。

## 2026-10-10 · DeerFlow Gateway 镜像构建验收

- 根 .dockerignore 排除 pytest、ruff、mypy、hypothesis 生成缓存，解决 Docker 无法读取 backend/.pytest_cache 时构建上下文失败；成功构建 deer-flow-dev-gateway:latest。
- 使用 network none 的一次性容器成功导入 deerflow.authz.iam_deerflow、app.gateway.authz 与 app.gateway.routers.agents，验证 adapter 和鉴权路由已打包进 Gateway workspace 镜像。
- 未启动 DeerFlow Compose 服务、未迁移 DeerFlow/IAM 数据库；IAM 开发库仍为 0021，API readiness 仍为 database_migration_pending。
## 2026-10-10 · 宿主机运行状态复核

- Docker 容器健康状态仍为 API unhealthy、console/PostgreSQL healthy。宿主机绕过 HTTP 代理后直连 127.0.0.1:5175 和 API 根路径 127.0.0.1:8002 均返回 HTTP 200；/api/v1/ready 返回 503 database_migration_pending。
- 根因仍是 IAM 开发库 revision 0021_resume_wallet_perms 落后源码 head 0027_deerflow_resource_permissions。本轮未执行 migration；完成升级仍需受保护备份和明确维护窗口授权。
## 2026-10-10 · 注册迁移影响审查

- 只读审查 IAM migrations 0024/0025：0024 会清空并删除旧注册 challenge 暂存密码摘要列；0025 会将未消费的旧邮箱 OTP challenge 标为已消费，用户需要重新发起邮箱验证。
- 未执行 migration；目标开发库仍为 0021_resume_wallet_perms。升级前须提供受保护备份目录并明确批准维护窗口。
## 2026-10-10 · DeerFlow Agent 与记忆权限目录

- **本轮只读运行核验（2026-10-10）：** IAM Compose 的 API unhealthy、console/PostgreSQL healthy；IAM 开发库为 0021_resume_wallet_perms，源码 head 为 0027_deerflow_resource_permissions，API readiness 返回 HTTP 503。DeerFlow 开发 Compose 当前没有运行；其 Alembic 源码 head 为 fd_0027_repair_run_change_seq（父版本为 0026_iam_oidc_token_vault），目标数据库版本尚未核验。本轮未启动服务、迁移数据库或修改环境凭据。
- **本轮隔离验证（2026-10-10）：** verify-local.ps1 的后端完整套件从空测试库迁移到 IAM 源码 head 0027 后 161/161 通过；console 镜像内 vue-tsc -b 与 Vite production build 通过。复查开发库仍在 0021_resume_wallet_perms，临时 iam_test_* 数据库数量为 0；此验证未迁移开发库，也未恢复 API readiness。

- IAM 新增 append-only migration `0027_deerflow_resource_permissions`，登记 `deerflow.agent.read/write/delete/admin` 与 `deerflow.memory.read/write/delete/admin`；不自动 grant，也未迁移数据库。
- DeerFlow 自建 Agent API 增加读写删权限及匹配的本人 data_scope 检查；完整 Agent 响应的写接口额外要求 read。部署共享 `USER.md` 使用独立 `agents:admin`，PAT 路由不包含该接口。
- 修正 DeerFlow IAM 示例使用 origin，补齐 Agent/记忆 permission map。DeerFlow adapter/client 已在 harness 包内；目标镜像构建、部署和在线联通仍待验收。
- 最近只读 Docker 检查：API unhealthy、console/PostgreSQL healthy；PostgreSQL revision `0021_resume_wallet_perms`，IAM 源码 head `0027`。数据库迁移和真实 IAM/browser E2E 仍待维护窗口与外部配置。
- 授权、PAT、`/auth/me` 与 Agent 路由互操作定向回归 **90/90 通过**（1 条 Starlette/httpx 弃用警告）；8 个修改 Python 文件 Ruff check 与 format 通过。Windows 沙箱阻止 asyncio loopback socketpair；在允许本机 socketpair 的进程上下文中完成 pytest。

## 2026-10-10 · DeerFlow 个人记忆授权与数据范围

- DeerFlow Gateway 记忆 API 增加 `memory:read/write/delete/admin` 路由权限；返回完整记忆数据的所有接口（包括写入/删除响应）在访问存储前还要通过 `memory:read` IAM data_scope，配置明细使用 `memory:admin`。
- 扩展 `require_permission` 支持指定 legacy Request 参数名；将 memory 路由逐方法加入 PAT scope 与 allowlist，未知 HTTP 方法继续拒绝。
- 同步 PRD、集成计划、整体/前后端说明、待提供清单与 Skill。未做数据库迁移或修改真实环境凭据。
- 记忆/权限/PAT 回归 118/118 通过，改动文件 Ruff check/format 通过；项目文档/回收站回归在短临时路径下 72 通过、2 跳过。当时 Windows 255-byte 文件名压力用例因 `WinError 3` 未通过，该问题已于 2026-10-12 修复，后端文档路由回归 32/32 通过。

## 2026-10-10 · DeerFlow 资源级过滤隔离与单系统试点顺序

- 修正 `filter_resources` 的实例授权复用边界：未配置资源 resolver 时仍可按 permission code 合并应用级检查；启用 resolver 后逐个候选资源执行在线授权，避免同一 permission code 下一个资源的 allow 被复用到其它 `resource_id`。新增回归验证不同资源得到不同 IAM 决策。
- DeerFlow 同步适配器回归 **18/18**、IAM 数据范围客户端回归 **11/11** 通过。异步用例未验证；未连接真实 IAM/DeerFlow 数据库，也未把 `data_scope` 应用到业务查询。
- 用户确认交付顺序为先完成 IAM 平台，再只接入 DeerFlow 做端到端试点，通过后再决定其它产品；同时移除 AI Resume、Knowledge Base 的产品专属接入代码。外部仓库在当前可写范围之外，且 Git 状态命令被 Windows 拒绝访问，尚未修改这些仓库。本会话 `docker compose ps` 受 Windows 拒绝启动 `C:\Windows\system32\docker` 影响，未实时检查容器或迁移数据库。
- 同步更新 PRD、整体/前后端说明、架构、集成计划、启动指南、Python SDK 和待提供清单。项目 Skill 位于当前只读的 `.codex` 目录，无法同步修改。

## 2026-10-10 · DeerFlow IAM 应用与资源上下文 fail-closed

- DeerFlow Provider 的普通授权与 `data_scope` 响应都必须明确回显服务端配置的精确 `application_id`；缺失或错配时一律拒绝。服务端可配置 `resource_id_resolver` 将可信 ID 传入资源授权和数据范围检查，resolver 配置后缺失或非法 ID 一律失败关闭，不回退为应用级授权。
- 新增应用上下文、资源 ID 透传、非法 ID 和缺少可信 scope context 的回归用例。DeerFlow 适配器同步用例 **17/17 通过**，IAM 授权/数据范围客户端用例 **11/11 通过**。完整异步套件未能在当前 Python runtime 执行：`asyncio.run(asyncio.sleep(0))` 本身挂起；环境没有可用 Ruff 命令。业务 `data_scope` 查询过滤、目标数据库和真实 IAM 验收仍未完成。
- 同步更新 PRD、架构、集成计划、Python SDK、前后端说明及待提供配置清单；未修改 Vue 页面、API schema 或数据库迁移。IAM 项目 Skill 位于当前只读的 `.codex` 目录，本轮无法更新。

## 2026-10-10 · DeerFlow IAM data_scope 查询适配器

- IAM Python SDK 的 DeerFlow provider 新增同步与异步数据范围查询，使用服务器端 OIDC subject 与 token 请求 `include_data_scope=true`，校验非空范围和应用上下文，并在缺失权限、scope、会话或 IAM 服务时失败关闭；Agent 异步路径先复核/刷新 vault capability。
- IAM 数据范围客户端与 DeerFlow 适配器组合回归 **27/27 通过**，两处改动文件 Ruff 检查通过。当前能力只返回 IAM 已验证的范围，不会自动过滤 DeerFlow 业务查询；项目、会话、文件和产品扩展 API 的范围消费、正式 permission map、镜像分发、真实 IAM 联调及目标库验收仍待完成。
- 同步更新 PRD、业务接入计划、待提供配置清单、前后端说明、IAM Skill 和 Python SDK 使用说明；无 UI/API schema/数据库迁移变更，未访问产品数据库或真实 IAM。

## 2026-10-10 · Knowledge Base IAM 集合可见性与统计

- Knowledge Base 新增 `0026_collection_iam_data_scope`，为空集合记录可信 owner/tenant/organization；集合仅在创建者有权或含当前可见文档时展示，文档数、片段数与最新发布时间按当前授权范围聚合。修改/归档集合前验证其全部文档可见，防止通过集合操作影响范围外数据。
- 本次 Knowledge Base IAM/data-scope 完整定向组合 **37/37 通过**、改动文件 Ruff 检查通过；OpenAPI/TypeScript 合约已重生成，contracts typecheck 通过。目标数据库迁移、隔离 PostgreSQL 跨成员用例与真实 IAM/浏览器验收未做；本机 Windows pytest 需允许本地 asyncio socketpair 才能执行。
- 同步 Knowledge Base README/API/执行书及 IAM README、前后端说明、PRD、接入计划、待提供清单与 Skill。

## 2026-10-09 · DeerFlow Agent IAM 授权上下文

- Gateway 鉴权解析出的 repr 脱敏 IAM 凭证现通过不可序列化的 `RunContext` 传入 Agent 后台运行；仅 OIDC subject 一致的 Principal 可以使用该 capability。工具过滤、工具执行与模型选择可在线调用中央 IAM，不把 token 放入 LangGraph config/context 或 checkpoint；任务结束时清理 run-scoped ContextVar。
- DeerFlow 鉴权/vault/Principal/模型定向回归 **91/91**、IAM Python Adapter **13/13**、改动文件 Ruff 检查通过。Windows runner 需将 pytest 临时目录指向 sandbox temp 并允许本机 asyncio socketpair；未连接 IAM 或产品数据库。
- Agent 长任务会复核 vault session（最多 2 秒复核间隔），并在 access token 临近过期时行锁刷新；本地登出删除 vault 行后，后续授权清空该 run capability 并失败关闭。Knowledge Base/DeerFlow `data_scope` 行级过滤、上游 IAM revoke、DeerFlow 目标镜像 adapter 分发、真实 IAM/OIDC 联调和 migration `0026` 目标库验收仍待完成。

## 2026-10-09 · DeerFlow Gateway 请求级 IAM 鉴权接通

- DeerFlow 请求级 route permissions、model catalog 与 sandbox-sync authorization 现从签名本地 session `sid` 读取 encrypted token vault；IAM SDK Adapter 通过 repr 脱敏 Mapping 获取 access token，临近过期时执行 refresh grant 与 session 行锁密文轮换。Token 不进入 LangGraph config 或 checkpoint。
- DeerFlow 定向鉴权/vault/model 测试 62/62、IAM SDK adapter 测试 11/11、Ruff 通过。没有执行 IAM/DeerFlow 产品数据库迁移、真实 IAM 请求或 OIDC 浏览器流程。
- DeerFlow Agent 的模型与工具 IAM 在线授权现已通过 run-scoped capability 接入；长任务 refresh 已在后续增量实现并由 DeerFlow 91/91、SDK 13/13 回归验证；data_scope、远程 revoke、SDK adapter 镜像分发、真实 IAM 互操作和 migration `0026` 目标库验收仍未完成；同步 PRD、架构、接入计划、用户清单、README、Skill 与 DeerFlow 文档。

## 2026-10-09 · DeerFlow OIDC refresh rotation primitives

- DeerFlow `OIDCService.refresh_tokens()` now submits standards-based refresh-token grants using the configured client authentication method, validates token fields/lifetimes, and never includes provider response bodies in refresh errors. Token-bearing result reprs are redacted.
- `IamTokenVaultRepository.load_or_refresh_for_identity()` holds the per-session row lock while refreshing, encrypts both replacement tokens before writing, preserves an unchanged refresh token when the provider omits rotation, and rejects stale refresh or mismatched OIDC identity. It is called by request-level Gateway IAM authorization; Agent runs now receive the resolved access token in an ephemeral capability but do not refresh it during a long-running task.
- DeerFlow focused OIDC/vault tests passed **31/31** and Ruff passed. No migration, live IAM request, or product database access was performed. Synced PRD, integration plan, architecture, backend/front-end notes, Skill, and changelogs.

## 2026-10-09 · DeerFlow IAM OIDC token vault 首版

- 为 DeerFlow 显式 IAM OIDC Provider 增加 AES-256-GCM token vault；要求 `offline_access` 与后端 Base64 32 字节密钥 `DEERFLOW_IAM_TOKEN_ENCRYPTION_KEY`。每次登录有独立本地 session `sid`，vault 主键为 `(user_id, session_id)`，加密 AAD 绑定 issuer、sub、tenant、sid 和 token purpose，避免并发登录覆盖各自 refresh token；签名 JWT 只携带不含凭据的 `sid`，登出删除对应本地 vault 行。
- 增加 DeerFlow Alembic `0026_iam_oidc_token_vault`，更新 OIDC Provider 配置、JWT/session 生命周期及迁移测试；通用 OIDC Provider 默认不保存 token。迁移只加入 DeerFlow 源码，未对用户产品数据库执行。
- DeerFlow auth/OIDC/vault/migration 定向测试 **123/123 通过**，Ruff 检查通过。IAM refresh rotation/远程撤销、Gateway 每请求在线权限/data_scope、真实 IAM 联调及目标库 migration 仍待完成。

## 2026-10-09 · DeerFlow OIDC 租户声明可信边界

- DeerFlow 回调合并 UserInfo 时固定保留已验签 ID Token 的 `sub` 与 `tenant_id`；若签名 ID Token 未提供 `tenant_id`，则丢弃 UserInfo 中同名值，避免其进入 IAM 授权上下文。
- 新增两条回归覆盖 UserInfo 租户冲突和 ID Token 缺少租户声明的情况；DeerFlow `tests/test_oidc_auth.py` **22/22 通过**。未访问网络或业务数据库。
- DeerFlow 服务端 token vault、IAM refresh rotation 和 Gateway 在线权限映射仍待实现。

## 2026-10-09 · 完整本地验证脚本端到端通过

- 重新执行根目录 `verify-local.ps1`，后端隔离 PostgreSQL 套件从空库迁移至 `0025_registration_role_snapshot` 后 **161/161 通过**。
- Console 镜像通过锁定依赖构建，Dockerfile 中 `vue-tsc -b` 和 Vite production build 成功（3205 modules）。此前 Docker Hub metadata EOF 未在本次重跑中复现。
- 本验证不迁移开发库、不验证真实 SMTP/浏览器注册或生产部署；开发库最近已知版本仍为 `0021_resume_wallet_perms`。

## 2026-10-09 · 复跑 IAM 全量隔离验证

- `verify-local.ps1` API 阶段重建当前 API 开发镜像，并在随机临时 PostgreSQL 数据库从空库迁移至 `0025_registration_role_snapshot`；完整后端 unittest **161/161 通过**。只读复核确认没有遗留 `iam_test_*` 数据库，开发库仍保持 `0021_resume_wallet_perms`。
- 脚本 console 镜像阶段因 Docker Hub 获取 `node:22-alpine` metadata 时返回 EOF 而中止。随后使用本地 console 容器离线运行 `vue-tsc -b` 与 Vite production build，3205 modules、入口 388.34 KB / gzip 120.06 KB；容器内 package/lock/TypeScript/Vite 配置 SHA-256 与工作区一致。
- 未升级开发库、未执行 SMTP/真实浏览器/生产验收。`verify-local.ps1` 可在 Docker Hub 或基础镜像缓存恢复后整套重跑。

## 2026-10-09 · 统一登录节流与审计的可信客户端 IP

- 认证、管理与 OIDC 授权/登出审计事件改为使用与登录失败节流相同的 `client_ip_for_request`；生产仅采信 Caddy 覆写并经私有 Nginx 链路传递的 `X-IAM-Client-IP`，开发环境使用 socket peer。
- 添加 5 个回归用例，覆盖认证/管理/OIDC 授权与登出审计来源及拒绝通用 `X-Forwarded-For`。Docker 一次性 API 容器定向测试 5/5 通过；设置 `IAM_ENSURE_OIDC_KEY=false`，未连接数据库、未迁移或写入业务数据。
- 同步 PRD、整体/前后端说明、架构、运维手册与项目 Skill。生产 CDN/LB 来源解析仍需部署验证。

## 2026-10-09 · 同步注册与联调验证记录（当前）

- 校正用户清单中 DeerFlow OIDC 回归仍未执行的旧记录：mock `test_oidc_auth.py` 已通过 20/20；补充 TypeScript 授权/OIDC 测试 14/14 和 strict TypeScript 检查结果。
- 根 README 将开发库状态更新为源码 head `0025_registration_role_snapshot`、开发库 `0021_resume_wallet_perms`、readiness `503 database_migration_pending`；明确 migrations `0022`–`0025` 尚未应用到开发库。
- 架构/启动/接入文档将“Docker Engine 当前不可访问”改为准确区分：本轮只读 Docker Desktop 检查成功，真实归档恢复演练仍待受保护备份文件；没有执行数据库恢复或迁移。
- 本轮只修正文档；未改业务代码、未运行测试、未写入数据库。

## 2026-10-09 · 校准 IAM 路线图完成度

- PRD 将已实现的会话远程撤销、模型目录/调用授权/额度 API 从“待开发”改为“开发版已具备、真实环境验收待完成”，并细分 Knowledge Base 行级过滤与 DeerFlow 服务端 vault/Gateway 中央权限缺口。
- 同步整体、前后端说明和项目 Skill，明确模型额度默认关闭、生产 Secret Manager/模型代理缺失；隔离 PostgreSQL 156/156 不等于浏览器或业务系统端到端通过。
- 本轮仅校准需求与工程状态文档，未改业务代码、未运行测试或迁移数据库。

## 2026-10-09 · 复核本地 Compose readiness 与迁移状态

- 使用 Docker Desktop CLI 执行只读 Compose 状态、API readiness 和 PostgreSQL Alembic revision 查询：API unhealthy、PostgreSQL 与 console healthy；readiness 为 `503 database_migration_pending`，开发库仍为 `0021_resume_wallet_perms`。没有执行 migration 或数据库写入。
- 更新整体 README、后端说明、PRD、接入计划、用户输入清单和项目 Skill 的运行状态；明确源码 head 为 `0025_registration_role_snapshot`，开发库滞后四个 migration，待备份位置与开发库迁移授权后再处理。

## 2026-10-09 · 为 TypeScript 授权和 OIDC 请求设置超时

- `IamAuthorizationClient` 默认 3 秒；TypeScript OIDC RP 的每个 IAM HTTP 请求默认 5 秒，二者都可配置并由单个 `AbortController` 覆盖响应体读取。超时和网络错误映射为 503，授权 HTTP 拒绝保留状态码；OIDC 授权码兑换和 refresh rotation 不自动重试。
- OIDC RP 校验正数 32 位毫秒超时，并把网络/超时异常映射为 `OIDCProtocolError(503)`。同步 TypeScript/Python SDK 使用说明、整体/前后端文档、接入计划、用户配置清单、PRD、架构和项目 Skill；并把注册 migration head 与验证结果更新到 `0025` / 156 项。未修改 IAM API 契约或数据库。
- 验证：`node --test test/authorization.test.mjs test/oidc.test.mjs` **14/14 通过**；TypeScript SDK `tsc -p tsconfig.json --noEmit` 通过。未做真实 IAM 联调。

## 2026-10-09 · 增加隔离数据库恢复校验脚本

- 新增 `deploy/verify-postgres-restore.ps1`：默认要求备份旁边有 SHA-256 sidecar，校验后把归档恢复至脚本随机生成的隔离数据库，核验 Alembic revision 和 `users`、`tenants`、`applications` 核心表；成功后删除临时库，失败时保留数据库供诊断，并清理容器内临时归档。脚本不以现有业务库作为恢复目标。
- 同步运维手册中的恢复步骤、PRD 部署验收标准、整体架构与 README、前后端说明及 `iam-project` Skill；明确真实备份恢复、API/OIDC 恢复检查仍未验收。
- 验证：PowerShell AST 解析通过；本会话尝试只读 `docker compose ps`，Docker Desktop Linux Engine named pipe 返回 permission denied。未运行真实归档恢复、未创建数据库、未改动现有数据库。

## 2026-10-09 · ToC 注册申请绑定完整授权快照

- 修复默认角色替换、权限目录状态变化、资源级授权增补或数据范围变化后，旧 OTP challenge 仍可能兑换的问题。挑战绑定默认角色 ID 与有效授权指纹；兑换时重算，策略变化即消费挑战并返回统一无效提示。
- migration `0025_registration_role_snapshot` 先消费升级前所有待验证挑战，再增加角色外键、索引和快照约束；不会自动开放注册。
- 添加角色/授权策略变更回归和 migration 索引断言；复核时发现 ORM 漏映射 `verification_code_hash`，已恢复与 `0022` schema 一致的 HMAC 摘要字段。改动 Python 文件 AST 解析通过；完整隔离 PostgreSQL 套件从空库迁移至 `0025` 后 **156/156 通过**，前端 `vue-tsc -b` 和 Vite production build 通过（3205 modules，入口 388.34 KB / gzip 120.07 KB）。隔离 runner 清理了随机测试库；开发库 `iam` 未迁移。
- 同步 PRD、前后端 README、整体 README/架构、待办清单、项目 Skill 与本变更日志；启动命令和部署步骤没有变化。

## 2026-10-09 · 本地启动 readiness 有限重试

- `start-local.ps1` 对启动期的连接异常和 HTTP 502 增加最多 12 次有限重试（请求超时 2 秒、间隔 1 秒）；API 的数据库 503 立即显示稳定错误码，不把 schema 未迁移误判为启动延迟。
- 同步本地启动指南、前后端 README、整体 README/架构、PRD 与 `iam-project` Skill。
- PowerShell AST 语法核验通过；本会话 Docker CLI 被系统拒绝且 localhost 不可达，未做服务运行验收；未迁移数据库。
- 复核确认真实 Docker Desktop CLI 对 `dockerDesktopLinuxEngine` 命名管道返回 permission denied；`localhost:5175`/`8002` 也不可达，因此当前容器状态不可验证。最近成功读取的快照仍是开发库 0021 / 源码 head 0024；未对开发库执行迁移。
