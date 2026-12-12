"""add payment fields to orders

Revision ID: 0003_add_order_payments
Revises: 0002_create_orders
Create Date: 2026-12-12

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_add_order_payments"
down_revision: str | None = "0002_create_orders"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "orders",
        sa.Column("payment_status", sa.String(length=20), server_default="pending", nullable=False),
    )
    op.add_column(
        "orders",
        sa.Column("transaction_id", sa.String(length=64), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("orders", "transaction_id")
    op.drop_column("orders", "payment_status")
