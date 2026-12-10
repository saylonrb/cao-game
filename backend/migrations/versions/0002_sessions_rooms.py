"""Adiciona sessões e lobby privado.

Revision ID: 0002_sessions_rooms
Revises: 0001_accounts
"""

import sqlalchemy as sa
from alembic import op

revision = "0002_sessions_rooms"
down_revision = "0001_accounts"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "sessions",
        sa.Column("token_hash", sa.String(64), primary_key=True),
        sa.Column(
            "account_id", sa.Uuid(as_uuid=True), sa.ForeignKey("accounts.id"), nullable=False
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_sessions_account_id", "sessions", ["account_id"])

    op.create_table(
        "rooms",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("code", sa.String(10), nullable=False),
        sa.Column("owner_id", sa.Uuid(as_uuid=True), sa.ForeignKey("accounts.id"), nullable=False),
        sa.Column("phase", sa.String(16), server_default="LOBBY", nullable=False),
        sa.Column("allow_spectator_hands", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column(
            "allow_plus_two_on_plus_four", sa.Boolean(), server_default=sa.false(), nullable=False
        ),
        sa.Column("version", sa.Integer(), server_default="0", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("closed_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("code", name="uq_rooms_code"),
        sa.CheckConstraint(
            "phase IN ('LOBBY', 'EM_JOGO', 'RESULTADO', 'ENCERRADA')", name="ck_rooms_phase"
        ),
    )

    op.create_table(
        "room_members",
        sa.Column("room_id", sa.Uuid(as_uuid=True), sa.ForeignKey("rooms.id"), primary_key=True),
        sa.Column(
            "account_id", sa.Uuid(as_uuid=True), sa.ForeignKey("accounts.id"), primary_key=True
        ),
        sa.Column("display_name", sa.Text(), nullable=False),
        sa.Column("avatar", sa.String(24), nullable=False),
        sa.Column("role", sa.String(16), server_default="PLAYER", nullable=False),
        sa.Column("joined_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.CheckConstraint("role IN ('PLAYER', 'SPECTATOR')", name="ck_room_members_role"),
    )
    op.create_index("ix_room_members_room_joined", "room_members", ["room_id", "joined_at"])


def downgrade() -> None:
    op.drop_index("ix_room_members_room_joined", table_name="room_members")
    op.drop_table("room_members")
    op.drop_table("rooms")
    op.drop_index("ix_sessions_account_id", table_name="sessions")
    op.drop_table("sessions")
