"""管理面守卫：菜单/按钮节点判权 + 授权范围（只能向下）数据边界。

三管理员语义（platform.admin 超管 / tenant.admin 租户级 / app.admin 应用级 / app.member 成员）：
- 管理接口主门禁：ensure_codes（节点判权，menu.*/button.*）+ ensure_scope（范围下限）；
- 数据边界：超管全域；租户级限操作者所有租户；应用级限操作者所有应用；
- 权限节点由角色派生，供 GET /auth/me(/capabilities) 裁菜单与按钮；前端码不可信。

守卫逻辑收敛为三个服务类（全部静态方法，db 会话由调用方传入）：
- PermissionEnforcer：判权与范围门禁（ensure_* / user_has_*）；
- ActorVisibility：操作者可见性与数据边界（list_actor_* / assert_actor_* / operator_scope）；
- AuthVersionService：角色/组变更后的 auth_version 联动（bump_*）。
"""

from __future__ import annotations

import logging
from collections.abc import Iterable, Sequence
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session

from app.models.application import Application
from app.models.authorization import Permission, Role, RoleBinding, RolePermission
from app.models.groups import UserGroup, UserGroupMembership, UserGroupRole
from app.models.identity import Tenant, TenantMembership, User
from app.services.effective_roles import EffectiveRoleResolver
from app.services.permission_kinds import (
    BUTTON_CODES,
    MANAGEMENT_NODE_CODES,
    ROLE_SCOPE_APP,
    ROLE_SCOPE_MEMBER,
    ROLE_SCOPE_RANK,
    ROLE_SCOPE_SUPER,
    ROLE_SCOPE_TENANT,
    TEMPLATE_ROLE_SCOPES,
    PermissionCatalog,
)
from app.services.role_provisioning import (
    L1_ROLE_KEY,
    L2_ROLE_KEY,
    L3_ROLE_KEY,
    L4_ROLE_KEY,
    RoleProvisioning,
)
# 平台管理租户 slug：capabilities 对非超管排除该租户（平台租户隔离）。
from app.db.seed_greenfield import PLATFORM_TENANT_SLUG

logger = logging.getLogger(__name__)

# 敏感写节点：按钮节点全集（写类操作一律经按钮节点收口，防同名自定义角色误扩权）。
SENSITIVE_NODE_CODES: frozenset[str] = frozenset(BUTTON_CODES)


