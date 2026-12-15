"""Dependency-free server-side helper for the IAM authorization decision endpoint.

Use a locally verified OIDC access token and tenant/user ids taken from the verified session.
This client intentionally does not retain credentials or implement OIDC token validation.
"""
from dataclasses import dataclass
import json
import re
from typing import Any, Callable, Mapping, Sequence
import urllib.parse
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class AuthorizationServiceError(RuntimeError):
    """IAM denied the request, returned an invalid response, or could not be reached."""

    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code


@dataclass(frozen=True)
class AuthorizationDecision:
    allowed: bool
    reason: str
    data_scope: dict[str, Any] | None = None
    application_id: str | None = None
    data_scope_required: bool | None = None


@dataclass(frozen=True)
class PostgresScopeFilter:
    """可交给 SQLAlchemy text() / psycopg 的参数化 PostgreSQL 谓词。"""

    sql: str
    parameters: dict[str, Any]


def is_management_permission(permission_code: str) -> bool:
    """Recognize management catalogs, including the legacy SDK prefix."""
    return isinstance(permission_code, str) and permission_code.startswith(
        ("menu.", "button.", "platform.", "rbac.", "org.", "app.", "ops.", "iam.")
    )


def _decode_decision(body: Any, code: str, tenant_id: str, subject_id: str | None,
                     include_scope: bool = False) -> AuthorizationDecision:
    if (not isinstance(body, dict) or not isinstance(body.get("allowed"), bool)
            or not isinstance(body.get("reason"), str)):
        raise AuthorizationServiceError(502, "IAM returned an invalid authorization decision")
    required = body.get("data_scope_required")
    if "data_scope_required" in body and not isinstance(required, bool):
        raise AuthorizationServiceError(502, "IAM returned an invalid data scope requirement")
    model_grant = code == "model.invoke" and body["reason"] == "model_distribution_grant"
    needs_scope = required if required is not None else not (is_management_permission(code) or model_grant)
    if body["allowed"] and body["reason"] == "data_scope_policy_missing":
        raise AuthorizationServiceError(502, "IAM returned data_scope_policy_missing with an allow decision")
    scope = body.get("data_scope")
    if scope is not None:
        if not body["allowed"]:
            raise AuthorizationServiceError(502, "IAM returned an unexpected data scope")
        scope = _validate_data_scope(scope, tenant_id, subject_id)
    elif body["allowed"] and (needs_scope or (include_scope and not model_grant)):
        raise AuthorizationServiceError(502, "IAM omitted the required data scope")
    application_id = body.get("application_id")
    if application_id is not None and (not isinstance(application_id, str) or not application_id.strip()):
        raise AuthorizationServiceError(502, "IAM returned an invalid application context")
    return AuthorizationDecision(body["allowed"], body["reason"], scope, application_id, required)


