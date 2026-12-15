"""在隔离 SQLite 内验证应用声明、授权与业务判权的完整调用链。"""

import unittest
from uuid import uuid4

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import create_engine, select, delete
from sqlalchemy.orm import Session

from app.db.base import Base
from app.models.application import Application
from app.models.application_resource import ApplicationResource
from app.models.authorization import Permission, Role, RoleBinding, RolePermission
from app.models.identity import Tenant, TenantMembership, User
from app.schemas.access_control import AuthorizationCheck
from app.schemas.application_integration import ApplicationManifest
from app.services.application_integration import ApplicationIntegration
from app.services.authorization import AuthorizationEvaluator
from app.services.permission_namespace import default_namespace_from_client_id, validate_new_application_namespace
from tests.greenfield_fixture import make_platform_admin_binding, make_tenant_role_binding


def manifest(**changes):
    data = {
        "permissions": [{"code": "demo.document.read", "resource_type": "document", "scope": "read"}],
        "resources": [
            {"code": "demo.documents", "name": "文档", "path": "/documents", "permission_code": "demo.document.read"},
            {"code": "demo.read", "name": "查看", "resource_type": "button", "parent_code": "demo.documents"},
        ],
        "role_templates": [{"key": "reader", "name": "阅读者", "grants": [{"permission": "demo.document.read", "data_scope": "self"}], "resources": ["demo.read"]}],
    }
    return ApplicationManifest.model_validate(data | changes)


class ApplicationIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        self.tenant = Tenant(slug=uuid4().hex, name="T")
        self.actor = User(email=uuid4().hex + "@example.test", password_hash="test", display_name="Test")
        self.db.add_all([self.tenant, self.actor])
        self.db.flush()
        make_platform_admin_binding(self.db, self.actor)
        self.app = Application(tenant_id=self.tenant.id, name="Demo", client_id="demo", permission_namespace="demo", redirect_uris=["http://localhost/callback"])
        self.db.add(self.app)
        self.db.commit()

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def apply(self, value=None):
        value = value or manifest()
        plan = ApplicationIntegration.plan(self.db, self.app, value)
        result = ApplicationIntegration.apply(self.db, self.actor, self.app, value, plan["fingerprint"])
        self.db.commit()
        return result

    def test_plan_does_not_write(self):
        plan = ApplicationIntegration.plan(self.db, self.app, manifest())
        self.assertTrue(plan["can_apply"])
        self.assertEqual(len(plan["changes"]), 4)
        self.assertFalse(self.db.scalar(select(Permission.id).where(Permission.code == "demo.document.read")))

    def test_apply_creates_complete_configuration_and_grants_ancestors(self):
        self.apply()
        role = self.db.scalar(select(Role).where(Role.application_id == self.app.id))
        from app.models.application_resource import RoleApplicationResource
        resources = self.db.scalars(select(RoleApplicationResource).where(RoleApplicationResource.role_id == role.id)).all()
        self.assertEqual(len(resources), 2)
        self.assertEqual(len(self.db.scalars(select(Permission).where(Permission.catalog_namespace == "demo")).all()), 6)
        checks = ApplicationIntegration.configuration(self.db, self.app, "https://iam.test")["checks"]
        self.assertTrue(all(c["passed"] for c in checks if c["key"] != "member"))
        self.assertFalse(next(c["passed"] for c in checks if c["key"] == "member"))

    def test_synchronized_role_really_authorizes_self_and_rejects_cross_application(self):
        self.apply()
        role = self.db.scalar(select(Role).where(Role.application_id == self.app.id))
        member = TenantMembership(user_id=self.actor.id, tenant_id=self.tenant.id)
        self.db.add(member)
        self.db.flush()
        self.db.add(RoleBinding(membership_id=member.id, role_id=role.id))
        self.db.flush()
        self.actor._oidc_application_id = self.app.id
        self.actor._oidc_tenant_id = self.tenant.id
        request = AuthorizationCheck(tenant_id=self.tenant.id, application_id=self.app.id, permission_code="demo.document.read")
        decision = AuthorizationEvaluator.evaluate_access(request, self.actor, self.db)["decision"]
        self.assertTrue(decision["allowed"])
        self.assertTrue(decision["data_scope_required"])
        self.assertEqual(decision["data_scope"]["constraints"][0]["user_id"], str(self.actor.id))
        request.application_id = uuid4()
        denied = AuthorizationEvaluator.evaluate_access(request, self.actor, self.db)["decision"]
        self.assertFalse(denied["allowed"])
        self.assertEqual(denied["reason"], "token_application_mismatch")

    def test_repeated_sync_preserves_manually_removed_grants(self):
        self.apply()
        self.db.execute(delete(RolePermission))
        self.db.commit()
        self.apply()
        self.assertIsNone(self.db.scalar(select(RolePermission)))

    def test_stale_preview_rejected_before_writes(self):
        data = manifest()
        plan = ApplicationIntegration.plan(self.db, self.app, data)
        self.app.status = "disabled"
        self.db.flush()
        with self.assertRaises(HTTPException) as result:
            ApplicationIntegration.apply(self.db, self.actor, self.app, data, plan["fingerprint"])
        self.assertEqual(result.exception.status_code, 409)
        self.assertIsNone(self.db.scalar(select(Permission)))

    def test_disabled_permission_conflicts_and_is_never_reenabled(self):
        self.apply()
        permission = self.db.scalar(select(Permission).where(Permission.code == "demo.document.read"))
        permission.status = "disabled"
        self.db.flush()
        plan = ApplicationIntegration.plan(self.db, self.app, manifest())
        self.assertFalse(plan["can_apply"])
        self.assertTrue(plan["conflicts"])

    def test_namespace_escape_rejected(self):
        data = manifest(permissions=[{"code": "other.document.read", "resource_type": "document", "scope": "read"}], resources=[], role_templates=[])
        with self.assertRaises(HTTPException) as result:
            ApplicationIntegration.plan(self.db, self.app, data)
        self.assertEqual(result.exception.status_code, 422)

    def test_unrelated_actor_cannot_discover_application(self):
        user = User(email=uuid4().hex + "@example.test", password_hash="test", display_name="Test")
        self.db.add(user)
        self.db.flush()
        with self.assertRaises(HTTPException) as result:
            ApplicationIntegration.load(self.db, user, self.app.id)
        self.assertEqual(result.exception.status_code, 404)

    def test_application_admin_cannot_use_manifest_to_write_data_scope(self):
        from app.services.permission_kinds import PermissionCatalog
        PermissionCatalog.seed_ui_permissions(self.db)
        user = User(email=uuid4().hex + "@example.test", password_hash="test", display_name="App admin")
        self.db.add(user)
        self.db.flush()
        permissions = self.db.scalars(select(Permission.id).where(Permission.code.in_(["button.roles.manage", "button.org.manage"]))).all()
        make_tenant_role_binding(self.db, tenant_id=self.tenant.id, actor=user, application_id=self.app.id,
                                 role_key="app.admin", permission_ids=list(permissions))
        data = manifest()
        with self.assertRaises(HTTPException) as result:
            ApplicationIntegration.plan(self.db, self.app, data, actor=user)
        self.assertEqual(result.exception.status_code, 403)
        plan = ApplicationIntegration.plan(self.db, self.app, data)
        with self.assertRaises(HTTPException):
            ApplicationIntegration.apply(self.db, user, self.app, data, plan["fingerprint"])
        self.assertIsNone(self.db.scalar(select(Permission.id).where(Permission.code == "demo.document.read")))

    def test_tenant_admin_with_required_nodes_can_create_scoped_template(self):
        from app.services.permission_kinds import PermissionCatalog
        PermissionCatalog.seed_ui_permissions(self.db)
        user = User(email=uuid4().hex + "@example.test", password_hash="test", display_name="Tenant admin")
        self.db.add(user)
        self.db.flush()
        permissions = self.db.scalars(select(Permission.id).where(Permission.code.in_(["button.roles.manage", "button.org.manage"]))).all()
        make_tenant_role_binding(self.db, tenant_id=self.tenant.id, actor=user, role_key="tenant.admin", permission_ids=list(permissions))
        data = manifest()
        plan = ApplicationIntegration.plan(self.db, self.app, data, actor=user)
        ApplicationIntegration.apply(self.db, user, self.app, data, plan["fingerprint"])
        self.assertIsNotNone(self.db.scalar(select(Role).where(Role.key == "reader")))

    def test_rollback_removes_all_configuration(self):
        data = manifest()
        plan = ApplicationIntegration.plan(self.db, self.app, data)
        ApplicationIntegration.apply(self.db, self.actor, self.app, data, plan["fingerprint"])
        self.db.rollback()
        self.assertIsNone(self.db.scalar(select(Permission)))
        self.assertIsNone(self.db.scalar(select(ApplicationResource)))

    def test_new_namespace_validation_and_old_directory_preserved(self):
        self.assertEqual(default_namespace_from_client_id("app-web"), "app_web")
        self.assertEqual(default_namespace_from_client_id("app"), "app_app")
        for value in ("app", "platform", "demo", "a.b"):
            with self.subTest(value=value), self.assertRaises(HTTPException):
                validate_new_application_namespace(self.db, value)
        self.assertEqual(self.app.permission_namespace, "demo")

    def test_tree_cycles_and_reserved_roles_rejected(self):
        invalid = [
            {"resources": [{"code": "demo.a", "name": "A", "parent_code": "demo.a"}], "role_templates": []},
            {"resources": [{"code": "demo.b", "name": "B", "resource_type": "button"}], "role_templates": []},
            {"role_templates": [{"key": "app.admin", "name": "Admin"}]},
            {"role_templates": [{"key": "reader", "name": "Reader", "grants": [{"permission": "other.read"}]}]},
        ]
        for value in invalid:
            with self.subTest(value=value), self.assertRaises(ValidationError):
                manifest(**value)

    def test_unconfigured_issuer_does_not_crash_readiness(self):
        configuration = ApplicationIntegration.configuration(self.db, self.app, None)
        self.assertIsNone(configuration["issuer"])
        self.assertFalse(configuration["runtime_verified"])


if __name__ == "__main__":
    unittest.main()
