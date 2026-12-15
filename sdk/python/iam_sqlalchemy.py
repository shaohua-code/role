"""SQLAlchemy 查询范围适配，复用已验证的 PostgreSQL 条件编译器。"""

from iam_authorization import AuthorizationServiceError, compile_postgres_data_scope
from sqlalchemy import text


def apply_data_scope(
    statement,
    decision,
    *,
    tenant_id,
    subject_id,
    columns,
    map_tenant_id=None,
    map_owner_user_id=None,
    map_organization_ids=None,
):
    """列名由业务代码配置，每个 OR 分支强制 AND 租户条件。"""
    if not decision.allowed:
        raise AuthorizationServiceError(403, "Permission denied")
    predicate = compile_postgres_data_scope(
        decision.data_scope,
        tenant_id=tenant_id,
        subject_id=subject_id,
        columns=columns,
        map_tenant_id=map_tenant_id,
        map_owner_user_id=map_owner_user_id,
        map_organization_ids=map_organization_ids,
    )
    return statement.where(text(predicate.sql)).params(**predicate.parameters)