class PermissionEnforcer:
    @staticmethod
    def ensure_data_scope_management(user, db, tenant_id):
        """普通入口与声明同步共用数据范围写门禁，L3 与组织管理节点缺一不可。"""
        from app.services.role_provisioning import L3_ROLE_KEY

        PermissionEnforcer.ensure_codes(user, db, "button.org.manage", tenant_id=tenant_id,
                                        detail="缺少数据范围管理权限：button.org.manage")
        PermissionEnforcer.ensure_roles(user, db, (L3_ROLE_KEY,), tenant_id=tenant_id,
                                        detail="数据范围仅租户管理员（L3）及以上可配置")

    """判权与范围门禁：节点判权（menu.*/button.*）、角色门禁与授权范围下限。"""

    @staticmethod
    def user_has_management_code(
        user: User,
        db: Session,
        code: str,
        *,
        tenant_id: UUID | None = None,
        application_id: UUID | None = None,
        resource_id: str | None = None,
    ) -> bool:
        """判定用户是否持某管理面节点（菜单/按钮）；超管平台角色覆盖全部节点（代管）。"""
        if EffectiveRoleResolver.user_is_platform_admin(user, db):
            return True
        statement = select(TenantMembership).where(
            TenantMembership.user_id == user.id,
            TenantMembership.status == "active",
        )
        if tenant_id is not None:
            statement = statement.where(TenantMembership.tenant_id == tenant_id)
        memberships = db.scalars(statement).all()
        for membership in memberships:
            if PermissionEnforcer._membership_has_management_code(
                db, membership, code, application_id=application_id, resource_id=resource_id,
            ):
                return True
        return False

    @staticmethod
    def list_actor_code_tenant_ids(user: User, db: Session, code: str) -> set[UUID] | None:
        """操作者「在哪些租户内」持有指定管理面节点；None 表示超管（全域）。

        管理面节点的效力以授予它的角色所绑定的成员身份为界：租户 A 的管理员在租户 B
        只是普通成员时，对 B 不持有任何来自 A 的节点。用户目录、建人、停用等落到具体
        租户的读写一律以本方法返回的集合为数据边界。
        """
        if EffectiveRoleResolver.user_is_platform_admin(user, db):
            return None
        tenant_ids: set[UUID] = set()
        memberships = db.scalars(select(TenantMembership).where(
            TenantMembership.user_id == user.id,
            TenantMembership.status == "active",
        )).all()
        for membership in memberships:
            # 逐个成员身份判码：命中即记入该成员身份所在租户（含应用角色管理码的租户内加宽）。
            if PermissionEnforcer._membership_has_management_code(
                db, membership, code, application_id=None, resource_id=None,
            ):
                tenant_ids.add(membership.tenant_id)
        return tenant_ids

    @staticmethod
    def _membership_has_management_code(
        db: Session,
        membership: TenantMembership,
        code: str,
        *,
        application_id: UUID | None,
        resource_id: str | None,
    ) -> bool:
        """在单个成员身份上查管理面节点（含应用角色加宽）。"""
        tenant_id = membership.tenant_id
        roles = EffectiveRoleResolver.list_effective_roles(
            db, membership_id=membership.id, tenant_id=tenant_id, application_id=application_id,
        )
        if application_id is None:
            # 加宽：应用角色授予的管理节点在其租户内生效。
            roles = list(roles) + list(db.scalars(select(Role).where(
                Role.id.in_(EffectiveRoleResolver.authorized_role_ids_statement(membership.id, tenant_id)),
                Role.status == "active",
                Role.tenant_id == tenant_id,
                Role.application_id.isnot(None),
            )).all())
        if not roles:
            return False
        query = (
            select(Permission.id)
            .join(RolePermission, RolePermission.permission_id == Permission.id)
            .where(
                RolePermission.role_id.in_([role.id for role in roles]),
                Permission.code == code,
                Permission.status == "active",
                Permission.surface == "management",
            )
        )
        if resource_id is None:
            query = query.where(RolePermission.resource_id.is_(None))
        else:
            query = query.where(
                RolePermission.resource_id.is_(None) | (RolePermission.resource_id == resource_id),
            )
        return db.scalar(query.limit(1)) is not None

    @staticmethod
    def user_has_any_role(
        user: User,
        db: Session,
        role_keys: Sequence[str],
        *,
        tenant_id: UUID | None = None,
        application_id: UUID | None = None,
    ) -> bool:
        """是否持有 role_keys 中任一有效角色；可选钉住租户 / 应用作用域。

        - tenant_id 限定成员身份所在租户；
        - application_id 指定时：钉住该应用的角色必须匹配；application_id 为空的租户/平台
          角色若 key 命中也算通过（例如在应用路由上同时允许 tenant.admin）。
        """
        keys = {key for key in role_keys if key}
        if not keys:
            return False
        statement = select(TenantMembership).where(
            TenantMembership.user_id == user.id,
            TenantMembership.status == "active",
        )
        if tenant_id is not None:
            statement = statement.where(TenantMembership.tenant_id == tenant_id)
        memberships = db.scalars(statement).all()
        for membership in memberships:
            roles = db.scalars(select(Role).where(
                Role.id.in_(EffectiveRoleResolver.authorized_role_ids_statement(membership.id, membership.tenant_id)),
                Role.status == "active",
                # 平台类角色全局生效；应用类角色仍要求与成员同租户。
                or_(Role.application_id.is_(None), Role.tenant_id == membership.tenant_id),
                Role.key.in_(keys),
            )).all()
            for role in roles:
                if application_id is not None and role.application_id is not None:
                    if role.application_id != application_id:
                        continue
                return True
        return False

    @staticmethod
    def ensure_roles(
        user: User,
        db: Session,
        role_keys: Sequence[str],
        *,
        tenant_id: UUID | None = None,
        application_id: UUID | None = None,
        allow_platform_admin: bool = True,
        detail: str | None = None,
    ) -> None:
        """无匹配角色时 403。超管（及开启时的破窗）在 allow_platform_admin 下直接放行。"""
        from app.core.security import is_platform_admin_user

        if allow_platform_admin and is_platform_admin_user(user, db):
            return
        if PermissionEnforcer.user_has_any_role(
            user, db, role_keys, tenant_id=tenant_id, application_id=application_id,
        ):
            return
        raise HTTPException(
            status_code=403,
            detail=detail or f"缺少所需角色：{', '.join(role_keys)}",
        )

    @staticmethod
    def ensure_codes(
        user: User,
        db: Session,
        *codes: str,
        tenant_id: UUID | None = None,
        application_id: UUID | None = None,
        detail: str | None = None,
    ) -> None:
        """无匹配菜单/按钮节点时 403。超管整段放行；节点编码即判权单元，无模板回退。"""
        from app.core.security import is_platform_admin_user

        if is_platform_admin_user(user, db):
            return
        held = [code for code in codes if code]
        for code in held:
            if PermissionEnforcer.user_has_management_code(
                user, db, code, tenant_id=tenant_id, application_id=application_id,
            ):
                return
        raise HTTPException(
            status_code=403,
            detail=detail or f"缺少管理权限：{', '.join(held)}",
        )

    @staticmethod
    def ensure_scope(
        user: User,
        db: Session,
        needed: str,
        *,
        detail: str | None = None,
    ) -> None:
        """范围只能向下：操作者范围秩低于要求时 403（如应用级不能做租户级操作）。"""
        if ROLE_SCOPE_RANK.get(ActorVisibility.operator_scope(user, db), 0) >= ROLE_SCOPE_RANK.get(needed, 0):
            return
        raise HTTPException(
            status_code=403,
            detail=detail or f"授权范围不足：需要 {needed} 级及以上",
        )

    @staticmethod
    def scope_at_least(user: User, db: Session, needed: str) -> bool:
        """范围秩比较的布尔版（前端可见性/文案分支用）。"""
        return ROLE_SCOPE_RANK.get(ActorVisibility.operator_scope(user, db), 0) >= ROLE_SCOPE_RANK.get(needed, 0)

    @staticmethod
    def scope_at_least_in_tenant(user: User, db: Session, tenant_id: UUID, needed: str) -> bool:
        """范围秩比较的租户内版本：只看绑定在目标租户成员身份上的有效角色。

        跨租户收口：操作者在租户 A 持租户级角色、在租户 B 只是普通成员时，
        对 B 的请求不能凭 A 的范围秩放行（产品需求 §3.2：数据边界按租户隔离）。
        """
        scope = ActorVisibility.operator_scope_in_tenant(user, db, tenant_id)
        return ROLE_SCOPE_RANK.get(scope, 0) >= ROLE_SCOPE_RANK.get(needed, 0)

    @staticmethod
    def ensure_scope_in_tenant(user: User, db: Session, tenant_id: UUID, needed: str, *,
                               detail: str | None = None) -> None:
        """租户内范围下限门禁：非超管在目标租户的有效角色范围秩不低于 needed，否则 403。"""
        from app.core.security import is_platform_admin_user

        if is_platform_admin_user(user, db):
            return
        if PermissionEnforcer.scope_at_least_in_tenant(user, db, tenant_id, needed):
            return
        raise HTTPException(
            status_code=403,
            detail=detail or f"在当前租户的授权范围不足：需要 {needed} 级及以上",
        )

    @staticmethod
    def ensure_role_appointment_ceiling(
        user: User, db: Session, tenant_id: UUID, role: Role, *, detail: str | None = None,
    ) -> None:
        """任命天花板（只能向下），范围一律按目标租户内计算；绑定、替换、建人、用户组挂角色共用。

        platform.admin / tenant.admin 仅超管可任命；app.admin 任命需要租户级及以上
        （应用级不能向上）；自定义角色要求操作者在该租户内的范围秩不低于角色范围。
        """
        from app.core.security import is_platform_admin_user
        from app.services.permission_kinds import ROLE_SCOPE_TENANT
        from app.services.role_provisioning import (
            L1_ROLE_KEY,
            L2_ROLE_KEY,
            L3_ROLE_KEY,
            TEMPLATE_ROLE_KEYS,
        )

        if is_platform_admin_user(user, db):
            return
        if role.key == L1_ROLE_KEY:
            raise HTTPException(403, detail or "不能任命平台超级管理员")
        if role.key == L3_ROLE_KEY:
            raise HTTPException(403, detail or "不能任命租户管理员")
        if role.key == L2_ROLE_KEY and role.application_id:
            PermissionEnforcer.ensure_scope_in_tenant(
                user, db, tenant_id, ROLE_SCOPE_TENANT,
                detail=detail or "任命应用管理员需要租户级及以上范围")
        elif role.key not in TEMPLATE_ROLE_KEYS:
            PermissionEnforcer.ensure_scope_in_tenant(
                user, db, tenant_id, ActorVisibility.effective_role_scope(role),
                detail=detail or "不能绑定高于自己授权范围的角色")

    @staticmethod
    def ensure_role_removal_ceiling(
        user: User, db: Session, tenant_id: UUID, role: Role, *, detail: str | None = None,
    ) -> None:
        """解绑/移除角色的天花板，与任命对称（只能向下）。

        没有这道闸门时，持 button.roles.manage 的应用管理员可以解绑或清空同租户
        任意成员（含租户管理员）的角色。platform.admin / tenant.admin 模板仅超管可解绑；
        app.admin 模板的撤职需要租户级及以上；自定义角色按操作者在目标租户内的范围秩判定。
        """
        from app.core.security import is_platform_admin_user
        from app.services.permission_kinds import ROLE_SCOPE_TENANT
        from app.services.role_provisioning import (
            L1_ROLE_KEY,
            L2_ROLE_KEY,
            L3_ROLE_KEY,
            TEMPLATE_ROLE_KEYS,
        )

        if is_platform_admin_user(user, db):
            return
        if role.key in (L1_ROLE_KEY, L3_ROLE_KEY):
            raise HTTPException(403, detail or "不能解绑平台超级管理员或租户管理员角色")
        if role.key == L2_ROLE_KEY and role.application_id:
            PermissionEnforcer.ensure_scope_in_tenant(
                user, db, tenant_id, ROLE_SCOPE_TENANT,
                detail=detail or "撤职应用管理员需要租户级及以上范围")
        elif role.key not in TEMPLATE_ROLE_KEYS:
            PermissionEnforcer.ensure_scope_in_tenant(
                user, db, tenant_id, ActorVisibility.effective_role_scope(role),
                detail=detail or "不能解绑高于自己授权范围的角色")


