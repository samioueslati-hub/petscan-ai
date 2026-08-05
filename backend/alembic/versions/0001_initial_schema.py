"""initial schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-05-31
"""
from alembic import op

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"')
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
            email VARCHAR(320) NOT NULL UNIQUE,
            hashed_password VARCHAR(255) NOT NULL,
            full_name VARCHAR(160),
            is_active BOOLEAN NOT NULL DEFAULT TRUE,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
        """
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS pets (
            id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
            owner_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            name VARCHAR(120) NOT NULL,
            species VARCHAR(16) NOT NULL CHECK (species IN ('cat', 'dog')),
            breed VARCHAR(120),
            age_years NUMERIC(4,1),
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
        """
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS uploaded_images (
            id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
            user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            storage_key VARCHAR(512) NOT NULL,
            original_filename VARCHAR(255),
            content_type VARCHAR(120) NOT NULL,
            size_bytes INTEGER NOT NULL,
            width INTEGER,
            height INTEGER,
            quality_score NUMERIC(5,4),
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
        """
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS predictions (
            id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
            user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            pet_id UUID REFERENCES pets(id) ON DELETE SET NULL,
            image_id UUID NOT NULL REFERENCES uploaded_images(id) ON DELETE RESTRICT,
            selected_species VARCHAR(16) NOT NULL CHECK (selected_species IN ('cat', 'dog')),
            selected_body_area VARCHAR(16) NOT NULL CHECK (selected_body_area IN ('skin', 'eye')),
            predicted_label VARCHAR(80),
            confidence NUMERIC(5,4),
            urgency VARCHAR(16) NOT NULL CHECK (urgency IN ('low', 'moderate', 'high')),
            status VARCHAR(24) NOT NULL CHECK (status IN ('completed', 'refused')),
            refusal_reason TEXT,
            recommendation TEXT NOT NULL,
            model_version VARCHAR(120) NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
        """
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS symptoms (
            id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
            prediction_id UUID NOT NULL REFERENCES predictions(id) ON DELETE CASCADE,
            key VARCHAR(120) NOT NULL,
            value TEXT NOT NULL
        )
        """
    )
    op.execute("CREATE INDEX IF NOT EXISTS idx_predictions_user_created_at ON predictions(user_id, created_at DESC)")
    op.execute("CREATE INDEX IF NOT EXISTS idx_uploaded_images_user_created_at ON uploaded_images(user_id, created_at DESC)")
    op.execute("CREATE INDEX IF NOT EXISTS idx_pets_owner ON pets(owner_id)")


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS symptoms")
    op.execute("DROP TABLE IF EXISTS predictions")
    op.execute("DROP TABLE IF EXISTS uploaded_images")
    op.execute("DROP TABLE IF EXISTS pets")
    op.execute("DROP TABLE IF EXISTS users")
