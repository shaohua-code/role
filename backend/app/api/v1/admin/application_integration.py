"""应用工作台开发者接入端点。"""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.v1.admin.common import audit, commit_or_conflict
from app.core.config import get_settings
from app.core.security import current_user
from app.db.session import get_db_session
from app.models.identity import User
from app.schemas.application_integration import ApplicationManifest, ManifestApply
from app.services.application_integration import ApplicationIntegration

router = APIRouter(tags=["开发者接入"])
Actor = Annotated[User, Depends(current_user)]
Database = Annotated[Session, Depends(get_db_session)]


@router.get("/applications/{application_id}/integration")
def integration_configuration(
    application_id: UUID, response: Response, actor: Actor, db: Database
):
    app = ApplicationIntegration.load(db, actor, application_id)
    response.headers["Cache-Control"] = "no-store"
    return ApplicationIntegration.configuration(db, app, get_settings().oidc_issuer)


@router.post("/applications/{application_id}/manifest/plan")
def plan_manifest(
    application_id: UUID, body: ApplicationManifest, actor: Actor, db: Database
):
    app = ApplicationIntegration.load(db, actor, application_id, manage=True)
    return ApplicationIntegration.plan(db, app, body, actor=actor)


@router.post("/applications/{application_id}/manifest/apply")
def apply_manifest(
    application_id: UUID,
    body: ManifestApply,
    request: Request,
    actor: Actor,
    db: Database,
):
    app = ApplicationIntegration.load(db, actor, application_id, manage=True, lock=True)
    try:
        result = ApplicationIntegration.apply(
            db, actor, app, body.manifest, body.expected_fingerprint
        )
    except IntegrityError:
        from fastapi import HTTPException

        db.rollback()
        raise HTTPException(409, "目录已被其他管理员修改，请重新预览") from None
    audit(
        db,
        actor,
        request,
        "application.manifest.apply",
        "application",
        str(app.id),
        {
            "tenant_id": str(app.tenant_id),
            "created_count": sum(c["action"] == "create" for c in result["changes"]),
            "fingerprint": result["fingerprint"],
        },
    )
    commit_or_conflict(db)
    return result
