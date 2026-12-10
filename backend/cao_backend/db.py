"""Configuração mínima de acesso ao PostgreSQL."""

import os

from sqlalchemy.engine import URL, make_url


def database_url() -> URL:
    """Lê DATABASE_URL e seleciona explicitamente o driver Psycopg 3."""
    raw_url = os.environ.get("DATABASE_URL")
    if not raw_url:
        raise RuntimeError("DATABASE_URL precisa estar definida para acessar o banco")

    url = make_url(raw_url)
    if url.drivername not in {"postgresql", "postgresql+psycopg"}:
        raise ValueError("DATABASE_URL deve apontar para PostgreSQL com Psycopg 3")
    return url.set(drivername="postgresql+psycopg")
