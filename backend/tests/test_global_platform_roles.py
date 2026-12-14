"""平台角色全局化语义的隔离验证（内存 SQLite）。

覆盖 spec「平台角色全局化」的关键行为：
1. 一个全局 tenant.admin 在用户绑定的多个租户上下文中同时生效（一角色多租户）；
2. 应用角色可跨租户任命：L1 绑定租户 Y 成员成功，且按角色所属应用生效；
3. 非超管 create_user / bind_role 触碰平台管理租户 → 422（平台租户隔离防呆）；
4. 非超管 capabilities.tenants 排除平台管理租户（租户工作台不混入平台租户）。
"""

import unittest
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from starlette.requests import Request

from app.api.v1.admin.access_control import (
    bind_role,
    grant_permission,
    list_role_holders,
    replace_user_role_bindings,
    unbind_role,
)
from app.api.v1.admin.users import create_user, get_user_profile, list_users
from app.db.base import Base
from app.models.application import Application
from app.models.authorization import Permission, Role, RoleBinding, RolePermission
from app.models.identity import Tenant, TenantMembership, User
from app.schemas.access_control import MembershipRoleBindingsUpdate, RoleBindingCreate
from app.schemas.auth import AdminUserCreate
from app.services.admin_authorization import AdminAccessGuard
from app.services.effective_roles import EffectiveRoleResolver
from app.services.rbac_guards import ActorVisibility
from app.services.rbac_guards import PermissionEnforcer
from app.services.role_provisioning import (
    L2_GRANT_NODE_CODES,
    L3_GRANT_NODE_CODES,
    RoleProvisioning,
)
from tests.greenfield_fixture import (
    ensure_platform_tenant,
    make_platform_admin_binding,
)


