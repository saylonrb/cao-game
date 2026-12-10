"""Regras puras de contas e lobby."""

import secrets
import unicodedata
from uuid import UUID

AVATARS = ("raposa", "gato", "sapo", "coruja")
ROOM_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
ROOM_CAPACITY = 10


class AppError(Exception):
    def __init__(self, code: str, message: str, status: int = 400) -> None:
        self.code = code
        self.message = message
        self.status = status
        super().__init__(message)


def normalize_nickname(value: str) -> tuple[str, str]:
    nickname = unicodedata.normalize("NFKC", value).strip()
    if not 3 <= len(nickname) <= 24 or not all(
        character.isalnum() or character in "_-" for character in nickname
    ):
        raise AppError(
            "APELIDO_INVALIDO",
            "Use de 3 a 24 letras, números, _ ou - no apelido.",
        )
    return nickname, nickname.casefold()


def validate_password(value: str) -> str:
    if not 10 <= len(value) <= 128:
        raise AppError("SENHA_INVALIDA", "A senha deve ter de 10 a 128 caracteres.")
    return value


def validate_display_name(value: str) -> str:
    name = " ".join(value.split())
    if not 1 <= len(name) <= 24 or not name.isprintable():
        raise AppError("NOME_INVALIDO", "Escolha um nome visível de 1 a 24 caracteres.")
    return name


def validate_avatar(value: str) -> str:
    if value not in AVATARS:
        raise AppError("AVATAR_INVALIDO", "Escolha um avatar disponível.")
    return value


def invite_code() -> str:
    return "".join(secrets.choice(ROOM_ALPHABET) for _ in range(10))


def validate_code(value: str) -> str:
    code = value.upper().strip()
    if len(code) != 10 or any(character not in ROOM_ALPHABET for character in code):
        raise AppError("CONVITE_INVALIDO", "Código de convite inválido.", 404)
    return code


def can_start(owner_id: UUID, account_id: UUID, phase: str, player_count: int) -> None:
    if owner_id != account_id:
        raise AppError("NAO_E_RESPONSAVEL", "Só o responsável pode iniciar.", 403)
    if phase != "LOBBY":
        raise AppError("FASE_INVALIDA", "A sala não está no lobby.", 409)
    if player_count < 2:
        raise AppError("JOGADORES_INSUFICIENTES", "São necessários dois jogadores.", 409)
