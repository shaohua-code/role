"""SDK 统一入口、期限边界和真实 FastAPI 依赖连接测试。"""

from dataclasses import asdict
import json
import time
import unittest
from unittest.mock import patch

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from iam_authorization import IamAuthorizationClient, AuthorizationServiceError
from iam_fastapi_auth import InMemorySessionStore
from iam_oidc import OIDCIdentity, TokenSet
from iam_platform import IAM, IAMSettings
from iam_cli import example_manifest, main


class Response:
    def __init__(self, body): self.body = body
    def __enter__(self): return self
    def __exit__(self, *args): pass
    def read(self): return json.dumps(self.body).encode()


class UnifiedIAMTests(unittest.TestCase):
    def test_shared_authorization_contract_matches_node_sdk(self):
        from pathlib import Path
        cases = json.loads((Path(__file__).parent.parent / "contracts/authorization.json").read_text(encoding="utf-8"))
        client = IamAuthorizationClient("https://iam.test")
        for case in cases:
            with self.subTest(case=case["name"]), patch("iam_authorization.urlopen", return_value=Response(case["response"])):
                if "error" in case:
                    with self.assertRaises(AuthorizationServiceError) as result:
                        client.check("token", "tenant-1", case["code"])
                    self.assertEqual(result.exception.status_code, case["error"])
                else:
                    self.assertEqual(client.check("token", "tenant-1", case["code"]).allowed, case["allowed"])

    def setUp(self):
        self.store = InMemorySessionStore()
        self.iam = IAM(IAMSettings("https://iam.test", "demo", "secret", "http://localhost/callback", "https://iam.test", cookie_secure=False), session_store=self.store)
        self.app = FastAPI()
        self.iam.init_app(self.app)

        @self.app.get("/documents")
        def documents(context=Depends(self.iam.require("demo.document.read"))):
            return {"subject": context.user.subject_id, "scope": context.decision.data_scope}

        self.client = TestClient(self.app)

    def session(self, expiry):
        self.store.put("session:test", asdict(OIDCIdentity("user-1", "tenant-1", {"email": "u@example.test"}, TokenSet("access", expires_at=expiry))), 600)
        self.client.cookies.set("iam_session", "test")

    def test_session_connects_to_permission_without_custom_loader(self):
        self.session(int(time.time()) + 600)
        scope = {"mode": "any_of", "constraints": [{"kind": "owner", "field": "owner_user_id", "tenant_id": "tenant-1", "user_id": "user-1"}]}
        with patch("iam_authorization.urlopen", return_value=Response({"allowed": True, "reason": "matching_role_grant", "data_scope_required": True, "data_scope": scope})):
            result = self.client.get("/documents")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()["subject"], "user-1")

    def test_expired_token_cannot_use_longer_local_session(self):
        self.session(int(time.time()) - 1)
        self.assertEqual(self.client.get("/documents").status_code, 401)

    def test_concurrent_refresh_rotates_only_once(self):
        from concurrent.futures import ThreadPoolExecutor
        from starlette.requests import Request
        self.session(int(time.time()) - 1)
        value = self.store.load("session:test")
        value["tokens"]["refresh_token"] = "refresh"
        value["_session_expires_at"] = time.time() + 3600
        self.store.put("session:test", value, 3600)
        request = Request({"type": "http", "headers": [(b"cookie", b"iam_session=test")]})
        renewed = OIDCIdentity("user-1", "tenant-1", {}, TokenSet("new", "new-refresh", expires_at=int(time.time()) + 600))
        with patch.object(self.iam.oidc, "refresh", return_value=renewed) as refresh:
            with ThreadPoolExecutor(max_workers=5) as pool:
                values = list(pool.map(lambda _: self.iam.sessions.load(request), range(5)))
        self.assertEqual(refresh.call_count, 1)
        self.assertTrue(all(value["tokens"]["access_token"] == "new" for value in values))

    def test_other_subject_scope_is_rejected(self):
        self.session(int(time.time()) + 600)
        scope = {"mode": "any_of", "constraints": [{"kind": "owner", "field": "owner_user_id", "tenant_id": "tenant-1", "user_id": "other"}]}
        with patch("iam_authorization.urlopen", return_value=Response({"allowed": True, "reason": "scope", "data_scope": scope})):
            self.assertEqual(self.client.get("/documents").status_code, 502)

    def test_resources_are_proxied_without_tokens(self):
        self.session(int(time.time()) + 600)
        with patch("iam_authorization.urlopen", return_value=Response([{"code": "demo.docs", "resource_type": "menu", "children": []}])):
            response = self.client.get("/auth/resources")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("access", response.text)

    def test_session_copy_does_not_mutate_stored_tokens(self):
        self.session(int(time.time()) + 600)
        value = self.store.load("session:test")
        value["tokens"]["access_token"] = "changed"
        self.assertEqual(self.store.load("session:test")["tokens"]["access_token"], "access")

    def test_model_and_function_permissions_do_not_require_row_scope(self):
        client = IamAuthorizationClient("https://iam.test")
        for code, reason in (("model.invoke", "model_distribution_grant"), ("menu.roles", "matching_role_grant")):
            with patch("iam_authorization.urlopen", return_value=Response({"allowed": True, "reason": reason})):
                self.assertTrue(client.require("access", "tenant-1", code).allowed)
        with patch("iam_authorization.urlopen", return_value=Response({"allowed": True, "reason": "matching_role_grant", "data_scope_required": False})):
            self.assertTrue(client.require("access", "tenant-1", "demo.menu").allowed)

    def test_batch_rejects_scope_from_other_tenant(self):
        result = {"results": {"demo.read": {"allowed": True, "reason": "grant", "data_scope": {"mode": "any_of", "constraints": [{"kind": "tenant", "tenant_id": "other"}]}}}}
        with patch("iam_authorization.urlopen", return_value=Response(result)):
            with self.assertRaises(AuthorizationServiceError):
                self.iam.client.check_batch("access", "tenant-1", ["demo.read"])

    def test_cli_requires_reviewed_fingerprint_before_sync(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as path:
            file = Path(path) / "iam.json"
            self.assertEqual(main(["init", "--file", str(file)]), 0)
            self.assertEqual(json.loads(file.read_text(encoding="utf-8")), example_manifest())
            self.assertEqual(main(["init", "--file", str(file)]), 1)
            with patch.dict("os.environ", {"IAM_API_URL": "https://iam.test", "IAM_APPLICATION_ID": "app", "IAM_MANAGEMENT_TOKEN": "test"}):
                self.assertEqual(main(["sync", "--file", str(file)]), 1)


if __name__ == "__main__": unittest.main()
