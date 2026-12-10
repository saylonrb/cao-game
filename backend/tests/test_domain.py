"""Regras puras e controles locais de I1."""

from uuid import uuid4

import pytest

from cao_backend.domain import AppError, can_start, normalize_nickname, validate_avatar
from cao_backend.security import RateLimiter, hash_password, token_digest, verify_password


def test_nickname_normalizes_case_and_width() -> None:
    assert normalize_nickname("  Ｊogador  ") == ("Jogador", "jogador")
    with pytest.raises(AppError, match="apelido"):
        normalize_nickname("nome com espaço")


def test_password_hash_and_session_digest_do_not_reveal_secrets() -> None:
    encoded = hash_password("senha-longa-de-teste")
    assert encoded.startswith("$argon2id$")
    assert verify_password(encoded, "senha-longa-de-teste")
    assert not verify_password(encoded, "senha-incorreta")
    assert token_digest("token-de-teste") != "token-de-teste"


def test_only_owner_with_two_players_can_start() -> None:
    owner, other = uuid4(), uuid4()
    with pytest.raises(AppError) as non_owner:
        can_start(owner, other, "LOBBY", 2)
    assert non_owner.value.code == "NAO_E_RESPONSAVEL"
    with pytest.raises(AppError) as one_player:
        can_start(owner, owner, "LOBBY", 1)
    assert one_player.value.code == "JOGADORES_INSUFICIENTES"
    can_start(owner, owner, "LOBBY", 2)


def test_avatar_and_rate_limit() -> None:
    assert validate_avatar("sapo") == "sapo"
    with pytest.raises(AppError):
        validate_avatar("desconhecido")
    limiter = RateLimiter()
    assert limiter.allow("login:ip", 2, now=0)
    assert limiter.allow("login:ip", 2, now=1)
    assert not limiter.allow("login:ip", 2, now=2)
    assert limiter.allow("login:ip", 2, now=60)
