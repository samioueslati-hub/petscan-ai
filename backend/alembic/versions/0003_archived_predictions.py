"""archived predictions for history clearing

Revision ID: 0003_archived_predictions
Revises: 0002_multi_image_predictions
Create Date: 2026-07-22
"""
from alembic import op
import sqlalchemy as sa

revision = "0003_archived_predictions"
down_revision = "0002_multi_image_predictions"  # confirm this matches the actual `revision` value in 0002's file
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "predictions",
        sa.Column("archived_by_user", sa.Boolean(), nullable=False, server_default=sa.false()),
    )


def downgrade() -> None:
    op.drop_column("predictions", "archived_by_user")