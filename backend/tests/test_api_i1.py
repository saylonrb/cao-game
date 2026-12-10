"""Fluxos HTTP de contas e lobby contra PostgreSQL de teste."""

import asyncio
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine, text

from cao_backend.app import LOCAL_ORIGIN, create_api
from cao_backend.db import database_url
from cao_backend.domain import AppError
from cao_backend.services import Store


@pytest.fixture(scope="module")
def test_engine():
    test_url = os.environ.get("TEST_DATABASE_URL")
    if not test_url:
        pytest.skip("TEST_DATABASE_URL não configurada")
    previous_url = os.environ.get("DATABASE_URL")
    os.environ["DATABASE_URL"] = test_url
    url = database_url()
    if not url.database or not url.database.endswith("_test"):
        pytest.fail("Os testes HTTP exigem um banco com nome terminado em _test")
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    command.upgrade(config, "head")
    engine = create_engine(url)
    try:
        yield engine
    finally:
        engine.dispose()
        command.downgrade(config, "base")
        if previous_url is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = previous_url


@pytest.fixture
def store(test_engine) -> Store:
    with test_engine.begin() as connection:
        connection.execute(text("TRUNCATE room_members, rooms, sessions, accounts CASCADE"))
    return Store(test_engine)


async def signup(client: AsyncClient, nickname: str) -> dict:
    response = await client.post(
        "/api/accounts", json={"nickname": nickname, "password": "senha-longa-de-teste"}
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_account_session_and_origin(store: Store) -> None:
    async def scenario() -> None:
        api = create_api(store.engine)
        async with AsyncClient(transport=ASGITransport(app=api), base_url="http://test") as unsafe:
            denied = await unsafe.post(
                "/api/accounts", json={"nickname": "Alice", "password": "senha-longa-de-teste"}
            )
            assert denied.status_code == 403
        async with AsyncClient(
            transport=ASGITransport(app=api),
            base_url="http://test",
            headers={"origin": LOCAL_ORIGIN},
        ) as client:
            registration = await client.post(
                "/api/accounts", json={"nickname": "Alice", "password": "senha-longa-de-teste"}
            )
            assert registration.status_code == 201
            account = registration.json()
            assert account["matches_played"] == account["wins"] == 0
            cookie = client.cookies.get("cao_session")
            assert cookie
            cookie_header = registration.headers["set-cookie"]
            assert "HttpOnly" in cookie_header
            assert "SameSite=strict" in cookie_header
            assert "Max-Age=604800" in cookie_header
            current = await client.get("/api/me")
            assert current.json()["nickname"] == "Alice"
            duplicate = await client.post(
                "/api/accounts",
                json={"nickname": "ＡＬＩＣＥ", "password": "senha-longa-de-teste"},
            )
            assert duplicate.status_code == 409
            assert duplicate.json()["code"] == "APELIDO_OCUPADO"
            logout = await client.delete("/api/sessions/current")
            assert logout.status_code == 204
            assert (await client.get("/api/me")).status_code == 401
            wrong = await client.post(
                "/api/sessions", json={"nickname": "Alice", "password": "outra-senha"}
            )
            assert wrong.status_code == 401
            login = await client.post(
                "/api/sessions",
                json={"nickname": "alice", "password": "senha-longa-de-teste"},
            )
            assert login.status_code == 200
            assert login.json()["id"] == account["id"]
            with store.engine.begin() as connection:
                connection.execute(
                    text("UPDATE sessions SET expires_at = now() - interval '1 second'")
                )
            assert (await client.get("/api/me")).status_code == 401

    asyncio.run(scenario())
    with store.engine.connect() as connection:
        stored_hash = connection.execute(text("SELECT password_hash FROM accounts")).scalar_one()
    assert stored_hash.startswith("$argon2id$")


def test_room_lobby_permissions_and_lifecycle(store: Store) -> None:
    async def scenario() -> None:
        api = create_api(store.engine)
        transport = ASGITransport(app=api)
        async with (
            AsyncClient(
                transport=transport, base_url="http://test", headers={"origin": LOCAL_ORIGIN}
            ) as owner,
            AsyncClient(
                transport=transport, base_url="http://test", headers={"origin": LOCAL_ORIGIN}
            ) as guest,
            AsyncClient(
                transport=transport, base_url="http://test", headers={"origin": LOCAL_ORIGIN}
            ) as outsider,
        ):
            owner_account = await signup(owner, "Criador")
            guest_account = await signup(guest, "Convidado")
            await signup(outsider, "Terceiro")
            created = await owner.post(
                "/api/rooms",
                json={"display_name": "Mesa Um", "avatar": "sapo", "allow_spectator_hands": True},
            )
            assert created.status_code == 201, created.text
            code = created.json()["code"]
            assert len(code) == 10
            assert created.json()["owner_id"] == owner_account["id"]
            assert not created.json()["can_start"]
            assert (await outsider.get(f"/api/rooms/{code}")).status_code == 403
            assert (await owner.get(f"/api/rooms/{code}/start-check")).status_code == 409
            joined = await guest.post(
                f"/api/rooms/{code.lower()}/members",
                json={"display_name": "Amigo", "avatar": "coruja"},
            )
            assert joined.status_code == 200
            assert len(joined.json()["members"]) == 2
            assert (await guest.get(f"/api/rooms/{code}/start-check")).status_code == 403
            assert (await owner.get(f"/api/rooms/{code}/start-check")).json() == {"eligible": True}
            denied = await guest.patch(
                f"/api/rooms/{code}/settings",
                json={"allow_spectator_hands": False, "allow_plus_two_on_plus_four": True},
            )
            assert denied.status_code == 403
            updated = await owner.patch(
                f"/api/rooms/{code}/settings",
                json={"allow_spectator_hands": False, "allow_plus_two_on_plus_four": True},
            )
            assert updated.json()["allow_plus_two_on_plus_four"]
            named = await guest.patch(
                f"/api/rooms/{code}/me", json={"display_name": "Amigo Novo", "avatar": "gato"}
            )
            assert named.json()["members"][1]["display_name"] == "Amigo Novo"
            with store.engine.begin() as connection:
                connection.execute(
                    text("UPDATE rooms SET phase = 'EM_JOGO' WHERE code = :code"), {"code": code}
                )
            blocked_name = await guest.patch(
                f"/api/rooms/{code}/me", json={"display_name": "Outro Nome", "avatar": "sapo"}
            )
            assert blocked_name.status_code == 409
            assert blocked_name.json()["code"] == "FASE_INVALIDA"
            with store.engine.begin() as connection:
                connection.execute(
                    text("UPDATE rooms SET phase = 'LOBBY' WHERE code = :code"), {"code": code}
                )
            assert (await owner.delete(f"/api/rooms/{code}/me")).status_code == 204
            transferred = await guest.get(f"/api/rooms/{code}")
            assert transferred.json()["owner_id"] == guest_account["id"]
            assert (await guest.delete(f"/api/rooms/{code}/me")).status_code == 204
            closed = await outsider.post(
                f"/api/rooms/{code}/members", json={"display_name": "Terceiro", "avatar": "sapo"}
            )
            assert closed.status_code == 404

    asyncio.run(scenario())


def test_concurrent_join_keeps_total_at_ten(store: Store) -> None:
    accounts = [
        store.register(f"Pessoa{index:02d}", "senha-longa-de-teste")[0] for index in range(11)
    ]
    code = store.create_room(accounts[0], "Mesa", "sapo", False, False)["code"]

    def join(account: dict) -> str:
        try:
            store.join_room(account, code, account["nickname"], "raposa")
        except AppError as error:
            return error.code
        return "ENTROU"

    with ThreadPoolExecutor(max_workers=10) as executor:
        results = list(executor.map(join, accounts[1:]))
    assert results.count("ENTROU") == 9
    assert results.count("SALA_CHEIA") == 1
    assert len(store.room(accounts[0], code)["members"]) == 10