class ActorVisibility:
    """操作者可见性：授权范围推导、数据边界（租户/应用集合）与角色可见可管判定。"""

    @staticmethod
    def effective_role_scope(role: Role) -> str:
        """角色授权范围：roles.scope 列为准；存量空值按模板 key / 钉应用推导。"""
        scope = getattr(role, "scope", None)
        if scope in ROLE_SCOPE_RANK:
            return scope
        if role.key in TEMPLATE_ROLE_SCOPES:
            return TEMPLATE_ROLE_SCOPES[role.key]
        return ROLE_SCOPE_APP if role.application_id is not None else ROLE_SCOPE_TENANT

    @staticmethod
    def operator_scope(user: User, db: Session) -> str:
        """操作者授权范围 = 其全部有效平台角色范围的最高秩（超管 > 租户级 > 应用级 > 成员）。"""
        from app.core.security import is_platform_admin_user

        if is_platform_admin_user(user, db):
            return ROLE_SCOPE_SUPER
        best = ROLE_SCOPE_MEMBER
        memberships = db.scalars(select(TenantMembership).where(
            TenantMembership.user_id == user.id,
            TenantMembership.status == "active",
        )).all()
        for membership in memberships:
            # 操作者范围看其全部有效角色（含钉应用的应用类角色：L2/L4 的 app.admin/app.member
            # 也参与范围推导）；平台角色全局化后不再按角色租户过滤，跨租户任命的应用角色同样计入。
            roles = db.scalars(select(Role).where(
                Role.id.in_(EffectiveRoleResolver.authorized_role_ids_statement(membership.id, membership.tenant_id)),
                Role.status == "active",
            )).all()
            for role in roles:
                if ROLE_SCOPE_RANK.get(ActorVisibility.effective_role_scope(role), 0) > ROLE_SCOPE_RANK[best]:
                    best = ActorVisibility.effective_role_scope(role)
        return best

    @staticmethod
    def operator_scope_in_tenant(user: User, db: Session, tenant_id: UUID) -> str:
        """操作者在指定租户内的授权范围：只统计绑定在该租户成员身份上的有效角色，取最高秩。

        与 operator_scope（跨全部成员身份）的区别：任命、解绑、建人等落到具体租户的
        操作必须用本方法，否则租户 A 的管理员能凭 A 的范围操作租户 B。
        """
        from app.core.security import is_platform_admin_user

        # 超管角色绑定在平台租户成员身份上，对任意目标租户都显式代管放行。
        if is_platform_admin_user(user, db):
            return ROLE_SCOPE_SUPER
        membership = db.scalar(select(TenantMembership).where(
            TenantMembership.user_id == user.id,
            TenantMembership.tenant_id == tenant_id,
            TenantMembership.status == "active",
        ))
        best = ROLE_SCOPE_MEMBER
        if not membership:
            return best
        roles = db.scalars(select(Role).where(
            Role.id.in_(EffectiveRoleResolver.authorized_role_ids_statement(membership.id, membership.tenant_id)),
            Role.status == "active",
            or_(Role.application_id.is_(None), Role.tenant_id == membership.tenant_id),
        )).all()
        for role in roles:
            if ROLE_SCOPE_RANK.get(ActorVisibility.effective_role_scope(role), 0) > ROLE_SCOPE_RANK[best]:
                best = ActorVisibility.effective_role_scope(role)
        return best

    @staticmethod
    def list_actor_roles(user: User, db: Session) -> list[dict]:
        """列出用户全部有效角色（跨活跃成员身份），供 GET /auth/me 返回。

        每项含 key / kind / scope / name / tenant_id / application_id；同一角色 key 可因
        不同租户或应用出现多次。算法复用 authorized_role_ids_statement，与 OIDC 入场一致。
        平台角色全局化：平台类角色跨租户生效，tenant_id 为绑定发生时所在成员身份的租户。
        """
        payload: list[dict] = []
        memberships = db.scalars(select(TenantMembership).where(
            TenantMembership.user_id == user.id,
            TenantMembership.status == "active",
        )).all()
        for membership in memberships:
            roles = db.scalars(select(Role).where(
                Role.id.in_(EffectiveRoleResolver.authorized_role_ids_statement(membership.id, membership.tenant_id)),
                Role.status == "active",
                # 平台类角色全局生效；应用类角色仍要求与成员同租户。
                or_(Role.application_id.is_(None), Role.tenant_id == membership.tenant_id),
            )).all()
            for role in roles:
                payload.append({
                    "key": role.key,
                    "kind": role.kind,
                    "scope": ActorVisibility.effective_role_scope(role),
                    "name": role.name,
                    "tenant_id": str(membership.tenant_id),
                    "application_id": str(role.application_id) if role.application_id else None,
                })
        return payload

    @staticmethod
    def list_actor_management_tenant_ids(user: User, db: Session) -> set[UUID] | None:
        """租户级数据边界：None=超管（全域可查）；否则操作者全部活跃成员身份的租户 ID 集合。

        调用方必须把查询范围限制在这些租户内。空集合 = 无任何范围。
        """
        if EffectiveRoleResolver.user_is_platform_admin(user, db):
            return None
        return set(db.scalars(select(TenantMembership.tenant_id).where(
            TenantMembership.user_id == user.id,
            TenantMembership.status == "active",
        )).all())

    @staticmethod
    def actor_has_tenant_admin(user: User, db: Session, *, tenant_id: UUID | None = None) -> bool:
        """是否持有租户管理员角色（超管视为代管通过）。"""
        if EffectiveRoleResolver.user_is_platform_admin(user, db):
            return True
        return PermissionEnforcer.user_has_any_role(user, db, (L3_ROLE_KEY,), tenant_id=tenant_id)

    @staticmethod
    def list_actor_bound_application_ids(user: User, db: Session) -> set[UUID]:
        """操作者绑定的应用集合：持有任意钉住该应用的活跃角色（含应用成员/业务角色）。"""
        ids: set[UUID] = set()
        memberships = db.scalars(select(TenantMembership).where(
            TenantMembership.user_id == user.id,
            TenantMembership.status == "active",
        )).all()
        for membership in memberships:
            rows = db.scalars(select(Role.application_id).where(
                Role.id.in_(EffectiveRoleResolver.authorized_role_ids_statement(membership.id, membership.tenant_id)),
                Role.status == "active",
                Role.tenant_id == membership.tenant_id,
                Role.application_id.isnot(None),
            )).all()
            ids.update(app_id for app_id in rows if app_id is not None)
        return ids

    @staticmethod
    def list_actor_visible_application_ids(user: User, db: Session) -> set[UUID] | None:
        """可见应用集合（应用级数据边界）。None=超管不限制。

        租户级及以上：其全部租户下的应用；应用级：绑定的应用（app.member 绑定即属于）。
        两者并集（用户可能同时持有租户级与应用级角色）。
        """
        if EffectiveRoleResolver.user_is_platform_admin(user, db):
            return None
        visible: set[UUID] = set()
        if PermissionEnforcer.scope_at_least(user, db, ROLE_SCOPE_TENANT):
            tenant_ids = ActorVisibility.list_actor_management_tenant_ids(user, db)
            if tenant_ids:
                visible.update(db.scalars(select(Application.id).where(
                    Application.tenant_id.in_(tenant_ids),
                )).all())
        visible.update(ActorVisibility.list_actor_bound_application_ids(user, db))
        return visible

    @staticmethod
    def actor_grantable_management_codes(user: User, db: Session) -> frozenset[str] | None:
        """操作者可授、因而可在目录看见的管理面节点。None=超管全量。按已挂节点并集。"""
        if EffectiveRoleResolver.user_is_platform_admin(user, db):
            return None
        codes: set[str] = set()
        memberships = db.scalars(select(TenantMembership).where(
            TenantMembership.user_id == user.id,
            TenantMembership.status == "active",
        )).all()
        for membership in memberships:
            roles = db.scalars(select(Role).where(
                Role.id.in_(EffectiveRoleResolver.authorized_role_ids_statement(membership.id, membership.tenant_id)),
                Role.status == "active",
                # 平台类角色全局生效；应用类角色仍要求与成员同租户。
                or_(Role.application_id.is_(None), Role.tenant_id == membership.tenant_id),
            )).all()
            codes.update(ActorVisibility._codes_for_roles(db, roles))
        return frozenset(codes)

    @staticmethod
    def list_actor_visible_business_namespaces(user: User, db: Session) -> set[str] | None:
        """可见业务码命名空间。None=超管不限制。"""
        app_ids = ActorVisibility.list_actor_visible_application_ids(user, db)
        if app_ids is None:
            return None
        if not app_ids:
            return set()
        return set(db.scalars(select(Application.permission_namespace).where(
            Application.id.in_(app_ids),
        )).all())

    @staticmethod
    def assert_actor_can_see_role(user: User, db: Session, role: Role) -> None:
        """角色可见性：范围只能向下（操作者范围秩 ≥ 角色范围秩）且租户/应用在数据边界内。

        平台角色全局化：平台类角色（application_id IS NULL）全局可见，跳过租户边界校验；
        应用类角色仍要求角色租户与应用都在数据边界内。
        """
        if role.application_id is not None:
            ActorVisibility.ensure_tenant_in_actor_scope(user, db, role.tenant_id)
        if EffectiveRoleResolver.user_is_platform_admin(user, db):
            return
        role_scope = ActorVisibility.effective_role_scope(role)
        if ROLE_SCOPE_RANK.get(ActorVisibility.operator_scope(user, db), 0) < ROLE_SCOPE_RANK.get(role_scope, 0):
            raise HTTPException(status_code=404, detail="角色不存在")
        if role.application_id is not None:
            if role.application_id not in ActorVisibility.list_actor_visible_application_ids(user, db):
                raise HTTPException(status_code=404, detail="角色不存在")

    @staticmethod
    def assert_actor_can_manage_role(user: User, db: Session, role: Role) -> None:
        """角色可管理性：可见（范围只能向下）之外，预置模板仅本级及以上可改授权。"""
        ActorVisibility.assert_actor_can_see_role(user, db, role)
        if EffectiveRoleResolver.user_is_platform_admin(user, db):
            return
        # 模板角色只能被同级或更高级范围的管理员改授权（应用级不能改租户级模板）。
        if role.key in TEMPLATE_ROLE_SCOPES:
            PermissionEnforcer.ensure_scope(
                user, db, ActorVisibility.effective_role_scope(role),
                detail="不能配置更高级范围预置角色的授权",
            )

    @staticmethod
    def ensure_tenant_in_actor_scope(
        user: User,
        db: Session,
        tenant_id: UUID,
    ) -> None:
        """非超管用户访问他租户资源时默认拒绝（403）；超管直接放行。"""
        scope = ActorVisibility.list_actor_management_tenant_ids(user, db)
        if scope is None:
            return
        if tenant_id not in scope:
            raise HTTPException(status_code=403, detail="无权访问该租户范围内的数据")

    @staticmethod
    def user_is_break_glass(user: User) -> bool:
        """灾备破窗：仅当 ALLOW_BOOTSTRAP_EMAIL_BYPASS=true 且邮箱匹配引导账号。

        正常路径恒为 False；开启时写审计应携带 break_glass=true 标记。
        """
        from app.core.config import get_settings

        settings = get_settings()
        if not settings.allow_bootstrap_email_bypass or not settings.bootstrap_admin_email:
            return False
        if getattr(user, "_auth_protocol", None) == "oidc" or not user.email:
            return False
        return user.email.casefold() == settings.bootstrap_admin_email.casefold()

    @staticmethod
    def list_management_capabilities(user: User, db: Session) -> dict:
        """汇总用户全部管理面能力，供 GET /auth/me/capabilities 与前端 consoleMode 使用。

        返回结构：
        {"platform_admin": bool, "scope": "super|tenant|app|member", "platform_codes": [菜单/按钮节点],
         "tenants": [{"tenant_id", "codes", "applications": [{"application_id", "codes"}]}], "roles": [...]}
        """
        platform_admin = EffectiveRoleResolver.user_is_platform_admin(user, db)
        scope = ActorVisibility.operator_scope(user, db)
        # 超管带上全部菜单/按钮节点，侧栏与写按钮按码裁剪；其余按持有节点并集。
        platform_codes = list(PermissionCatalog.all_ui_codes()) if platform_admin else []

        tenants_payload: list[dict] = []
        membership_statement = select(TenantMembership).where(
            TenantMembership.user_id == user.id,
            TenantMembership.status == "active",
        )
        if not platform_admin:
            # 平台租户隔离：非超管的租户工作台不含平台管理租户（仅超管可为平台租户增删成员）。
            membership_statement = (
                select(TenantMembership)
                .join(Tenant, Tenant.id == TenantMembership.tenant_id)
                .where(
                    TenantMembership.user_id == user.id,
                    TenantMembership.status == "active",
                    Tenant.slug != PLATFORM_TENANT_SLUG,
                )
            )
        memberships = db.scalars(membership_statement).all()
        for membership in memberships:
            if platform_admin:
                tenants_payload.append({
                    "tenant_id": str(membership.tenant_id),
                    "codes": sorted(PermissionCatalog.all_ui_codes()),
                    "applications": [],
                })
                continue
            # 全部有效角色（直连绑定 ∪ 活跃组，含应用角色）——不能只用 list_effective_roles(None)，
            # 否则钉住应用的角色会被排除，capabilities 误判为 no_access。
            # 平台角色全局化：平台类角色不再按角色租户过滤。
            effective_roles = list(db.scalars(select(Role).where(
                Role.id.in_(EffectiveRoleResolver.authorized_role_ids_statement(membership.id, membership.tenant_id)),
                Role.status == "active",
                or_(Role.application_id.is_(None), Role.tenant_id == membership.tenant_id),
            )).all())
            # 租户域角色（平台/租户级）授予的节点。
            tenant_codes = ActorVisibility._codes_for_roles(db, [
                role for role in effective_roles if role.application_id is None
            ])
            # 应用域角色按钉住的应用归组。
            application_ids = sorted({role.application_id for role in effective_roles if role.application_id is not None})
            applications_payload: list[dict] = []
            for application_id in application_ids:
                app_roles = [
                    role for role in effective_roles if role.application_id == application_id
                ]
                applications_payload.append({
                    "application_id": str(application_id),
                    "codes": ActorVisibility._codes_for_roles(db, app_roles),
                })
            # 只有确实持有管理节点才收录条目：纯应用成员不应让前端误入租户控制台。
            if tenant_codes or any(entry["codes"] for entry in applications_payload):
                tenants_payload.append({
                    "tenant_id": str(membership.tenant_id),
                    "codes": sorted(tenant_codes),
                    "applications": [
                        entry for entry in applications_payload if entry["codes"]
                    ],
                })
        return {
            "platform_admin": platform_admin,
            "scope": scope,
            "platform_codes": sorted(platform_codes),
            "tenants": tenants_payload,
            "roles": ActorVisibility.list_actor_roles(user, db),
        }

    @staticmethod
    def _codes_for_roles(db: Session, roles: Iterable[Role]) -> set[str]:
        """批量解析一组角色持有的活跃管理面节点并集（capabilities 汇总用）。"""
        role_ids = [role.id for role in roles]
        if not role_ids:
            return set()
        rows = db.execute(
            select(Permission.code)
            .join(RolePermission, RolePermission.permission_id == Permission.id)
            .where(
                RolePermission.role_id.in_(role_ids),
                Permission.status == "active",
                Permission.surface == "management",
            )
        ).all()
        return {row[0] for row in rows}


