"""FastAPI 应用统一入口，连接服务端登录会话、身份和业务判权。"""

import os
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from iam_authorization import AuthorizationServiceError, IamAuthorizationClient
from iam_fastapi import IAMFastAPI, IAMUserContext
from iam_fastapi_auth import OidcRouteOptions, SessionStore, mount_oidc_auth
from iam_oidc import IamOIDCClient


@dataclass(frozen=True)
class IAMSettings:
    issuer: str
    client_id: str
    client_secret: str = field(repr=False)
    redirect_uri: str
    api_url: str
    application_id: str | None = None
    cookie_secure: bool = True

    @classmethod
    def from_env(cls):
        required = (
            "IAM_ISSUER",
            "IAM_CLIENT_ID",
            "IAM_CLIENT_SECRET",
            "IAM_REDIRECT_URI",
        )
        if any(not os.environ.get(key) for key in required):
            raise ValueError("Required IAM settings are missing")
        return cls(
            issuer=os.environ["IAM_ISSUER"],
            client_id=os.environ["IAM_CLIENT_ID"],
            client_secret=os.environ["IAM_CLIENT_SECRET"],
            redirect_uri=os.environ["IAM_REDIRECT_URI"],
            api_url=os.environ.get("IAM_API_URL", os.environ["IAM_ISSUER"]),
            application_id=os.environ.get("IAM_APPLICATION_ID"),
            cookie_secure=os.environ.get("IAM_COOKIE_SECURE", "true").lower()
            != "false",
        )


class IAM:
    """只接收服务端会话，身份字段不从请求参数推导。"""

    def __init__(
        self,
        settings: IAMSettings,
        *,
        session_store: SessionStore,
        permission_map: Mapping[str, str] | None = None,
        local_user_id_resolver: Callable[[IAMUserContext], str] | None = None,
        route_options: OidcRouteOptions | None = None,
    ):
        self.settings = settings
        self.store = session_store
        self.options = route_options or OidcRouteOptions(
            cookie_secure=settings.cookie_secure,
            scopes=("openid", "profile", "email", "offline_access"),
        )
        self.oidc = IamOIDCClient(
            settings.issuer,
            settings.client_id,
            settings.client_secret,
            settings.redirect_uri,
        )
        self.client = IamAuthorizationClient(settings.api_url, settings.application_id)
        self.permissions = IAMFastAPI(
            self.client, self.current_user, permission_map, local_user_id_resolver
        )
        from iam_fastapi_auth import IamSessionManager

        self.sessions = IamSessionManager(
            self.store,
            self.oidc,
            self.options,
            refresh="offline_access" in self.options.scopes,
        )

    @classmethod
    def from_env(cls, **options):
        return cls(IAMSettings.from_env(), **options)

    def current_user(self, request: Request) -> IAMUserContext:
        value = self.sessions.load(request)
        tokens = value.get("tokens", {}) if value else {}
        if (
            not value
            or not tokens.get("access_token")
            or tokens.get("expires_at", 0) <= time.time()
        ):
            raise HTTPException(401, "No active session")
        return IAMUserContext(
            tokens["access_token"], value["tenant_id"], value["subject"]
        )

    def require(self, permission: str, *, owner_only: bool = False):
        """完整编码和显式别名都可使用，注册路由时校验别名。"""
        if permission not in self.permissions.permission_map:
            if "." not in permission:
                raise LookupError("Use a full permission code or registered alias")
            self.permissions.permission_map[permission] = permission
        return self.permissions.require_permission(permission, owner_only=owner_only)

    def init_app(self, app: FastAPI):
        if getattr(app.state, "iam", None):
            raise ValueError("IAM has already been initialized")
        app.state.iam = self
        self.sessions = mount_oidc_auth(
            app,
            oidc_client=self.oidc,
            session_store=self.store,
            options=self.options,
            refresh_session="offline_access" in self.options.scopes,
        )

        @app.get("/auth/resources")
        def resources(request: Request):
            user = self.current_user(request)
            try:
                return JSONResponse(
                    self.client.list_my_resources(
                        user.access_token, self.settings.client_id
                    ),
                    headers={"Cache-Control": "no-store"},
                )
            except AuthorizationServiceError as exc:
                raise HTTPException(exc.status_code, str(exc)) from None

        return self
