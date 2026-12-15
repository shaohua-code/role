"""快速接入配置、声明差异与原子写入，保留管理员已维护的授权。"""

import hashlib
import json
from uuid import uuid4

from app.models.application import Application
from app.models.application_resource import ApplicationResource, RoleApplicationResource
from app.models.authorization import Permission, Role, RoleBinding, RolePermission
from app.models.identity import TenantMembership
from app.models.organization import RoleDataScope
from app.schemas.application_integration import ApplicationManifest
from app.services.admin_authorization import AdminAccessGuard
from app.services.permission_kinds import PermissionCatalog
from app.services.permission_namespace import (
    permission_matches_namespace,
    resolve_permission_namespace,
)
from app.services.rbac_guards import PermissionEnforcer
from app.services.role_provisioning import TEMPLATE_ROLE_KEYS
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session


class ApplicationIntegration:
    @staticmethod
    def load(db, actor, application_id, *, manage=False, lock=False):
        statement = select(Application).where(Application.id == application_id)
        if lock:
            statement = statement.with_for_update()
        app = db.scalar(statement)
        if not app or not AdminAccessGuard.has_application_admin_access(
            actor,
            app.tenant_id,
            db,
            application_id=application_id,
            manage=manage,
        ):
            raise HTTPException(404, "应用不存在")
        return app

    @staticmethod
    def snapshot(db: Session, app: Application):
        permissions = {
            p.code: p
            for p in db.scalars(
                select(Permission).where(
                    Permission.catalog_namespace == app.permission_namespace,
                )
            ).all()
        }
        resources = {
            r.code: r
            for r in db.scalars(
                select(ApplicationResource).where(
                    ApplicationResource.application_id == app.id,
                )
            ).all()
        }
        roles = {
            r.key: r
            for r in db.scalars(select(Role).where(Role.application_id == app.id)).all()
        }
        return permissions, resources, roles

    @staticmethod
    def plan(
        db: Session, app: Application, manifest: ApplicationManifest, *, actor=None
    ):
        permissions, resources, roles = ApplicationIntegration.snapshot(db, app)
        if actor is not None and manifest.role_templates:
            PermissionEnforcer.ensure_codes(
                actor,
                db,
                "button.roles.manage",
                tenant_id=app.tenant_id,
                application_id=app.id,
            )
            declared = {entry.code: entry for entry in manifest.permissions}
            if any(
                role.key not in roles
                and any(
                    declared[grant.permission].resource_type not in {"menu", "button"}
                    for grant in role.grants
                )
                for role in manifest.role_templates
            ):
                PermissionEnforcer.ensure_data_scope_management(
                    actor, db, app.tenant_id
                )
        conflicts = []
        changes = []
        for entry in manifest.permissions:
            if ".scope." in entry.code:
                raise HTTPException(422, "数据范围叶子由服务端生成，不能在声明中注册")
            if not permission_matches_namespace(entry.code, app.permission_namespace):
                raise HTTPException(422, "权限编码必须属于当前应用命名空间")
            resolve_permission_namespace(
                code=entry.code, catalog_namespace=app.permission_namespace
            )
            current = permissions.get(entry.code)
            expected_scope = entry.resource_type not in {"menu", "button"}
            if current and (
                current.resource_type != entry.resource_type
                or current.scope != entry.scope
                or current.requires_data_scope != expected_scope
                or current.surface != "business"
                or current.status != "active"
            ):
                conflicts.append(f"权限 {entry.code} 与现有定义不同或已停用")
            changes.append(
                {
                    "type": "permission",
                    "code": entry.code,
                    "action": "keep" if current else "create",
                }
            )
        by_id = {r.id: r.code for r in resources.values()}
        for entry in manifest.resources:
            if not permission_matches_namespace(entry.code, app.permission_namespace):
                raise HTTPException(422, "资源编码必须属于当前应用命名空间")
            current = resources.get(entry.code)
            if current and (
                current.resource_type != entry.resource_type
                or by_id.get(current.parent_id) != entry.parent_code
                or current.path != entry.path
                or current.status != "active"
                or (current.extra or {}).get("permission_code") != entry.permission_code
            ):
                conflicts.append(f"资源 {entry.code} 与现有定义不同或已停用")
            changes.append(
                {
                    "type": "resource",
                    "code": entry.code,
                    "action": "keep" if current else "create",
                }
            )
        for entry in manifest.role_templates:
            if entry.key in TEMPLATE_ROLE_KEYS:
                raise HTTPException(422, "不能覆盖平台预置角色")
            changes.append(
                {
                    "type": "role",
                    "code": entry.key,
                    "action": "keep" if entry.key in roles else "create",
                }
            )
        state = {
            "app": [str(app.id), app.permission_namespace, app.status],
            "manifest": manifest.model_dump(),
            "permissions": sorted(
                (
                    p.code,
                    p.status,
                    p.resource_type,
                    p.scope,
                    p.surface,
                    p.requires_data_scope,
                )
                for p in permissions.values()
            ),
            "resources": sorted(
                (
                    r.code,
                    r.status,
                    str(r.parent_id),
                    r.path,
                    r.resource_type,
                    (r.extra or {}).get("permission_code"),
                )
                for r in resources.values()
            ),
            "roles": sorted((r.key, str(r.id), r.status) for r in roles.values()),
        }
        fingerprint = hashlib.sha256(
            json.dumps(state, sort_keys=True).encode()
        ).hexdigest()
        return {
            "fingerprint": fingerprint,
            "changes": changes,
            "conflicts": conflicts,
            "can_apply": app.status == "active" and not conflicts,
            "notes": [
                "已有角色及其授权保留；模板仅在首次创建角色时应用。",
                "同步不删除、不重新启用已有目录项。",
            ],
        }

    @staticmethod
    def apply(db, actor, app, manifest, expected_fingerprint):
        # 预览与写入均复核同一应用角色门禁和数据范围写门禁。
        plan = ApplicationIntegration.plan(db, app, manifest, actor=actor)
        if plan["fingerprint"] != expected_fingerprint:
            raise HTTPException(409, "配置或声明已变化，请重新预览")
        if not plan["can_apply"]:
            raise HTTPException(409, "声明存在冲突或应用已停用，请先修正")
        permissions, resources, roles = ApplicationIntegration.snapshot(db, app)
        for entry in manifest.permissions:
            if entry.code in permissions:
                continue
            row = Permission(
                id=uuid4(),
                code=entry.code,
                catalog_namespace=app.permission_namespace,
                resource_type=entry.resource_type,
                scope=entry.scope,
                description=entry.description,
                surface="business",
                kind="api",
                status="active",
                requires_data_scope=entry.resource_type not in {"menu", "button"},
            )
            db.add(row)
            db.flush()
            PermissionCatalog.ensure_data_scope_children(db, row)
            permissions[row.code] = row
        pending = list(manifest.resources)
        while pending:
            for entry in pending[:]:
                if entry.parent_code and entry.parent_code not in resources:
                    continue
                if entry.code not in resources:
                    row = ApplicationResource(
                        id=uuid4(),
                        application_id=app.id,
                        code=entry.code,
                        name=entry.name,
                        resource_type=entry.resource_type,
                        path=entry.path,
                        icon=entry.icon,
                        sort=entry.sort,
                        parent_id=resources[entry.parent_code].id
                        if entry.parent_code
                        else None,
                        extra={"permission_code": entry.permission_code}
                        if entry.permission_code
                        else {},
                        status="active",
                    )
                    db.add(row)
                    resources[row.code] = row
                pending.remove(entry)
            db.flush()
        for entry in manifest.role_templates:
            if entry.key in roles:
                continue
            role = Role(
                id=uuid4(),
                tenant_id=app.tenant_id,
                application_id=app.id,
                kind="application",
                scope="member",
                key=entry.key,
                name=entry.name,
                status="active",
            )
            db.add(role)
            db.flush()
            for grant in entry.grants:
                permission = permissions[grant.permission]
                db.add(RolePermission(role_id=role.id, permission_id=permission.id))
                if permission.requires_data_scope:
                    db.add(
                        RoleDataScope(
                            tenant_id=app.tenant_id,
                            role_id=role.id,
                            permission_id=permission.id,
                            scope_type=grant.data_scope,
                            organization_ids=[],
                        )
                    )
                    leaf = db.scalar(
                        select(Permission).where(
                            Permission.code
                            == PermissionCatalog.data_scope_code(
                                permission.code, grant.data_scope
                            )
                        )
                    )
                    if leaf is not None:
                        db.add(RolePermission(role_id=role.id, permission_id=leaf.id))
            ids = set()
            for code in entry.resources:
                node = resources[code]
                while node:
                    ids.add(node.id)
                    node = next(
                        (r for r in resources.values() if r.id == node.parent_id), None
                    )
            db.add_all(
                RoleApplicationResource(role_id=role.id, resource_id=rid) for rid in ids
            )
        db.flush()
        return plan

    @staticmethod
    def configuration(db, app, issuer):
        permissions, resources, roles = ApplicationIntegration.snapshot(db, app)
        policies = db.scalars(
            select(RoleDataScope).where(
                RoleDataScope.role_id.in_([r.id for r in roles.values()])
            )
        ).all()
        grants = db.execute(
            select(RolePermission.role_id, RolePermission.permission_id).where(
                RolePermission.role_id.in_([r.id for r in roles.values()]),
            )
        ).all()
        policy_pairs = {(p.role_id, p.permission_id) for p in policies}
        code_by_id = {p.id: p.code for p in permissions.values()}
        active_permissions = {
            code: p for code, p in permissions.items() if p.status == "active"
        }
        active_roles = {r.id for r in roles.values() if r.status == "active"}
        grant_pairs = set(grants)
        has_direct_member = (
            db.scalar(
                select(RoleBinding.membership_id)
                .join(
                    TenantMembership,
                    TenantMembership.id == RoleBinding.membership_id,
                )
                .where(
                    RoleBinding.role_id.in_(active_roles),
                    TenantMembership.status == "active",
                    TenantMembership.tenant_id == app.tenant_id,
                )
                .limit(1)
            )
            is not None
        )
        missing = []
        for role_id, permission_id in grants:
            code = code_by_id.get(permission_id)
            permission = active_permissions.get(code)
            if (
                not permission
                or role_id not in active_roles
                or not permission.requires_data_scope
            ):
                continue
            has_leaf = any(
                (role_id, leaf.id) in grant_pairs
                for scope in (
                    "self",
                    "tenant",
                    "organization",
                    "organization_tree",
                    "selected_organizations",
                )
                if (
                    leaf := active_permissions.get(
                        PermissionCatalog.data_scope_code(code, scope)
                    )
                )
            )
            if (role_id, permission_id) not in policy_pairs and not has_leaf:
                missing.append(code)
        return {
            "application_id": str(app.id),
            "client_id": app.client_id,
            "permission_namespace": app.permission_namespace,
            "issuer": issuer.rstrip("/") if issuer else None,
            "redirect_uris": app.redirect_uris,
            "checks": [
                {
                    "key": "active",
                    "label": "应用已启用",
                    "passed": app.status == "active",
                },
                {
                    "key": "redirect",
                    "label": "已登记登录回调",
                    "passed": bool(app.redirect_uris),
                },
                {
                    "key": "issuer",
                    "label": "已配置统一登录地址",
                    "passed": bool(issuer),
                },
                {
                    "key": "permissions",
                    "label": "已登记业务权限",
                    "passed": bool(active_permissions),
                },
                {
                    "key": "roles",
                    "label": "已创建活动业务角色",
                    "passed": any(
                        r.key not in TEMPLATE_ROLE_KEYS and r.status == "active"
                        for r in roles.values()
                    ),
                },
                {
                    "key": "scopes",
                    "label": "已授权业务操作配置了数据范围",
                    "passed": bool(grants) and not missing,
                },
                {
                    "key": "member",
                    "label": "已直接绑定测试成员",
                    "passed": has_direct_member,
                },
            ],
            "missing_data_scopes": sorted(set(missing)),
            "runtime_verified": False,
            "counts": {
                "permissions": len(permissions),
                "resources": len(resources),
                "roles": len(roles),
            },
        }