class GlobalPlatformRoleTests(unittest.TestCase):
    """每个用例在内存 SQLite 中运行，不改动开发库。"""

    def setUp(self) -> None:
        self.engine = create_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        # 平台角色全局宿主：slug=platform 的平台管理租户必须先就位。
        self.platform_tenant = ensure_platform_tenant(self.db)
        self.tenant_x = Tenant(name="租户X", slug=f"x-{uuid4().hex[:10]}")
        self.tenant_y = Tenant(name="租户Y", slug=f"y-{uuid4().hex[:10]}")
        self.db.add_all([self.tenant_x, self.tenant_y])
        self.db.flush()
        # 管理面节点目录：供全局 L3 模板 / L2 模板挂码（模板供给要求目录码存在）。
        for code in sorted(set(L3_GRANT_NODE_CODES) | set(L2_GRANT_NODE_CODES)):
            self.db.add(Permission(
                code=code, catalog_namespace="platform",
                resource_type=code.split(".", 1)[0], scope=code.rsplit(".", 1)[-1],
                surface="management", requires_data_scope=False,
                kind="menu" if code.startswith("menu.") else "button",
            ))
        self.db.flush()
        # 全局唯一 tenant.admin：tenant_id 参数已废弃，一律宿主平台管理租户。
        self.l3_role = RoleProvisioning.provision_tenant_admin_role(self.db)
        self.db.commit()
        self.request = Request({
            "type": "http", "method": "POST", "path": "/api/v1",
            "headers": [], "query_string": b"", "scheme": "http",
            "server": ("testserver", 80), "client": ("127.0.0.1", 43100),
        })

    def tearDown(self) -> None:
        self.db.close()
        Base.metadata.drop_all(self.engine)
        self.engine.dispose()

    # ── 夹具辅助 ────────────────────────────────────────────────────────────

    def _user(self, prefix: str) -> User:
        user = User(
            email=f"{prefix}-{uuid4().hex[:8]}@example.com",
            password_hash="test-only",
            display_name=prefix,
        )
        self.db.add(user)
        self.db.flush()
        return user

    def _membership(self, user: User, tenant: Tenant) -> TenantMembership:
        membership = TenantMembership(
            user_id=user.id, tenant_id=tenant.id, status="active",
        )
        self.db.add(membership)
        self.db.flush()
        return membership

    def _application(self, tenant: Tenant, namespace: str) -> Application:
        application = Application(
            tenant_id=tenant.id, client_id=f"app-{uuid4().hex[:8]}",
            name=f"应用-{namespace}", permission_namespace=namespace,
            redirect_uris=["https://example.com/cb"], status="active",
        )
        self.db.add(application)
        self.db.flush()
        return application

    # ── 一角色多租户生效 ────────────────────────────────────────────────────

    def test_global_role_effective_in_every_bound_tenant(self) -> None:
        """用户绑租户 X、Y + 全局 tenant.admin → 在 X/Y 上下文均命中同一角色。

        绑定表达「用户在租户 Y 的成员身份上持角色 R」：同一全局角色分别绑定到
        两个成员身份即可，两个上下文命中的是同一行角色（不再需要每租户副本）。
        """
        user = self._user("multi")
        membership_x = self._membership(user, self.tenant_x)
        membership_y = self._membership(user, self.tenant_y)
        self.db.add_all([
            RoleBinding(membership_id=membership_x.id, role_id=self.l3_role.id),
            RoleBinding(membership_id=membership_y.id, role_id=self.l3_role.id),
        ])
        self.db.commit()
        for membership, tenant in (
            (membership_x, self.tenant_x), (membership_y, self.tenant_y),
        ):
            # 有效角色：两个租户上下文都命中全局 tenant.admin（不再按角色租户过滤）。
            roles = EffectiveRoleResolver.list_effective_roles(
                self.db, membership_id=membership.id, tenant_id=tenant.id,
            )
            self.assertIn(self.l3_role.id, {role.id for role in roles})
            # OIDC 授权口径：authorized_role_ids_statement 同样跨租户命中。
            authorized = set(self.db.scalars(
                EffectiveRoleResolver.authorized_role_ids_statement(membership.id, tenant.id),
            ).all())
            self.assertIn(self.l3_role.id, authorized)
        # 应用上下文同样生效：平台类角色在 (tenant, application) 维度全局命中。
        application = self._application(self.tenant_x, "appx")
        roles = EffectiveRoleResolver.list_effective_roles(
            self.db, membership_id=membership_x.id, tenant_id=self.tenant_x.id,
            application_id=application.id,
        )
        self.assertIn(self.l3_role.id, {role.id for role in roles})

    # ── 应用角色跨租户任命 ──────────────────────────────────────────────────

    def test_application_role_cross_tenant_binding_allowed(self) -> None:
        """跨租户任命：钉在租户 X 应用的应用角色可由 L1 绑定到租户 Y 成员。

        生效语义：应用角色按其所属应用生效（application_id 精确匹配）——
        在租户 Y 成员身份的应用上下文中命中该角色；非应用上下文不出现，
        也不会泄漏到角色所属应用之外。
        """
        application = self._application(self.tenant_x, "appx")
        app_role = RoleProvisioning.provision_application_admin_role(
            self.db, self.tenant_x.id, application.id,
        )
        target = self._user("target")
        membership_y = self._membership(target, self.tenant_y)
        actor = self._user("l1")
        make_platform_admin_binding(self.db, actor)
        self.db.commit()
        body = RoleBindingCreate(
            tenant_id=self.tenant_y.id, user_id=target.id, role_id=app_role.id,
        )
        # 跨租户任命：不再 422，绑定直接成功。
        bind_role(body, self.request, actor=actor, db=self.db)
        self.db.commit()
        # 绑定落库：租户 Y 成员身份上存在该应用角色的直连绑定。
        binding_exists = self.db.scalar(select(RoleBinding.id).where(
            RoleBinding.membership_id == membership_y.id,
            RoleBinding.role_id == app_role.id,
        ))
        self.assertIsNotNone(binding_exists)
        # 应用上下文生效：租户 Y 成员在该应用上下文命中该应用角色（含自动补齐的 L4）。
        app_roles = EffectiveRoleResolver.list_effective_roles(
            self.db, membership_id=membership_y.id, tenant_id=self.tenant_y.id,
            application_id=application.id,
        )
        self.assertIn(app_role.id, {role.id for role in app_roles})
        # 非应用上下文不出现：租户级上下文（application_id=None）不含应用角色。
        tenant_roles = EffectiveRoleResolver.list_effective_roles(
            self.db, membership_id=membership_y.id, tenant_id=self.tenant_y.id,
        )
        self.assertNotIn(app_role.id, {role.id for role in tenant_roles})

    # ── 平台租户隔离防呆 ───────────────────────────────────────────────────

    def _l3_operator_with_platform_membership(self) -> User:
        """非超管 L3：持有全局 tenant.admin，同时在平台租户与业务租户有成员身份。

        平台租户成员身份使其通过 ensure_tenant_in_actor_scope 的范围校验，
        从而能触达「非超管 + 平台租户」的 422 防呆分支（而非 403 范围不足）。
        """
        operator = self._user("l3")
        membership_x = self._membership(operator, self.tenant_x)
        self._membership(operator, self.platform_tenant)
        self.db.add(RoleBinding(membership_id=membership_x.id, role_id=self.l3_role.id))
        self.db.flush()
        return operator

    def test_non_superadmin_create_user_into_platform_tenant_rejected(self) -> None:
        """非超管 create_user 把成员落进平台管理租户 → 422。"""
        operator = self._l3_operator_with_platform_membership()
        body = AdminUserCreate(
            tenant_ids=[self.platform_tenant.id],
            email=f"newbie-{uuid4().hex[:8]}@example.com",
            display_name="新人",
            initial_password="Passw0rd!12345",
        )
        with self.assertRaises(HTTPException) as ctx:
            create_user(body, self.request, actor=operator, db=self.db)
        self.assertEqual(ctx.exception.status_code, 422)
        self.assertIn("平台管理租户为系统保留租户", str(ctx.exception.detail))

    def test_create_user_with_application_and_initial_app_role_binds_member_once(self) -> None:
        """同时选应用与应用初始角色时，只写一次 app.member 绑定。"""
        application = self._application(self.tenant_x, "appx")
        member_role = RoleProvisioning.provision_application_member_role(
            self.db, self.tenant_x.id, application.id,
        )
        app_role = Role(
            tenant_id=self.tenant_x.id, application_id=application.id,
            key="app.reader", name="应用读者", status="active", scope="app",
        )
        actor = self._user("l1")
        make_platform_admin_binding(self.db, actor)
        self.db.add(app_role)
        self.db.commit()
        body = AdminUserCreate(
            tenant_ids=[self.tenant_x.id], application_ids=[application.id],
            role_id=app_role.id, email=f"newbie-{uuid4().hex[:8]}@example.com",
            display_name="新人", initial_password="Passw0rd!12345",
        )
        result = create_user(body, self.request, actor=actor, db=self.db)
        membership_id = self.db.scalar(select(TenantMembership.id).where(
            TenantMembership.user_id == UUID(result["id"]),
            TenantMembership.tenant_id == self.tenant_x.id,
        ))
        bound_ids = self.db.scalars(select(RoleBinding.role_id).where(
            RoleBinding.membership_id == membership_id,
        )).all()
        self.assertCountEqual(bound_ids, [member_role.id, app_role.id])

    def test_non_superadmin_bind_role_to_platform_tenant_member_rejected(self) -> None:
        """非超管 bind_role 向平台管理租户成员绑定角色 → 422。"""
        operator = self._l3_operator_with_platform_membership()
        target = self._user("platform-member")
        self._membership(target, self.platform_tenant)
        custom_role = Role(
            tenant_id=self.platform_tenant.id, application_id=None, kind="tenant",
            key="custom.platform.ops", name="平台自定义", status="active",
        )
        self.db.add(custom_role)
        self.db.commit()
        body = RoleBindingCreate(
            tenant_id=self.platform_tenant.id, user_id=target.id, role_id=custom_role.id,
        )
        with self.assertRaises(HTTPException) as ctx:
            bind_role(body, self.request, actor=operator, db=self.db)
        self.assertEqual(ctx.exception.status_code, 422)
        self.assertIn("平台管理租户为系统保留租户", str(ctx.exception.detail))

    # ── capabilities 平台租户隔离 ───────────────────────────────────────────

    def test_capabilities_exclude_platform_tenant_for_non_superadmin(self) -> None:
        """非超管 L3 的 capabilities.tenants 不含平台管理租户（业务租户正常收录）。"""
        operator = self._l3_operator_with_platform_membership()
        self.db.commit()
        payload = ActorVisibility.list_management_capabilities(operator, self.db)
        self.assertFalse(payload["platform_admin"])
        self.assertEqual(payload["scope"], "tenant")
        tenant_ids = {entry["tenant_id"] for entry in payload["tenants"]}
        self.assertNotIn(str(self.platform_tenant.id), tenant_ids)
        self.assertIn(str(self.tenant_x.id), tenant_ids)


    # ── 跨租户收口与解绑天花板（安全修复回归）────────────────────────────────

    def _l3_of_tenant_x_plain_member_of_y(self) -> User:
        """租户 X 的租户管理员，同时在租户 Y 只有普通成员身份（Y 内无任何角色）。"""
        actor = self._user("l3-x")
        membership_x = self._membership(actor, self.tenant_x)
        self._membership(actor, self.tenant_y)
        self.db.add(RoleBinding(membership_id=membership_x.id, role_id=self.l3_role.id))
        self.db.commit()
        return actor

    def test_tenant_admin_scope_does_not_cross_tenants(self) -> None:
        """租户 X 的管理员在 Y 只是普通成员：范围按目标租户内计算，对 Y 一律无管理权。"""
        actor = self._l3_of_tenant_x_plain_member_of_y()
        app_x = self._application(self.tenant_x, "appx")
        app_y = self._application(self.tenant_y, "appy")
        # 应用管理：X 内可读写，Y 内读写与创建入口全部拒绝。
        self.assertTrue(AdminAccessGuard.has_application_admin_access(
            actor, self.tenant_x.id, self.db, manage=True, application_id=app_x.id))
        self.assertFalse(AdminAccessGuard.has_application_admin_access(
            actor, self.tenant_y.id, self.db, manage=True, application_id=app_y.id))
        self.assertFalse(AdminAccessGuard.has_application_admin_access(
            actor, self.tenant_y.id, self.db, application_id=app_y.id))
        self.assertFalse(AdminAccessGuard.has_application_admin_access(
            actor, self.tenant_y.id, self.db, manage=True))
        # 建人：Y 内 403 且不落库；X 内成功。
        body = AdminUserCreate(tenant_ids=[self.tenant_y.id], email=f"y-{uuid4().hex[:8]}@example.com",
                               display_name="Y 新人", initial_password="Passw0rd!12345")
        with self.assertRaises(HTTPException) as denied:
            create_user(body, self.request, actor=actor, db=self.db)
        self.assertEqual(denied.exception.status_code, 403)
        self.db.rollback()
        self.assertIsNone(self.db.scalar(select(User).where(User.email == body.email)))
        created = create_user(AdminUserCreate(
            tenant_ids=[self.tenant_x.id], email=f"x-{uuid4().hex[:8]}@example.com",
            display_name="X 新人", initial_password="Passw0rd!12345"), self.request, actor=actor, db=self.db)
        self.assertTrue(created["id"])
        # 用户目录与档案：只出「持 menu.users 的租户」内用户，Y 独有用户不可见（404）。
        y_only = self._user("y-only")
        self._membership(y_only, self.tenant_y)
        self.db.commit()
        emails = {row["email"] for row in list_users(limit=20, offset=0, actor=actor, db=self.db)["items"]}
        self.assertIn(actor.email, emails)
        self.assertNotIn(y_only.email, emails)
        with self.assertRaises(HTTPException) as hidden:
            get_user_profile(y_only.id, actor=actor, db=self.db)
        self.assertEqual(hidden.exception.status_code, 404)

    def _app_admin_of_tenant_x(self) -> tuple[User, Application]:
        """租户 X 应用的管理员（L2 模板），返回该用户与其管理应用管理员模板角色。"""
        application = self._application(self.tenant_x, "appx")
        admin_role, _ = RoleProvisioning.provision_application_platform_roles(
            self.db, self.tenant_x.id, application.id)
        actor = self._user("l2")
        membership = self._membership(actor, self.tenant_x)
        self.db.add(RoleBinding(membership_id=membership.id, role_id=admin_role.id))
        self.db.commit()
        return actor, application

    def test_app_admin_cannot_grant_management_node_to_application_role(self) -> None:
        """应用管理员不能经平台单条挂权接口给本应用角色挂管理节点（提权链收口）。"""
        actor, application = self._app_admin_of_tenant_x()
        custom = Role(tenant_id=self.tenant_x.id, application_id=application.id, key="app.reader",
                      name="应用读者", status="active", scope="app")
        self.db.add(custom)
        self.db.commit()
        node = self.db.scalar(select(Permission).where(Permission.code == "button.users.manage"))
        with self.assertRaises(HTTPException) as rejected:
            grant_permission(custom.id, node.id, self.request, None, actor=actor, db=self.db)
        self.assertEqual(rejected.exception.status_code, 422)
        self.db.rollback()
        self.assertIsNone(self.db.scalar(select(RolePermission).where(
            RolePermission.role_id == custom.id, RolePermission.permission_id == node.id)))

    def test_app_admin_cannot_write_other_tenant_application_role(self) -> None:
        actor, _ = self._app_admin_of_tenant_x()
        self._membership(actor, self.tenant_y)
        other_app = self._application(self.tenant_y, "othery")
        target = Role(tenant_id=self.tenant_y.id, application_id=other_app.id,
                      key="other.reader", name="Other reader", status="active", scope="app")
        permission = Permission(code="othery.read", catalog_namespace="othery",
                                resource_type="document", scope="read", surface="business")
        self.db.add_all([target, permission])
        self.db.commit()
        with self.assertRaises(HTTPException) as denied:
            grant_permission(target.id, permission.id, self.request, None, actor=actor, db=self.db)
        self.assertEqual(denied.exception.status_code, 403)
        self.db.rollback()
        self.assertIsNone(self.db.scalar(select(RolePermission.id).where(
            RolePermission.role_id == target.id, RolePermission.permission_id == permission.id)))

    def test_user_directory_pages_after_visibility_and_search(self) -> None:
        actor = self._l3_of_tenant_x_plain_member_of_y()
        # More than the former 500-row cap, with another tenant interleaved.
        for number in range(505):
            user = self._user(f"visible-{number:03d}")
            self._membership(user, self.tenant_x)
        hidden = self._user("hidden-directory")
        self._membership(hidden, self.tenant_y)
        self.db.commit()
        first = list_users(limit=100, offset=0, actor=actor, db=self.db)
        last = list_users(limit=100, offset=500, actor=actor, db=self.db)
        self.assertEqual(first["total"], 506)
        self.assertEqual(len(first["items"]), 100)
        self.assertEqual(len(last["items"]), 6)
        self.assertNotIn(hidden.email, {item["email"] for item in first["items"] + last["items"]})
        found = list_users(q="visible-000", limit=20, offset=0, actor=actor, db=self.db)
        self.assertEqual(found["total"], 1)
        self.assertTrue(found["items"][0]["email"].startswith("visible-000-"))
        self.assertEqual(list_users(q="hidden-directory", limit=20, offset=0,
                                    actor=actor, db=self.db)["total"], 0)

    def test_global_role_holder_list_respects_actor_tenant_boundary(self) -> None:
        actor = self._l3_of_tenant_x_plain_member_of_y()
        other = self._user("other-tenant-admin")
        membership = self._membership(other, self.tenant_y)
        self.db.add(RoleBinding(membership_id=membership.id, role_id=self.l3_role.id))
        self.db.commit()
        holders = list_role_holders(self.l3_role.id, actor=actor, db=self.db)
        self.assertEqual({item["email"] for item in holders["items"]}, {actor.email})

    def test_instance_management_grant_does_not_count_as_general(self) -> None:
        actor = self._user("instance")
        membership = self._membership(actor, self.tenant_x)
        role = Role(tenant_id=self.tenant_x.id, key="instance-manager", name="Instance manager",
                    status="active", scope="app")
        permission = self.db.scalar(select(Permission).where(Permission.code == "button.roles.manage"))
        self.db.add(role)
        self.db.flush()
        self.db.add_all([
            RoleBinding(membership_id=membership.id, role_id=role.id),
            RolePermission(role_id=role.id, permission_id=permission.id, resource_id="only-this"),
        ])
        self.db.commit()
        self.assertTrue(PermissionEnforcer.user_has_management_code(
            actor, self.db, permission.code, tenant_id=self.tenant_x.id, resource_id="only-this"))
        self.assertFalse(PermissionEnforcer.user_has_management_code(
            actor, self.db, permission.code, tenant_id=self.tenant_x.id))
        self.assertFalse(PermissionEnforcer.user_has_management_code(
            actor, self.db, permission.code, tenant_id=self.tenant_x.id, resource_id="other"))

    def test_app_admin_cannot_unbind_or_clear_tenant_admin_roles(self) -> None:
        """解绑/替换与任命对称：应用管理员不能摘掉或清空同租户管理员的角色。"""
        actor, _ = self._app_admin_of_tenant_x()
        admin = self._user("admin-x")
        admin_membership = self._membership(admin, self.tenant_x)
        self.db.add(RoleBinding(membership_id=admin_membership.id, role_id=self.l3_role.id))
        self.db.commit()
        with self.assertRaises(HTTPException) as unbind_denied:
            unbind_role(RoleBindingCreate(user_id=admin.id, tenant_id=self.tenant_x.id, role_id=self.l3_role.id),
                        self.request, actor=actor, db=self.db)
        self.assertEqual(unbind_denied.exception.status_code, 403)
        # 空列表替换 = 清空全部绑定，同样被天花板拦下。
        with self.assertRaises(HTTPException) as clear_denied:
            replace_user_role_bindings(admin.id, MembershipRoleBindingsUpdate(
                tenant_id=self.tenant_x.id, role_ids=[]), self.request, actor=actor, db=self.db)
        self.assertEqual(clear_denied.exception.status_code, 403)
        self.db.rollback()
        self.assertIsNotNone(self.db.scalar(select(RoleBinding).where(
            RoleBinding.membership_id == admin_membership.id, RoleBinding.role_id == self.l3_role.id)))


    # ── 成员关系直加 / 删除与用户详情按租户过滤 ──────────────────────────────

    def test_membership_add_and_remove_endpoints(self) -> None:
        """成员关系直加 / 恢复 / 删除接口（产品需求 §11-13）；逐租户判权，失败整体不落库。"""
        from app.api.v1.admin.organizations import add_user_memberships, remove_user_membership
        from app.schemas.organizations import MembershipJoinUpdate
        actor = self._l3_of_tenant_x_plain_member_of_y()
        member = self._user("member")
        departed = self._membership(member, self.tenant_x)
        departed.status = "departed"
        self.db.commit()
        # 同时申请 X 与 Y：actor 在 Y 无管理权 → 403，且 X 上的恢复也不落库。
        with self.assertRaises(HTTPException) as denied:
            add_user_memberships(member.id, MembershipJoinUpdate(tenant_ids=[self.tenant_x.id, self.tenant_y.id]),
                                 self.request, actor=actor, db=self.db)
        self.assertEqual(denied.exception.status_code, 403)
        self.db.rollback()
        self.db.refresh(departed)
        self.assertEqual(departed.status, "departed")
        # 只加 X：离职关系直接恢复为在职并提升成员版本，旧应用凭证不复活。
        previous_version = departed.auth_version
        result = add_user_memberships(member.id, MembershipJoinUpdate(tenant_ids=[self.tenant_x.id]),
                                      self.request, actor=actor, db=self.db)
        self.assertEqual(result["restored_tenant_ids"], [str(self.tenant_x.id)])
        self.db.refresh(departed)
        self.assertEqual(departed.status, "active")
        self.assertGreaterEqual(departed.auth_version, (previous_version or 1) + 1)
        # 删除：不能删自己的成员关系；删除他人后成员记录消失，可再次直加。
        with self.assertRaises(HTTPException) as self_delete:
            remove_user_membership(actor.id, self.tenant_x.id, self.request, actor=actor, db=self.db)
        self.assertEqual(self_delete.exception.status_code, 400)
        self.assertIsNone(remove_user_membership(member.id, self.tenant_x.id, self.request, actor=actor, db=self.db))
        self.assertIsNone(self.db.scalar(select(TenantMembership).where(TenantMembership.user_id == member.id)))
        created = add_user_memberships(member.id, MembershipJoinUpdate(tenant_ids=[self.tenant_x.id]),
                                       self.request, actor=actor, db=self.db)
        self.assertEqual(created["added_tenant_ids"], [str(self.tenant_x.id)])

    def test_user_profile_only_exposes_tenants_where_actor_holds_code(self) -> None:
        """用户详情按租户过滤：目标用户在其他租户的成员关系与角色不出档案。"""
        actor = self._l3_of_tenant_x_plain_member_of_y()
        target = self._user("target")
        membership_x = self._membership(target, self.tenant_x)
        membership_y = self._membership(target, self.tenant_y)
        # X 上无角色；Y 上持一个应用角色（非平台类，不触发层级保护）。
        app_y = self._application(self.tenant_y, "appy")
        role_y = Role(tenant_id=self.tenant_y.id, application_id=app_y.id, key="appy.reader",
                      name="Y 应用读者", status="active", scope="app")
        self.db.add(role_y)
        self.db.flush()
        self.db.add(RoleBinding(membership_id=membership_y.id, role_id=role_y.id))
        self.db.commit()
        profile = get_user_profile(target.id, actor=actor, db=self.db)
        self.assertEqual({item["tenant_id"] for item in profile["memberships"]}, {str(self.tenant_x.id)})
        self.assertEqual(profile["role_bindings"], [])
        self.assertTrue(membership_x.id and membership_y.id)


if __name__ == "__main__":
    unittest.main()
