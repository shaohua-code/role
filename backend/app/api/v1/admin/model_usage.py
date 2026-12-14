"""模型调用用量与费用估算管理路由。"""

from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.v1.admin.common import audit, commit_or_conflict
from app.core.security import current_user
from app.db.session import get_db_session
from app.models.application import Application
from app.models.identity import User
from app.models.model_catalog import ModelCatalog, ModelUsageEvent, ModelUsageReservation
from app.schemas.models import FailureCategory, ModelUsageReviewRequest
from app.services.permission_kinds import ROLE_SCOPE_SUPER
from app.services.rbac_guards import ActorVisibility, PermissionEnforcer
from app.services.role_provisioning import CONSOLE_ADMIN_ROLE_KEYS, L1_ROLE_KEY, L3_ROLE_KEY

router = APIRouter(tags=["模型用量"])


def _usage_event_filters(
    tenant_id: UUID | None,
    model_id: UUID | None,
    outcome: Literal["succeeded", "failed"] | None,
    created_from: date | None,
    created_to: date | None,
    failure_category: FailureCategory | None = None,
) -> list:
    """汇总和账目共用筛选。日期按 UTC 自然日，结束日包含当天。"""
    if created_from and created_to and created_from > created_to:
        raise HTTPException(status_code=400, detail="开始日期不能晚于结束日期")
    filters = []
    if tenant_id:
        filters.append(ModelUsageEvent.tenant_id == tenant_id)
    if model_id:
        filters.append(ModelUsageEvent.model_id == model_id)
    if outcome:
        filters.append(ModelUsageEvent.outcome == outcome)
    if failure_category:
        filters.append(ModelUsageEvent.failure_category == failure_category)
    if created_from:
        start = datetime.combine(created_from, time.min, tzinfo=timezone.utc)
        filters.append(ModelUsageEvent.created_at >= start)
    if created_to:
        # 结束日取次日零点作为上界，避免漏掉当天任意时刻的账目。
        end = datetime.combine(created_to + timedelta(days=1), time.min, tzinfo=timezone.utc)
        filters.append(ModelUsageEvent.created_at < end)
    return filters


def _actor_usage_scope_filters(
    actor: User,
    db: Session,
    tenant_id: UUID | None,
    *,
    tenant_column,
    application_column,
) -> list | None:
    """租户级限本租户；应用级限绑定的全部应用。None 表示无可见数据，调用方应返回空结果。"""
    extras: list = []
    tenant_scope = ActorVisibility.list_actor_management_tenant_ids(actor, db)
    if tenant_scope is not None:
        if tenant_id is not None:
            if tenant_id not in tenant_scope:
                raise HTTPException(status_code=403, detail="无权访问该租户范围内的数据")
            extras.append(tenant_column == tenant_id)
        else:
            extras.append(tenant_column.in_(tenant_scope))
        if not ActorVisibility.actor_has_tenant_admin(actor, db):
            # 应用级数据边界：当前用户所有绑定的应用（持任意钉住该应用的活跃角色）。
            bound = ActorVisibility.list_actor_bound_application_ids(actor, db)
            if not bound:
                return None
            extras.append(application_column.in_(bound))
    elif tenant_id is not None:
        extras.append(tenant_column == tenant_id)
    return extras


