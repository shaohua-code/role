# Python IAM SDK 2.1.0

使用服务端 OIDC 会话调用 IAM。基础授权客户端无运行时依赖，可按需安装框架、OIDC、SQLAlchemy 和 YAML CLI 支持。

```powershell
python -m pip install -e "sdk/python[fastapi,oidc,sqlalchemy,cli]"
```

完整示例见 [FastAPI + Vue](../../examples/fastapi-vue/README.md)，业务契约见 [应用对接](../../docs/应用对接.md)。

## FastAPI 统一入口

```python
from fastapi import FastAPI, Depends
from iam_platform import IAM
from iam_fastapi_auth import InMemorySessionStore

app = FastAPI()
iam = IAM.from_env(session_store=InMemorySessionStore())
iam.init_app(app)

@app.get("/documents")
def documents(context=Depends(iam.require("demo.document.read"))):
    return repository.list_documents(
        scope=context.decision.data_scope,
        subject=context.user.subject_id,
    )
```

环境变量为 `IAM_ISSUER/IAM_CLIENT_ID/IAM_CLIENT_SECRET/IAM_REDIRECT_URI`，可选 `IAM_API_URL/IAM_APPLICATION_ID/IAM_COOKIE_SECURE`。密钥只在服务端。生产 Cookie 默认 Secure，本地 HTTP 开发显式设置 `IAM_COOKIE_SECURE=false`。

挂载 `/auth/login|callback|logout|me|resources`。浏览器只持有 HttpOnly Cookie，令牌保存在服务端。`current_user` 可作为 FastAPI 依赖。接口细粒度授权仍在线执行，返回对象为 `PermissionDecision`，本地主体访问路径是 `context.user.local_user_id`。

默认申请 offline_access 并自动续期。存储必须提供 `synchronize(key)` 上下文管理器，同一会话的刷新与退出串行化。多实例实现须使用共享互斥。内存实现适合单进程本地开发。会话有固定绝对寿命，刷新失败后重新登录，不重试一次性令牌。基础 `mount_oidc_auth` 未启用刷新时会话随访问令牌到期。

## 授权和数据范围

`IamAuthorizationClient.check/require` 调用单码授权，`check_batch(..., subject_id=...)` 调用批量授权并保留每项范围。新服务端提供 `data_scope_required`。业务数据权限缺范围拒绝，功能权限可无需行级范围。旧服务器的普通业务码仍要求合法范围，保留 iam.* 历史前缀兼容，新管理目录使用 menu.* 和 button.*。

`subject_id` 必须来自已验证会话。传入后校验 owner 身份。显式 include_data_scope=True 时必须提供该字段。每个范围分支都校验租户及固定字段白名单。请求默认超时 3 秒，网络故障返回 503，契约错误返回 502，拒绝授权返回 403。

`require_model(access_token, tenant_id, model_id)` 按模型三级分发判权，`list_my_models` 读取可见模型，`list_my_resources` 读取当前应用资源树。

`compile_postgres_data_scope` 返回参数化 SQL 条件。`iam_sqlalchemy.apply_data_scope` 可将其加入 Select 查询。调用者配置固定列名和本地主键映射，每个 OR 分支都 AND 租户条件。实际组织数据以业务数据库及映射为准。

原有 `IAMFastAPI`、`IamOIDCClient`、`mount_oidc_auth` 等底层接口继续可用。`require_roles` 依赖业务方填充可信 role_keys，统一入口推荐业务权限码判权。

## 声明与工具

`iam init --namespace demo` 创建 iam.json。`iam plan` 读取差异，`iam sync --fingerprint <审阅值>` 同步。管理访问令牌仅从 `IAM_MANAGEMENT_TOKEN` 读取，同步不使用应用 client_secret 冒充管理员。

声明 v1 支持权限、资源、初始角色模板。已有角色与授权保留，停用或不兼容目录项提示冲突。同步不绑定成员。YAML 通过 cli extra 安装后读取，默认 JSON 不增加依赖。

`iam_permission_sync` 的旧增量权限登记 API 保留，现已包含在安装包中。

## 构建验证

```powershell
python -m unittest discover -s sdk/python -p "test_iam_*.py"
python -m build sdk/python --wheel
```

CI 在源码目录外验证安装后的模块导入。当前未发布到 PyPI，真实 IAM 登录和生产存储验收单独记录在根 CHANGELOG。
