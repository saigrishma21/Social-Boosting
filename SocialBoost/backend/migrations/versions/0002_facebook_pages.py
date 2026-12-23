
"""Create Facebook Pages storage table.

Revision ID: 0002_facebook_pages
"""

from alembic import op
import sqlalchemy as sa


# Migration identifiers
revision = "0002_facebook_pages"

# IMPORTANT:
# Confirm this matches the revision value in
# 0001_initial_users.py before committing.
down_revision = "0001_initial_users"

branch_labels = None
depends_on = None


def upgrade():

    op.create_table(
        "facebook_pages",

        sa.Column(
            "id",
            sa.Integer(),
            primary_key=True
        ),

        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False
        ),

        sa.Column(
            "page_id",
            sa.String(length=100),
            nullable=False
        ),

        sa.Column(
            "page_name",
            sa.String(length=255),
            nullable=False
        ),

        sa.Column(
            "category",
            sa.String(length=255),
            nullable=True
        ),

        sa.Column(
            "encrypted_access_token",
            sa.Text(),
            nullable=False
        ),

        sa.Column(
            "token_expires_at",
            sa.DateTime(timezone=True),
            nullable=True
        ),

        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true()
        ),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now()
        ),

        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now()
        ),

        sa.UniqueConstraint(
            "user_id",
            "page_id",
            name="uq_facebook_page_user_page"
        )
    )

    op.create_index(
        "ix_facebook_pages_user_id",
        "facebook_pages",
        ["user_id"]
    )

    op.create_index(
        "ix_facebook_pages_id",
        "facebook_pages",
        ["id"]
    )


def downgrade():

    op.drop_index(
        "ix_facebook_pages_id",
        table_name="facebook_pages"
    )

    op.drop_index(
        "ix_facebook_pages_user_id",
        table_name="facebook_pages"
    )

    op.drop_table("facebook_pages")
