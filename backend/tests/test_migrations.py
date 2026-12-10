"""Prova de aplicação e reversão da migração em PostgreSQL de teste."""

import os
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError

from cao_backend.db import database_url


def test_initial_migration_upgrades_and_downgrades(monkeypatch: pytest.MonkeyPatch) -> None:
    test_url = os.environ.get("TEST_DATABASE_URL")
    if not test_url:
        pytest.skip("TEST_DATABASE_URL não configurada")

    monkeypatch.setenv("DATABASE_URL", test_url)
    url = database_url()
    if not url.database or not url.database.endswith("_test"):
        pytest.fail("A migração de teste exige um banco com nome terminado em _test")

    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    engine = create_engine(url)
    try:
        command.upgrade(config, "head")
        assert inspect(engine).has_table("accounts")
        assert inspect(engine).has_table("sessions")
        assert inspect(engine).has_table("rooms")
        assert inspect(engine).has_table("room_members")

        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO accounts (id, nickname, nickname_key, password_hash) "
                    "VALUES (:id, :nickname, :key, :hash)"
                ),
                {"id": uuid4(), "nickname": "Jogador", "key": "jogador", "hash": "hash-de-teste"},
            )
            totals = connection.execute(
                text("SELECT matches_played, wins FROM accounts WHERE nickname_key = 'jogador'")
            ).one()
            assert totals == (0, 0)

        with pytest.raises(IntegrityError), engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO accounts (id, nickname, nickname_key, password_hash) "
                    "VALUES (:id, :nickname, :key, :hash)"
                ),
                {"id": uuid4(), "nickname": "JOGADOR", "key": "jogador", "hash": "outro-hash"},
            )
    finally:
        engine.dispose()
        command.downgrade(config, "base")

    verification_engine = create_engine(url)
    try:
        assert not inspect(verification_engine).has_table("accounts")
    finally:
        verification_engine.dispose()
