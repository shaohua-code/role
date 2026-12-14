"""Record model price currency and safe usage failure category.

Historical rows remain NULL: their currency and failure cause cannot be inferred.
Apply only after the protected backup and migration approval in the deployment guide.

Revision ID: 0011_model_cost_failure
Revises: 0010_model_test_usage
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0011_model_cost_failure"
down_revision: Union[str, Sequence[str], None] = "0010_model_test_usage"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("model_catalog", sa.Column("cost_currency", sa.String(length=3), nullable=True))
    op.add_column("model_usage_events", sa.Column("cost_currency", sa.String(length=3), nullable=True))
    op.add_column("model_usage_events", sa.Column("failure_category", sa.String(length=32), nullable=True))
    op.create_check_constraint("ck_model_catalog_currency", "model_catalog",
                               "cost_currency IS NULL OR cost_currency ~ '^[A-Z]{3}$'")
    op.create_check_constraint("ck_model_usage_currency", "model_usage_events",
                               "cost_currency IS NULL OR cost_currency ~ '^[A-Z]{3}$'")
    op.create_check_constraint("ck_model_usage_failure_category", "model_usage_events",
                               "failure_category IS NULL OR (outcome = 'failed' AND failure_category IN "
                               "('credentials', 'rate_limit', 'timeout', 'network', 'provider', 'quota', 'unknown'))")


def downgrade() -> None:
    op.drop_constraint("ck_model_usage_failure_category", "model_usage_events", type_="check")
    op.drop_constraint("ck_model_usage_currency", "model_usage_events", type_="check")
    op.drop_constraint("ck_model_catalog_currency", "model_catalog", type_="check")
    op.drop_column("model_usage_events", "failure_category")
    op.drop_column("model_usage_events", "cost_currency")
    op.drop_column("model_catalog", "cost_currency")
