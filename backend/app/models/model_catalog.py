"""模型目录元数据；模型凭证只保存外部 Secret Manager 引用，不保存密钥明文。"""
from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import Boolean, DateTime, ForeignKey, JSON, Numeric, String, func, UniqueConstraint, CheckConstraint, Index
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ModelCatalog(Base):
    """记录可发现、可授权的模型能力；代理、费用结算和额度执行属于调用网关。"""
    __tablename__ = "model_catalog"
    __table_args__ = (UniqueConstraint("tenant_id", "key", name="uq_model_tenant_key"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    tenant_id: Mapped[UUID] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), index=True, nullable=False)
    key: Mapped[str] = mapped_column(String(100), nullable=False)
    provider: Mapped[str] = mapped_column(String(100), nullable=False)
    model_name: Mapped[str] = mapped_column(String(160), nullable=False)
    display_name: Mapped[str] = mapped_column(String(160), nullable=False)
    endpoint_url: Mapped[str | None] = mapped_column(String(500))
    credential_ref: Mapped[str | None] = mapped_column(String(300))
    # JSON 能力标签数组（如 chat、embedding），由调用网关与前端自行解释。
    capabilities: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    # 每分钟请求数 / 每分钟令牌数配额；NULL 表示不限制。
    rpm_limit: Mapped[int | None] = mapped_column()
    tpm_limit: Mapped[int | None] = mapped_column()
    # 每百万 token 的输入/输出单价，供网关侧费用估算。
    input_cost_per_million: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    output_cost_per_million: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    # ISO 4217 币种；历史未标注价格保持 NULL，不推断其单位。
    cost_currency: Mapped[str | None] = mapped_column(String(3))
    status: Mapped[str] = mapped_column(String(20), default="active", server_default="active", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ModelTenantGrant(Base):
    """平台模型 → 租户下发关系；回收为软失效（revoked 行保留供恢复与审计）。"""
    __tablename__ = "model_tenant_grants"
    __table_args__ = (
        UniqueConstraint("model_id", "tenant_id", name="uq_model_tenant_grant"),
        CheckConstraint("status IN ('active', 'revoked')", name="ck_model_tenant_grant_status"),
        Index("ix_model_tenant_grants_tenant_status", "tenant_id", "status"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    model_id: Mapped[UUID] = mapped_column(ForeignKey("model_catalog.id", ondelete="CASCADE"), index=True, nullable=False)
    tenant_id: Mapped[UUID] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="active", server_default="active", nullable=False)
    granted_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    granted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ModelApplicationGrant(Base):
    """租户 → 应用下发关系；租户级回收会级联软失效本表对应行。"""
    __tablename__ = "model_application_grants"
    __table_args__ = (
        UniqueConstraint("model_id", "application_id", name="uq_model_application_grant"),
        CheckConstraint("status IN ('active', 'revoked')", name="ck_model_application_grant_status"),
        Index("ix_model_application_grants_app_status", "application_id", "status"),
        Index("ix_model_application_grants_tenant_status", "tenant_id", "status"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    model_id: Mapped[UUID] = mapped_column(ForeignKey("model_catalog.id", ondelete="CASCADE"), index=True, nullable=False)
    tenant_id: Mapped[UUID] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False)
    application_id: Mapped[UUID] = mapped_column(ForeignKey("applications.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="active", server_default="active", nullable=False)
    granted_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    granted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ModelUsageEvent(Base):
    """模型网关完成请求后写入的不可变用量账目；绝不保存 Prompt、响应正文或凭证。"""
    __tablename__ = "model_usage_events"
    __table_args__ = (
        UniqueConstraint("request_id", name="uq_model_usage_request_id"),
        CheckConstraint("input_tokens >= 0 AND output_tokens >= 0 AND (latency_ms IS NULL OR latency_ms >= 0)", name="ck_model_usage_nonnegative"),
        CheckConstraint("outcome IN ('succeeded', 'failed')", name="ck_model_usage_outcome"),
        # model_test=管理台测试台经受控出口发起的真实调用（设计文档 §5，与业务流量可区分但不漏计）。
        CheckConstraint("source IN ('gateway', 'admin_reconciliation', 'model_test')", name="ck_model_usage_source"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    request_id: Mapped[str] = mapped_column(String(180), nullable=False)
    tenant_id: Mapped[UUID] = mapped_column(ForeignKey("tenants.id", ondelete="RESTRICT"), index=True, nullable=False)
    model_id: Mapped[UUID] = mapped_column(ForeignKey("model_catalog.id", ondelete="RESTRICT"), index=True, nullable=False)
    application_id: Mapped[UUID] = mapped_column(ForeignKey("applications.id", ondelete="RESTRICT"), index=True, nullable=False)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=False)
    input_tokens: Mapped[int] = mapped_column(nullable=False)
    output_tokens: Mapped[int] = mapped_column(nullable=False)
    # 按目录单价估算的费用快照，仅用于分析展示，不作为结算依据。
    estimated_cost: Mapped[Decimal | None] = mapped_column(Numeric(18, 8))
    cost_currency: Mapped[str | None] = mapped_column(String(3))
    outcome: Mapped[str] = mapped_column(String(20), nullable=False)
    # 仅保存受控分类，不保存 Provider 原始错误正文。
    failure_category: Mapped[str | None] = mapped_column(String(32))
    # 上游未返回精确计数、用量为估算值时置真。
    usage_is_estimated: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false", nullable=False)
    # gateway=网关实时上报；admin_reconciliation=管理台对账补录。
    source: Mapped[str] = mapped_column(String(32), default="gateway", server_default="gateway", nullable=False)
    latency_ms: Mapped[int | None] = mapped_column()
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True, nullable=False)


class ModelUsageReservation(Base):
    """调用前的并发配额预留；网关完成后与用量账目在同一事务结算。"""

    __tablename__ = "model_usage_reservations"
    __table_args__ = (
        UniqueConstraint("request_id", name="uq_model_usage_reservation_request_id"),
        CheckConstraint("reserved_input_tokens >= 0 AND reserved_output_tokens >= 0",
                        name="ck_model_usage_reservation_tokens_nonnegative"),
        CheckConstraint("status IN ('reserved', 'settled', 'released')", name="ck_model_usage_reservation_status"),
        Index("ix_model_usage_reservations_model_expiry", "model_id", "expires_at"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    request_id: Mapped[str] = mapped_column(String(180), nullable=False)
    tenant_id: Mapped[UUID] = mapped_column(ForeignKey("tenants.id", ondelete="RESTRICT"), index=True, nullable=False)
    model_id: Mapped[UUID] = mapped_column(ForeignKey("model_catalog.id", ondelete="RESTRICT"), index=True, nullable=False)
    application_id: Mapped[UUID] = mapped_column(ForeignKey("applications.id", ondelete="RESTRICT"), index=True, nullable=False)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=False)
    reserved_input_tokens: Mapped[int] = mapped_column(nullable=False)
    reserved_output_tokens: Mapped[int] = mapped_column(nullable=False)
    # 预留生命周期：reserved→settled（结算）或 released（释放）。
    status: Mapped[str] = mapped_column(String(20), default="reserved", nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    settled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
