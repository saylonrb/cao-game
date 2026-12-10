"""Ponto de entrada HTTP e Socket.IO do servidor."""

import os
from functools import lru_cache

import socketio
from fastapi import Depends, FastAPI, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import Engine, create_engine

from cao_backend.db import database_url
from cao_backend.domain import AppError
from cao_backend.security import RateLimiter
from cao_backend.services import SESSION_LIFETIME, Store

COOKIE_NAME = "cao_session"
LOCAL_ORIGIN = "http://127.0.0.1:5173"


class Credentials(BaseModel):
    nickname: str
    password: str


class RoomInput(BaseModel):
    display_name: str | None = None
    avatar: str = "raposa"
    allow_spectator_hands: bool = False
    allow_plus_two_on_plus_four: bool = False


class MemberInput(BaseModel):
    display_name: str
    avatar: str


class RoomSettings(BaseModel):
    allow_spectator_hands: bool
    allow_plus_two_on_plus_four: bool


@lru_cache(maxsize=1)
def _default_engine() -> Engine:
    return create_engine(database_url(), pool_pre_ping=True)


def create_api(engine: Engine | None = None) -> FastAPI:
    api = FastAPI(title="Caô! API", version="0.1.0")
    limiter = RateLimiter()

    def store() -> Store:
        return Store(engine if engine is not None else _default_engine())

    def origin() -> str:
        return os.environ.get("APP_ORIGIN", LOCAL_ORIGIN)

    def require_origin(request: Request) -> None:
        if request.headers.get("origin") != origin():
            raise AppError("ORIGEM_INVALIDA", "Origem da requisição não permitida.", 403)

    def current_account(request: Request) -> dict:
        return store().account_for_token(request.cookies.get(COOKIE_NAME))

    def limit_attempts(request: Request, action: str, maximum: int) -> None:
        client_ip = request.client.host if request.client else "desconhecido"
        if not limiter.allow(f"{action}:{client_ip}", maximum):
            raise AppError("MUITAS_TENTATIVAS", "Aguarde um minuto e tente novamente.", 429)

    def set_session_cookie(response: Response, token: str) -> None:
        response.set_cookie(
            COOKIE_NAME,
            token,
            max_age=int(SESSION_LIFETIME.total_seconds()),
            httponly=True,
            secure=origin().startswith("https://"),
            samesite="strict",
            path="/",
        )

    @api.exception_handler(AppError)
    async def app_error_handler(_request: Request, error: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=error.status,
            content={"code": error.code, "message": error.message},
        )

    @api.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @api.post("/api/accounts", status_code=201, dependencies=[Depends(require_origin)])
    def register(body: Credentials, request: Request, response: Response) -> dict:
        limit_attempts(request, "register", 10)
        account, token = store().register(body.nickname, body.password)
        set_session_cookie(response, token)
        return account

    @api.post("/api/sessions", dependencies=[Depends(require_origin)])
    def login(body: Credentials, request: Request, response: Response) -> dict:
        limit_attempts(request, "login", 20)
        account, token = store().login(body.nickname, body.password)
        set_session_cookie(response, token)
        return account

    @api.delete("/api/sessions/current", status_code=204, dependencies=[Depends(require_origin)])
    def logout(request: Request, response: Response) -> None:
        store().logout(request.cookies.get(COOKIE_NAME))
        response.delete_cookie(COOKIE_NAME, path="/", samesite="strict")

    @api.get("/api/me")
    def me(account: dict = Depends(current_account)) -> dict:
        return account

    @api.get("/api/rooms/mine")
    def my_rooms(account: dict = Depends(current_account)) -> list[dict]:
        return store().my_rooms(account)

    @api.post("/api/rooms", status_code=201, dependencies=[Depends(require_origin)])
    def create_room(
        body: RoomInput, request: Request, account: dict = Depends(current_account)
    ) -> dict:
        limit_attempts(request, "create_room", 10)
        return store().create_room(
            account,
            body.display_name or account["nickname"],
            body.avatar,
            body.allow_spectator_hands,
            body.allow_plus_two_on_plus_four,
        )

    @api.post("/api/rooms/{code}/members", dependencies=[Depends(require_origin)])
    def join_room(code: str, body: RoomInput, account: dict = Depends(current_account)) -> dict:
        return store().join_room(
            account, code, body.display_name or account["nickname"], body.avatar
        )

    @api.get("/api/rooms/{code}")
    def room(code: str, account: dict = Depends(current_account)) -> dict:
        return store().room(account, code)

    @api.get("/api/rooms/{code}/start-check")
    def start_check(code: str, account: dict = Depends(current_account)) -> dict:
        return store().check_start(account, code)

    @api.patch("/api/rooms/{code}/me", dependencies=[Depends(require_origin)])
    def update_member(
        code: str, body: MemberInput, account: dict = Depends(current_account)
    ) -> dict:
        return store().update_member(account, code, body.display_name, body.avatar)

    @api.patch("/api/rooms/{code}/settings", dependencies=[Depends(require_origin)])
    def update_settings(
        code: str, body: RoomSettings, account: dict = Depends(current_account)
    ) -> dict:
        return store().update_settings(
            account, code, body.allow_spectator_hands, body.allow_plus_two_on_plus_four
        )

    @api.delete("/api/rooms/{code}/me", status_code=204, dependencies=[Depends(require_origin)])
    def leave_room(code: str, account: dict = Depends(current_account)) -> None:
        store().leave_room(account, code)

    return api


api = create_api()
sio = socketio.AsyncServer(async_mode="asgi")
app = socketio.ASGIApp(sio, other_asgi_app=api)
