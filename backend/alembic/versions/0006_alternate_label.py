"""add alternate_label to predictions

Revision ID: 0006_alternate_label
Revises: 0005_refresh_tokens
Create Date: 2026-07-27
"""
from alembic import op
import sqlalchemy as sa

revision = "0006_alternate_label"
down_revision = "0005_refresh_tokens"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "predictions",
        sa.Column("alternate_label", sa.String(length=80), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("predictions", "alternate_label")