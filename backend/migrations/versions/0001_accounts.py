"""Cria a tabela inicial de contas.

Revision ID: 0001_accounts
Revises:
"""

import sqlalchemy as sa
from alembic import op

revision = "0001_accounts"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "accounts",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("nickname", sa.Text(), nullable=False),
        sa.Column("nickname_key", sa.Text(), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("matches_played", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("wins", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint("nickname_key", name="uq_accounts_nickname_key"),
        sa.CheckConstraint("matches_played >= 0", name="ck_accounts_matches_nonnegative"),
        sa.CheckConstraint("wins >= 0 AND wins <= matches_played", name="ck_accounts_wins_valid"),
    )


def downgrade() -> None:
    op.drop_table("accounts")
