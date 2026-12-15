"""验证范围条件真实约束数据库查询，包含跨租户同主体。"""

import unittest
from sqlalchemy import Column, MetaData, String, Table, create_engine, select
from iam_authorization import AuthorizationDecision, AuthorizationServiceError
from iam_sqlalchemy import apply_data_scope


class SqlAlchemyScopeTests(unittest.TestCase):
    def test_owner_scope_filters_real_rows_and_denies_missing_scope(self):
        engine = create_engine("sqlite://")
        metadata = MetaData()
        documents = Table("documents", metadata, Column("id", String), Column("tenant_id", String), Column("owner_user_id", String))
        metadata.create_all(engine)
        with engine.begin() as db:
            db.execute(documents.insert(), [
                {"id": "own", "tenant_id": "t", "owner_user_id": "u"},
                {"id": "other", "tenant_id": "t", "owner_user_id": "other"},
                {"id": "cross", "tenant_id": "other", "owner_user_id": "u"},
            ])
            decision = AuthorizationDecision(True, "scope", {"mode": "any_of", "constraints": [{"kind": "owner", "field": "owner_user_id", "tenant_id": "t", "user_id": "u"}]})
            query = apply_data_scope(select(documents.c.id), decision, tenant_id="t", subject_id="u", columns={"tenant_id": "tenant_id", "owner_user_id": "owner_user_id"})
            self.assertEqual(db.scalars(query).all(), ["own"])
            with self.assertRaises(AuthorizationServiceError) as denied:
                apply_data_scope(select(documents), AuthorizationDecision(False, "denied", decision.data_scope), tenant_id="t", subject_id="u", columns={"tenant_id": "tenant_id"})
            self.assertEqual(denied.exception.status_code, 403)
            with self.assertRaises(AuthorizationServiceError):
                apply_data_scope(select(documents), AuthorizationDecision(True, "grant"), tenant_id="t", subject_id="u", columns={"tenant_id": "tenant_id"})
        engine.dispose()
