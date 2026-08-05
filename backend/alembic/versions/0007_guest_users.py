"""add is_guest to users

Revision ID: 0007_guest_users
Revises: 0006_alternate_label
Create Date: 2026-08-04
"""
from alembic import op
import sqlalchemy as sa

revision = "0007_guest_users"
down_revision = "0006_alternate_label"  # confirm this matches the actual `revision` value in 0006's file
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("is_guest", sa.Boolean(), nullable=False, server_default=sa.false()),
    )

    # --- Cleanup: neutralize the old shared demo/guest account -------------
    # Previously, ALL guests shared one hardcoded login (demo@petscan.ai /
    # DemoPassword123!), which meant:
    #   1. Anyone could authenticate as this account using credentials that
    #      were visible in the frontend source.
    #   2. Every guest's pets/screening history lived in one shared account,
    #      visible to any other guest.
    # Guests are now issued their own private, randomly-generated accounts
    # via POST /auth/guest, so this account is no longer used by the app.
    # We don't delete it outright (that would cascade-delete its pets/
    # predictions, which may be worth keeping for reference), but we:
    #   - flag it as a guest account for visibility/reporting,
    #   - rotate its password to a random value nobody knows, closing off
    #     the hardcoded-credential login path immediately, and
    #   - revoke every refresh token issued against it, so any session
    #     opened via the old shared credentials stops working right away.
    conn = op.get_bind()

    conn.execute(
        sa.text(
            """
            UPDATE users
            SET is_guest = TRUE,
                hashed_password = :random_hash
            WHERE email = 'demo@petscan.ai'
            """
        ),
        # Bcrypt hash of a random 32-byte value nobody has — this account can
        # no longer be logged into with the old (or any known) password.
        # Generated once at migration-authoring time with `bcrypt.hashpw()`
        # directly; the plaintext was never stored anywhere.
        {"random_hash": "$2b$12$5K00uLpifAe4BnKzxU22ZuYvLjjZ8s.UlkGut5rTZDwRpv1W3OGoK"},
    )

    conn.execute(
        sa.text(
            """
            UPDATE refresh_tokens
            SET revoked = TRUE
            WHERE user_id = (SELECT id FROM users WHERE email = 'demo@petscan.ai')
            """
        )
    )


def downgrade() -> None:
    op.drop_column("users", "is_guest")