@router.get("/model-usage/reviews")
def list_model_usage_reviews(
    tenant_id: UUID | None = None,
    limit: int = 50,
    offset: int = 0,
    actor: User = Depends(current_user),
    db: Session = Depends(get_db_session),
) -> dict:
    """分页列出超时未结算预留，避免长期待核对队列被固定条数截断。"""
    PermissionEnforcer.ensure_codes(actor, db, "menu.model_usage", tenant_id=tenant_id, detail="缺少管理权限：menu.model_usage")
    # API 参数由 FastAPI 转成整数；仍在函数内夹紧范围，保证直接调用或内部复用安全。
    limit = min(max(limit, 1), 200)
    offset = max(offset, 0)
    now = datetime.now(timezone.utc)
    filters = [
        ModelUsageReservation.status == "reserved",
        ModelUsageReservation.expires_at <= now,
    ]
    scope = _actor_usage_scope_filters(
        actor, db, tenant_id,
        tenant_column=ModelUsageReservation.tenant_id,
        application_column=ModelUsageReservation.application_id,
    )
    if scope is None:
        return {"items": [], "total": 0, "limit": limit, "offset": offset}
    filters.extend(scope)
    total = db.scalar(select(func.count()).select_from(ModelUsageReservation).where(*filters)) or 0
    stmt = (select(ModelUsageReservation, ModelCatalog, Application, User)
            .join(ModelCatalog, ModelCatalog.id == ModelUsageReservation.model_id)
            .join(Application, Application.id == ModelUsageReservation.application_id)
            .join(User, User.id == ModelUsageReservation.user_id)
            .where(*filters)
            .order_by(ModelUsageReservation.expires_at.asc(), ModelUsageReservation.request_id.asc())
            .limit(limit).offset(offset))
    items = [{
        "request_id": row.request_id, "tenant_id": str(row.tenant_id),
        "model_id": str(row.model_id), "model_name": model.display_name,
        "application_id": str(app.id), "application_name": app.name,
        "user_id": str(user.id), "user_email": user.email,
        "reserved_input_tokens": row.reserved_input_tokens,
        "reserved_output_tokens": row.reserved_output_tokens,
        "created_at": row.created_at, "expires_at": row.expires_at,
        "waiting_minutes": max(0, int((now - row.expires_at).total_seconds() // 60)),
    } for row, model, app, user in db.execute(stmt).all()]
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.post("/model-usage/reviews")
def resolve_model_usage_review(
    body: ModelUsageReviewRequest,
    request: Request,
    actor: User = Depends(current_user),
    db: Session = Depends(get_db_session),
) -> dict:
    """核对超时调用：实用量入账，或在确认 Provider 未被调用后释放预留。"""
    candidate = db.scalar(select(ModelUsageReservation).where(
        ModelUsageReservation.request_id == body.request_id))
    if not candidate:
        raise HTTPException(status_code=404, detail="找不到对应的额度预留")
    # 模型治理写=超管：范围闸门 + button.models.manage 节点双重收口。
    PermissionEnforcer.ensure_scope(actor, db, ROLE_SCOPE_SUPER, detail="模型用量核对需要超管范围")
    PermissionEnforcer.ensure_codes(actor, db, "button.models.manage", detail="缺少管理权限：button.models.manage")

    # 所有结算入口保持相同锁顺序，确保管理员操作与网关重试互斥。
    model = db.scalar(select(ModelCatalog).where(
        ModelCatalog.id == candidate.model_id).with_for_update())
    reservation = db.scalar(select(ModelUsageReservation).where(
        ModelUsageReservation.request_id == body.request_id).with_for_update())
    if not model or not reservation:
        db.rollback()
        raise HTTPException(status_code=404, detail="额度预留关联的模型不存在")
    if reservation.status != "reserved":
        db.rollback()
        raise HTTPException(status_code=409, detail="该调用已处理，不能重复核对")
    now = datetime.now(timezone.utc)
    if reservation.expires_at > now:
        db.rollback()
        raise HTTPException(status_code=409, detail="预留尚未超过 10 分钟核对期限")

    event = db.scalar(select(ModelUsageEvent).where(
        ModelUsageEvent.request_id == body.request_id).with_for_update())
    if event:
        db.rollback()
        raise HTTPException(status_code=409, detail="该调用已有用量账目，请刷新后重新核对")

    if body.decision == "settle":
        assert body.input_tokens is not None and body.output_tokens is not None and body.outcome
        cost = None
        if model.input_cost_per_million is not None and model.output_cost_per_million is not None:
            cost = (Decimal(body.input_tokens) * model.input_cost_per_million
                    + Decimal(body.output_tokens) * model.output_cost_per_million) / Decimal(1_000_000)
        event = ModelUsageEvent(
            id=uuid4(), request_id=reservation.request_id,
            tenant_id=reservation.tenant_id, model_id=reservation.model_id,
            application_id=reservation.application_id, user_id=reservation.user_id,
            input_tokens=body.input_tokens, output_tokens=body.output_tokens,
            estimated_cost=cost, cost_currency=model.cost_currency,
            outcome=body.outcome, failure_category=body.failure_category,
            usage_is_estimated=body.usage_is_estimated,
            source="admin_reconciliation", latency_ms=body.latency_ms,
            # 以 Provider 调用的原始时间记账，管理员处理延迟不改变限额窗口。
            created_at=reservation.created_at,
        )
        db.add(event)
        reservation.status = "settled"
    else:
        reservation.status = "released"

    reservation.settled_at = now
    audit(db, actor, request, f"model_usage.review.{body.decision}",
          "model_usage_reservation", str(reservation.id), {
              "request_id": reservation.request_id, "tenant_id": str(reservation.tenant_id),
              "reason": body.reason, "provider_not_called": body.provider_not_called,
              "input_tokens": body.input_tokens, "output_tokens": body.output_tokens,
              "outcome": body.outcome, "failure_category": body.failure_category,
              "usage_is_estimated": body.usage_is_estimated,
              "latency_ms": body.latency_ms,
          })
    commit_or_conflict(db)
    return {"request_id": reservation.request_id, "status": reservation.status,
            "event_id": str(event.id) if event else None, "resolved_at": now}

@router.get("/model-usage/summary")
def model_usage_summary(
    tenant_id: UUID | None = None,
    model_id: UUID | None = None,
    outcome: Literal["succeeded", "failed"] | None = None,
    created_from: date | None = None,
    created_to: date | None = None,
    failure_category: FailureCategory | None = None,
    actor: User = Depends(current_user),
    db: Session = Depends(get_db_session),
) -> dict:
    """返回留存用量汇总；未知目录价格单独计数，不伪装为零成本。"""
    PermissionEnforcer.ensure_codes(actor, db, "menu.model_usage", tenant_id=tenant_id, detail="缺少管理权限：menu.model_usage")
    stmt = select(
        func.count(ModelUsageEvent.id).label("requests"),
        func.sum(ModelUsageEvent.input_tokens).label("input_tokens"),
        func.sum(ModelUsageEvent.output_tokens).label("output_tokens"),
        func.sum(ModelUsageEvent.estimated_cost).label("estimated_cost"),
        func.count(func.distinct(ModelUsageEvent.cost_currency)).filter(
            ModelUsageEvent.estimated_cost.is_not(None)).label("currency_count"),
        func.min(ModelUsageEvent.cost_currency).filter(
            ModelUsageEvent.estimated_cost.is_not(None)).label("cost_currency"),
        func.count().filter(ModelUsageEvent.estimated_cost.is_not(None),
                            ModelUsageEvent.cost_currency.is_(None)).label("unlabeled_cost_requests"),
        func.count().filter(ModelUsageEvent.estimated_cost.is_(None)).label("unknown_cost_requests"),
        func.count().filter(ModelUsageEvent.outcome == "succeeded").label("succeeded"),
        func.count().filter(ModelUsageEvent.outcome == "failed").label("failed"),
        func.count().filter(ModelUsageEvent.usage_is_estimated.is_(True)).label("estimated_usage_requests"),
    )
    filters = _usage_event_filters(tenant_id, model_id, outcome, created_from, created_to, failure_category)
    scope = _actor_usage_scope_filters(
        actor, db, tenant_id,
        tenant_column=ModelUsageEvent.tenant_id,
        application_column=ModelUsageEvent.application_id,
    )
    if scope is None:
        return {"requests": 0, "input_tokens": 0, "output_tokens": 0, "estimated_cost": None,
                "cost_currency": None, "mixed_currency": False, "unlabeled_cost_requests": 0,
                "unknown_cost_requests": 0, "succeeded": 0, "failed": 0, "estimated_usage_requests": 0}
    filters.extend(scope)
    if filters:
        stmt = stmt.where(*filters)
    result = db.execute(stmt).one()
    currency_safe = result.currency_count == 1 and result.unlabeled_cost_requests == 0
    return {"requests": result.requests or 0, "input_tokens": result.input_tokens or 0,
            "output_tokens": result.output_tokens or 0,
            "estimated_cost": str(result.estimated_cost) if currency_safe and result.estimated_cost is not None else None,
            "cost_currency": result.cost_currency if currency_safe else None,
            "mixed_currency": result.currency_count > 1,
            "unlabeled_cost_requests": result.unlabeled_cost_requests or 0,
            "unknown_cost_requests": result.unknown_cost_requests or 0,
            "succeeded": result.succeeded or 0, "failed": result.failed or 0,
            "estimated_usage_requests": result.estimated_usage_requests or 0}


@router.get("/model-usage/timeline")
def model_usage_timeline(
    tenant_id: UUID | None = None,
    model_id: UUID | None = None,
    outcome: Literal["succeeded", "failed"] | None = None,
    created_from: date | None = None,
    created_to: date | None = None,
    failure_category: FailureCategory | None = None,
    actor: User = Depends(current_user),
    db: Session = Depends(get_db_session),
) -> dict:
    """按 UTC 自然日聚合请求量与 Token 消耗，供管理台趋势图使用；筛选口径与 summary 完全一致。"""
    PermissionEnforcer.ensure_codes(actor, db, "menu.model_usage", tenant_id=tenant_id, detail="缺少管理权限：menu.model_usage")
    filters = _usage_event_filters(tenant_id, model_id, outcome, created_from, created_to, failure_category)
    scope = _actor_usage_scope_filters(
        actor, db, tenant_id,
        tenant_column=ModelUsageEvent.tenant_id,
        application_column=ModelUsageEvent.application_id,
    )
    if scope is None:
        return {"items": []}
    filters.extend(scope)
    # timestamptz 先 AT TIME ZONE 'UTC' 再取日期，保证分桶口径与筛选边界（UTC 自然日）一致。
    day = func.date(ModelUsageEvent.created_at.op("AT TIME ZONE")("UTC"))
    stmt = (select(
        day.label("day"),
        func.count(ModelUsageEvent.id).label("requests"),
        func.sum(ModelUsageEvent.input_tokens).label("input_tokens"),
        func.sum(ModelUsageEvent.output_tokens).label("output_tokens"),
        func.count().filter(ModelUsageEvent.outcome == "failed").label("failed"),
    ).where(*filters).group_by(day).order_by(day.asc()))
    items = [{"day": str(row.day), "requests": row.requests,
              "input_tokens": row.input_tokens or 0, "output_tokens": row.output_tokens or 0,
              "failed": row.failed or 0}
             for row in db.execute(stmt).all()]
    return {"items": items}


@router.get("/model-usage/by-model")
def model_usage_by_model(
    tenant_id: UUID | None = None,
    model_id: UUID | None = None,
    outcome: Literal["succeeded", "failed"] | None = None,
    created_from: date | None = None,
    created_to: date | None = None,
    failure_category: FailureCategory | None = None,
    limit: int = 8,
    actor: User = Depends(current_user),
    db: Session = Depends(get_db_session),
) -> dict:
    """按模型聚合 Token 消耗与请求量，供管理台分布图使用；按总 Token 降序取前 N。"""
    PermissionEnforcer.ensure_codes(actor, db, "menu.model_usage", tenant_id=tenant_id, detail="缺少管理权限：menu.model_usage")
    filters = _usage_event_filters(tenant_id, model_id, outcome, created_from, created_to, failure_category)
    scope = _actor_usage_scope_filters(
        actor, db, tenant_id,
        tenant_column=ModelUsageEvent.tenant_id,
        application_column=ModelUsageEvent.application_id,
    )
    if scope is None:
        return {"items": []}
    filters.extend(scope)
    # 总 Token 排序口径：输入 + 输出求和（空模型聚合恒为 0，不影响排序稳定性）。
    total_tokens = (func.coalesce(func.sum(ModelUsageEvent.input_tokens), 0)
                    + func.coalesce(func.sum(ModelUsageEvent.output_tokens), 0))
    stmt = (select(
        ModelUsageEvent.model_id.label("model_id"),
        ModelCatalog.display_name.label("model_name"),
        func.count(ModelUsageEvent.id).label("requests"),
        func.sum(ModelUsageEvent.input_tokens).label("input_tokens"),
        func.sum(ModelUsageEvent.output_tokens).label("output_tokens"),
        func.sum(ModelUsageEvent.estimated_cost).label("estimated_cost"),
        func.count(func.distinct(ModelUsageEvent.cost_currency)).filter(
            ModelUsageEvent.estimated_cost.is_not(None)).label("currency_count"),
        func.min(ModelUsageEvent.cost_currency).filter(
            ModelUsageEvent.estimated_cost.is_not(None)).label("cost_currency"),
        func.count().filter(ModelUsageEvent.estimated_cost.is_not(None),
                            ModelUsageEvent.cost_currency.is_(None)).label("unlabeled_cost_requests"),
    ).join(ModelCatalog, ModelCatalog.id == ModelUsageEvent.model_id)
        .where(*filters)
        .group_by(ModelUsageEvent.model_id, ModelCatalog.display_name)
        .order_by(total_tokens.desc(), ModelCatalog.display_name.asc())
        .limit(min(max(limit, 1), 20)))
    items = [{"model_id": str(row.model_id), "model_name": row.model_name,
              "requests": row.requests,
              "input_tokens": row.input_tokens or 0, "output_tokens": row.output_tokens or 0,
              "estimated_cost": str(row.estimated_cost)
              if row.currency_count == 1 and row.unlabeled_cost_requests == 0 and row.estimated_cost is not None else None,
              "cost_currency": row.cost_currency if row.currency_count == 1 and row.unlabeled_cost_requests == 0 else None}
             for row in db.execute(stmt).all()]
    return {"items": items}


@router.get("/model-usage/events")
def list_model_usage_events(
    tenant_id: UUID | None = None,
    model_id: UUID | None = None,
    outcome: Literal["succeeded", "failed"] | None = None,
    created_from: date | None = None,
    created_to: date | None = None,
    failure_category: FailureCategory | None = None,
    limit: int = 100,
    offset: int = 0,
    actor: User = Depends(current_user),
    db: Session = Depends(get_db_session),
) -> dict:
    """最近的计量账目只输出身份/计数/费用元数据，不含模型内容或密钥引用。"""
    PermissionEnforcer.ensure_codes(actor, db, "menu.model_usage", tenant_id=tenant_id, detail="缺少管理权限：menu.model_usage")
    # 账目可能持续增长；总数和 offset 分页让管理台可以完整审阅历史记录。
    limit = min(max(limit, 1), 200)
    offset = max(offset, 0)
    filters = _usage_event_filters(tenant_id, model_id, outcome, created_from, created_to, failure_category)
    scope = _actor_usage_scope_filters(
        actor, db, tenant_id,
        tenant_column=ModelUsageEvent.tenant_id,
        application_column=ModelUsageEvent.application_id,
    )
    if scope is None:
        return {"items": [], "total": 0, "limit": limit, "offset": offset}
    filters.extend(scope)
    total = db.scalar(
        select(func.count()).select_from(ModelUsageEvent).where(*filters)
    ) or 0
    stmt = (select(ModelUsageEvent, ModelCatalog, Application, User)
            .join(ModelCatalog, ModelCatalog.id == ModelUsageEvent.model_id)
            .join(Application, Application.id == ModelUsageEvent.application_id)
            .join(User, User.id == ModelUsageEvent.user_id)
            .where(*filters)
            .order_by(ModelUsageEvent.created_at.desc(), ModelUsageEvent.id.desc())
            .limit(limit).offset(offset))
    items = [{"id": str(event.id), "request_id": event.request_id,
             "tenant_id": str(event.tenant_id), "model_id": str(event.model_id),
             "model_name": model.display_name, "application_id": str(app.id), "application_name": app.name,
             "user_id": str(user.id), "user_email": user.email,
             "input_tokens": event.input_tokens, "output_tokens": event.output_tokens,
             "estimated_cost": str(event.estimated_cost) if event.estimated_cost is not None else None,
             "cost_currency": event.cost_currency, "failure_category": event.failure_category,
              "outcome": event.outcome, "usage_is_estimated": event.usage_is_estimated,
              "source": event.source,
             "latency_ms": event.latency_ms, "created_at": event.created_at}
            for event, model, app, user in db.execute(stmt).all()]
    return {"items": items, "total": total, "limit": limit, "offset": offset}
