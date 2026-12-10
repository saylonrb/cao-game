"""Regras de configuração da conexão com o banco."""

import pytest

from cao_backend.db import database_url


def test_database_url_requires_environment_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(RuntimeError, match="DATABASE_URL precisa estar definida"):
        database_url()


def test_database_url_uses_psycopg_three(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql://cao:senha@localhost:5432/cao")
    url = database_url()
    assert url.drivername == "postgresql+psycopg"
    assert url.database == "cao"


def test_database_url_rejects_other_databases(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "sqlite:///cao.db")
    with pytest.raises(ValueError, match="deve apontar para PostgreSQL"):
        database_url()
