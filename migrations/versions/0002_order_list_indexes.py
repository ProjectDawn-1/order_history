"""indexes for the order list endpoint

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-28
"""
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.create_index("ix_orders_status_created_at_id", "orders", ["status", "created_at", "id"])
    op.create_index("ix_orders_customer_id", "orders", ["customer_id"])
    op.create_index("ix_order_items_order_id", "order_items", ["order_id"])
    op.create_index("ix_payments_order_id", "payments", ["order_id"])
    op.create_index("ix_order_events_order_id", "order_events", ["order_id"])


def downgrade():
    op.drop_index("ix_order_events_order_id", table_name="order_events")
    op.drop_index("ix_payments_order_id", table_name="payments")
    op.drop_index("ix_order_items_order_id", table_name="order_items")
    op.drop_index("ix_orders_customer_id", table_name="orders")
    op.drop_index("ix_orders_status_created_at_id", table_name="orders")
