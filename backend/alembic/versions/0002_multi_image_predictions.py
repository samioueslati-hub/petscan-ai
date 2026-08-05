"""multi-image predictions

Revision ID: 0002_multi_image_predictions
Revises: 0001_initial_schema
Create Date: 2026-07-21
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0002_multi_image_predictions"
down_revision = "0001_initial_schema"  # <-- confirm this matches the `revision` value in 0001_initial_schema.py
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "prediction_images",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("prediction_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("predictions.id"), nullable=False),
        sa.Column("image_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("uploaded_images.id"), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_primary", sa.Boolean(), nullable=False, server_default=sa.false()),
    )

    # Backfill: migrate existing single image_id relationships into the join table
    op.execute(
        """
        INSERT INTO prediction_images (id, prediction_id, image_id, position, is_primary)
        SELECT gen_random_uuid(), id, image_id, 0, true
        FROM predictions
        WHERE image_id IS NOT NULL
        """
    )

    op.drop_column("predictions", "image_id")


def downgrade() -> None:
    op.add_column("predictions", sa.Column("image_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.execute(
        """
        UPDATE predictions p
        SET image_id = pi.image_id
        FROM prediction_images pi
        WHERE pi.prediction_id = p.id AND pi.is_primary = true
        """
    )
    op.alter_column("predictions", "image_id", nullable=False)
    op.drop_table("prediction_images")