class IamAuthorizationClient:
    """Call IAM from a protected backend route using its user's access token."""

    def __init__(self, api_base_url: str, application_id: str | None = None, timeout_seconds: float = 3.0) -> None:
        self.endpoint = api_base_url.rstrip("/") + "/api/v1/authorization/check"
        self.batch_endpoint = api_base_url.rstrip("/") + "/api/v1/authorization/check-batch"
        self.models_endpoint = api_base_url.rstrip("/") + "/api/v1/authorization/my-models"
        self.resources_endpoint = api_base_url.rstrip("/") + "/api/v1/authorization/my-resources"
        self.application_id = application_id
        self.timeout_seconds = timeout_seconds

    def list_my_models(self, access_token: str, client_id: str) -> list[dict[str, Any]]:
        """返回本应用可见模型（平台目录 ∩ 租户下发 ∩ 应用下发，产品需求 §6.4）。

        下发关系即授权：清单未返回的模型不得调用；用量上报的 model_id 必须来自本清单。
        任何传输或契约错误都抛出（fail closed），绝不把失败伪装成空清单放行。
        """
        if not access_token:
            raise ValueError("An end-user OIDC access token is required")
        if not isinstance(client_id, str) or not client_id.strip():
            raise ValueError("A client_id is required to resolve the application context")
        request = Request(
            f"{self.models_endpoint}?client_id={urllib.parse.quote(client_id.strip(), safe='')}",
            headers={"Authorization": f"Bearer {access_token}"},
            method="GET",
        )
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                body = json.loads(response.read())
        except HTTPError as exc:
            raise AuthorizationServiceError(exc.code, "IAM rejected the my-models request") from None
        except (URLError, TimeoutError, OSError):
            raise AuthorizationServiceError(503, "IAM authorization service is unavailable") from None
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise AuthorizationServiceError(502, "IAM returned an invalid my-models response") from None
        if not isinstance(body, list):
            raise AuthorizationServiceError(502, "IAM returned an invalid my-models payload")
        for item in body:
            if (not isinstance(item, dict)
                    or not isinstance(item.get("id"), str)
                    or not isinstance(item.get("key"), str)
                    or not isinstance(item.get("display_name"), str)):
                raise AuthorizationServiceError(502, "IAM returned an invalid my-models entry")
        return body

    def check(
        self,
        access_token: str,
        tenant_id: str,
        permission_code: str,
        resource_id: str | None = None,
        include_data_scope: bool | None = None,
        subject_id: str | None = None,
    ) -> AuthorizationDecision:
        """Return a decision; any transport or contract error is raised, never allowed.

        include_data_scope=None relies on the server's mandatory business scope policy.
        Business allowed-without-usable-data_scope fails closed; management may omit scope.
        Explicit include_data_scope=True still requires subject_id for owner equality checks.
        """
        if not access_token:
            raise ValueError("An end-user OIDC access token is required")
        explicit_include = include_data_scope is True
        if include_data_scope is None:
            # 业务数据操作由后端强制返回范围，功能权限不额外申请行级条件。
            effective_include = False
        else:
            effective_include = bool(include_data_scope)
        if explicit_include and (not isinstance(subject_id, str) or not subject_id.strip()):
            raise ValueError("A locally verified IAM subject_id is required when requesting a data scope")
        if explicit_include:
            verified_subject_id = subject_id.strip()
        elif isinstance(subject_id, str) and subject_id.strip():
            verified_subject_id = subject_id.strip()
        else:
            verified_subject_id = None
        payload: dict[str, Any] = {
            "tenant_id": tenant_id,
            "permission_code": permission_code,
            "include_data_scope": effective_include,
        }
        if self.application_id:
            payload["application_id"] = self.application_id
        if resource_id:
            payload["resource_id"] = resource_id
        request = Request(
            self.endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                body = json.loads(response.read())
        except HTTPError as exc:
            raise AuthorizationServiceError(exc.code, "IAM rejected the authorization request") from None
        except (URLError, TimeoutError, OSError):
            raise AuthorizationServiceError(503, "IAM authorization service is unavailable") from None
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise AuthorizationServiceError(502, "IAM returned an invalid authorization response") from None
        return _decode_decision(body, permission_code, tenant_id, verified_subject_id, explicit_include)

    def check_batch(
        self,
        access_token: str,
        tenant_id: str,
        permission_codes: Sequence[str],
        resource_id: str | None = None,
        subject_id: str | None = None,
    ) -> dict[str, AuthorizationDecision]:
        """判同一租户下的多个权限码；每个码的语义与逐个调用 check() 完全一致。

        每项响应保留并校验数据范围。传入可信 subject_id 时额外校验 owner 身份。
        IAM 对数量（1–32）与重复码的校验失败会以
        AuthorizationServiceError(422) 抛出，调用方必须按拒绝处理。
        """
        if not access_token:
            raise ValueError("An end-user OIDC access token is required")
        if (not isinstance(permission_codes, list)
                or not permission_codes
                or any(not isinstance(code, str) or not code for code in permission_codes)):
            raise ValueError("permission_codes must be a non-empty list of non-empty strings")
        payload: dict[str, Any] = {
            "tenant_id": tenant_id,
            "permission_codes": list(permission_codes),
        }
        if self.application_id:
            payload["application_id"] = self.application_id
        if resource_id:
            payload["resource_id"] = resource_id
        request = Request(
            self.batch_endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                body = json.loads(response.read())
        except HTTPError as exc:
            raise AuthorizationServiceError(exc.code, "IAM rejected the authorization request") from None
        except (URLError, TimeoutError, OSError):
            raise AuthorizationServiceError(503, "IAM authorization service is unavailable") from None
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise AuthorizationServiceError(502, "IAM returned an invalid authorization response") from None
        # 缺码即契约错误：调用方拿到的每个请求码都必须有明确判定，不允许静默补默认值。
        results = body.get("results") if isinstance(body, dict) else None
        if not isinstance(results, dict) or any(code not in results for code in payload["permission_codes"]):
            raise AuthorizationServiceError(502, "IAM returned an invalid batch authorization decision")
        decisions: dict[str, AuthorizationDecision] = {}
        for code in payload["permission_codes"]:
            item = results[code]
            decisions[code] = _decode_decision(item, code, tenant_id, subject_id)
        return decisions

    def require(self, *args: Any, **kwargs: Any) -> AuthorizationDecision:
        """Raise 403/502 for a negative or unscoped business decision; callers fail closed."""
        decision = self.check(*args, **kwargs)
        if not decision.allowed:
            raise AuthorizationServiceError(403, f"Permission denied: {decision.reason}")
        return decision

    def list_my_resources(self, access_token: str, client_id: str) -> list[dict[str, Any]]:
        """Read the token-bound application resource tree, with bounded requests."""
        if not access_token or not client_id:
            raise ValueError("An access token and client_id are required")
        request = Request(self.resources_endpoint + "?client_id=" + urllib.parse.quote(client_id, safe=""),
                          headers={"Authorization": f"Bearer {access_token}"})
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                result = json.loads(response.read())
        except HTTPError as exc:
            raise AuthorizationServiceError(exc.code, "IAM rejected the resource request") from None
        except (URLError, TimeoutError, OSError):
            raise AuthorizationServiceError(503, "IAM resource service is unavailable") from None
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise AuthorizationServiceError(502, "IAM returned invalid resources") from None
        _validate_resources(result)
        return result

    def require_model(self, access_token: str, tenant_id: str, model_id: str) -> AuthorizationDecision:
        return self.require(access_token, tenant_id, "model.invoke", resource_id=model_id)


def _validate_resources(nodes: Any, depth: int = 0) -> None:
    if not isinstance(nodes, list) or depth > 64:
        raise AuthorizationServiceError(502, "IAM returned invalid resources")
    for node in nodes:
        if (not isinstance(node, dict) or not isinstance(node.get("code"), str)
                or node.get("resource_type") not in {"menu", "button", "data_rule"}):
            raise AuthorizationServiceError(502, "IAM returned invalid resources")
        _validate_resources(node.get("children", []), depth + 1)


def _validate_data_scope(value: Any, expected_tenant_id: str, expected_subject_id: str | None) -> dict[str, Any]:
    """Validate the complete row-filter contract before handing it to a business query.

    Every OR branch must independently carry the verified tenant. Restricting the
    discriminator and business field names here prevents malformed IAM responses from
    accidentally becoming an unscoped query in an adapter. 绿场：expected_subject_id
    允许为 None（未显式请求 data_scope 的业务码强制范围）；此时保留租户校验，
    仅跳过 owner 分支与本地 sub 的等值断言。
    """
    if (not isinstance(expected_tenant_id, str) or not expected_tenant_id
            or not isinstance(value, dict) or value.get("mode") != "any_of"):
        raise AuthorizationServiceError(502, "IAM returned an invalid data scope")
    constraints = value.get("constraints")
    if not isinstance(constraints, list) or not constraints:
        raise AuthorizationServiceError(502, "IAM returned an empty data scope")
    normalized: list[dict[str, Any]] = []
    for constraint in constraints:
        kind = constraint.get("kind") if isinstance(constraint, dict) else None
        branch_tenant_id = constraint.get("tenant_id") if isinstance(constraint, dict) else None
        if (not isinstance(constraint, dict) or not isinstance(kind, str)
                or not isinstance(branch_tenant_id, str)
                or branch_tenant_id.lower() != expected_tenant_id.lower()
                or kind not in {"tenant", "owner", "organizations"}):
            raise AuthorizationServiceError(502, "IAM returned a cross-tenant or unknown data constraint")
        if kind == "tenant":
            normalized.append({"kind": "tenant", "tenant_id": expected_tenant_id})
        elif kind == "owner":
            user_id = constraint.get("user_id")
            if (constraint.get("field") != "owner_user_id" or not isinstance(user_id, str) or not user_id
                    or (expected_subject_id is not None and user_id != expected_subject_id)):
                raise AuthorizationServiceError(502, "IAM returned an invalid owner constraint")
            normalized.append({"kind": "owner", "field": "owner_user_id", "user_id": user_id,
                               "tenant_id": expected_tenant_id})
        else:
            organization_ids = constraint.get("organization_ids")
            if (constraint.get("field") != "organization_id" or not isinstance(organization_ids, list)
                    or any(not isinstance(item, str) or not item for item in organization_ids)):
                raise AuthorizationServiceError(502, "IAM returned an invalid organization constraint")
            normalized.append({"kind": "organizations", "field": "organization_id",
                               "organization_ids": list(organization_ids), "tenant_id": expected_tenant_id})
    return {"mode": "any_of", "constraints": normalized}


def compile_postgres_data_scope(
    data_scope: Mapping[str, Any],
    *,
    tenant_id: str,
    subject_id: str,
    columns: Mapping[str, str],
    map_tenant_id: Callable[[str], str | int] | None = None,
    map_owner_user_id: Callable[[str, str], str | int] | None = None,
    map_organization_ids: Callable[[Sequence[str], str], Sequence[str | int]] | None = None,
) -> PostgresScopeFilter:
    """将已验证的 IAM any_of 条件编译成安全的 PostgreSQL WHERE 谓词。

    IAM 字段永远不会成为 SQL 标识符；列名仅来自业务代码传入的白名单映射，
    每个 OR 分支都单独 AND 租户条件。本地用户主键不同时必须提供显式映射函数。
    """
    def fail(message: str) -> None:
        raise AuthorizationServiceError(502, message)

    if (not isinstance(tenant_id, str) or not tenant_id.strip()
            or not isinstance(subject_id, str) or not subject_id.strip()
            or not isinstance(data_scope, Mapping) or data_scope.get("mode") != "any_of"):
        fail("Cannot compile an empty or unverified IAM data scope")
    constraints = data_scope.get("constraints")
    if not isinstance(constraints, list) or not constraints:
        fail("Cannot compile an empty or unverified IAM data scope")

    # 业务列只能使用开发者维护的简单列名或 table.column 标识符，并统一加引号。
    def quote_column(name: Any) -> str:
        if not isinstance(name, str) or not name or not all(
            re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", part) for part in name.split(".")
        ):
            fail("IAM data-scope column mapping is missing or invalid")
        return ".".join(f'"{part}"' for part in name.split("."))

    def scalar(value: Any) -> str | int:
        if isinstance(value, str) and value.strip() and "\x00" not in value:
            return value
        if isinstance(value, int) and not isinstance(value, bool):
            return value
        fail("IAM data-scope identity mapping returned an invalid key")

    def mapped_scalar(mapper: Callable[..., Any] | None, *args: Any) -> str | int:
        try:
            value = mapper(*args) if mapper else args[0]
        except Exception:
            # 本地映射服务故障同样必须停止查询，且不能透出数据库异常原文。
            raise AuthorizationServiceError(503, "Business identity mapping service is unavailable") from None
        return scalar(value)

    tenant_value = mapped_scalar(map_tenant_id, tenant_id)
    tenant_column = quote_column(columns.get("tenant_id"))
    params: dict[str, Any] = {}
    branches: list[str] = []

    def bind(value: Any) -> str:
        name = f"iam_scope_{len(params) + 1}"
        params[name] = value
        return f":{name}"

    for constraint in constraints:
        if not isinstance(constraint, Mapping):
            fail("IAM data-scope branch is invalid")
        branch_tenant_id = constraint.get("tenant_id")
        if (not isinstance(branch_tenant_id, str)
                or branch_tenant_id.lower() != tenant_id.lower()):
            fail("IAM data-scope branch does not match the verified tenant")
        tenant_predicate = f"{tenant_column} = {bind(tenant_value)}"
        kind = constraint.get("kind")
        if kind == "tenant":
            branches.append(f"({tenant_predicate})")
            continue
        if kind == "owner":
            owner_subject = constraint.get("user_id")
            if constraint.get("field") != "owner_user_id" or owner_subject != subject_id:
                fail("IAM owner scope does not match the verified subject")
            owner_value = mapped_scalar(map_owner_user_id, owner_subject, tenant_id)
            branches.append(
                f"({tenant_predicate} AND {quote_column(columns.get('owner_user_id'))} = {bind(owner_value)})"
            )
            continue
        if kind == "organizations":
            raw_ids = constraint.get("organization_ids")
            if (constraint.get("field") != "organization_id" or not isinstance(raw_ids, list)
                    or any(not isinstance(item, str) or not item.strip() for item in raw_ids)):
                fail("IAM organization scope is invalid")
            try:
                mapped_ids = map_organization_ids(raw_ids, tenant_id) if map_organization_ids else raw_ids
            except Exception:
                # 组织映射不完整时不能退回到未过滤的租户查询。
                raise AuthorizationServiceError(503, "Business identity mapping service is unavailable") from None
            if not isinstance(mapped_ids, (list, tuple)):
                fail("IAM organization mapping returned an invalid list")
            organization_ids = list(dict.fromkeys(scalar(item) for item in mapped_ids))
            if not organization_ids:
                # 空组织范围必须明确匹配零行，不能退化成仅按租户查询。
                branches.append(f"({tenant_predicate} AND FALSE)")
                continue
            branches.append(
                f"({tenant_predicate} AND {quote_column(columns.get('organization_id'))} = ANY({bind(organization_ids)}))"
            )
            continue
        fail("IAM data scope contains an unsupported constraint")

    if not branches:
        fail("IAM data scope produced no query branches")
    return PostgresScopeFilter(f"({' OR '.join(branches)})", params)
