
"""Create Facebook OAuth state storage.

Revision ID: 0003_facebook_oauth_states
"""

from alembic import op
import sqlalchemy as sa


revision = "0003_facebook_oauth_states"
down_revision = "0002_facebook_pages"

branch_labels = None
depends_on = None


def upgrade():

    op.create_table(
        "facebook_oauth_states",

        sa.Column(
            "state_hash",
            sa.String(length=64),
            primary_key=True
        ),

        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False
        ),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now()
        ),

        sa.Column(
            "expires_at",
            sa.DateTime(timezone=True),
            nullable=False
        ),

        sa.Column(
            "consumed_at",
            sa.DateTime(timezone=True),
            nullable=True
        )
    )

    op.create_index(
        "ix_facebook_oauth_states_user_id",
        "facebook_oauth_states",
        ["user_id"]
    )

    op.create_index(
        "ix_facebook_oauth_states_expires_at",
        "facebook_oauth_states",
        ["expires_at"]
    )


def downgrade():

    op.drop_index(
        "ix_facebook_oauth_states_expires_at",
        table_name="facebook_oauth_states"
    )

    op.drop_index(
        "ix_facebook_oauth_states_user_id",
        table_name="facebook_oauth_states"
    )

    op.drop_table("facebook_oauth_states")