class AuthVersionService:
    """角色/组变更后的 auth_version 联动：使旧 OIDC 凭证立即失效。"""

    @staticmethod
    def bump_membership_versions(db: Session, membership_ids: Iterable[UUID]) -> int:
        """绑定/解绑/组变更后 bump membership.auth_version，使旧 OIDC 凭证立即失效。"""
        ids = list({membership_id for membership_id in membership_ids if membership_id is not None})
        if not ids:
            return 0
        result = db.execute(
            update(TenantMembership)
            .where(TenantMembership.id.in_(ids))
            .values(auth_version=TenantMembership.auth_version + 1)
        )
        return result.rowcount or 0

    @staticmethod
    def bump_memberships_holding_role(db: Session, role_id: UUID) -> int:
        """角色停用/权限集替换/数据范围替换时，bump 所有持有该角色的活跃成员。

        「持有」含直连 RoleBinding，以及经活跃用户组继承该角色的成员。
        """
        direct_ids = select(RoleBinding.membership_id).where(RoleBinding.role_id == role_id)
        group_ids = (
            select(UserGroupMembership.membership_id)
            .join(UserGroup, UserGroup.id == UserGroupMembership.group_id)
            .join(UserGroupRole, UserGroupRole.group_id == UserGroup.id)
            .where(
                UserGroupRole.role_id == role_id,
                UserGroup.status == "active",
            )
        )
        holder_ids = db.scalars(select(TenantMembership.id).where(
            TenantMembership.status == "active",
            TenantMembership.id.in_(direct_ids.union(group_ids)),
        )).all()
        return AuthVersionService.bump_membership_versions(db, holder_ids)
