"""Operações transacionais de contas, sessões e salas."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError

from cao_backend.domain import (
    ROOM_CAPACITY,
    AppError,
    can_start,
    invite_code,
    normalize_nickname,
    validate_avatar,
    validate_code,
    validate_display_name,
    validate_password,
)
from cao_backend.security import (
    hash_password,
    needs_rehash,
    new_session_token,
    token_digest,
    verify_password,
)

SESSION_LIFETIME = timedelta(days=7)


def _is_unique_violation(error: IntegrityError) -> bool:
    return getattr(error.orig, "sqlstate", None) == "23505"


def _public_account(row: dict) -> dict:
    return {
        "id": str(row["id"]),
        "nickname": row["nickname"],
        "matches_played": row["matches_played"],
        "wins": row["wins"],
    }


class Store:
    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    def register(self, nickname_value: str, password_value: str) -> tuple[dict, str]:
        nickname, nickname_key = normalize_nickname(nickname_value)
        password_hash = hash_password(validate_password(password_value))
        account_id = uuid4()
        token = new_session_token()
        try:
            with self.engine.begin() as connection:
                connection.execute(
                    text(
                        "INSERT INTO accounts (id, nickname, nickname_key, password_hash) "
                        "VALUES (:id, :nickname, :nickname_key, :password_hash)"
                    ),
                    {
                        "id": account_id,
                        "nickname": nickname,
                        "nickname_key": nickname_key,
                        "password_hash": password_hash,
                    },
                )
                self._insert_session(connection, account_id, token)
        except IntegrityError as error:
            if _is_unique_violation(error):
                raise AppError("APELIDO_OCUPADO", "Este apelido já está em uso.", 409) from error
            raise
        return {"id": str(account_id), "nickname": nickname, "matches_played": 0, "wins": 0}, token

    def login(self, nickname_value: str, password: str) -> tuple[dict, str]:
        try:
            _, nickname_key = normalize_nickname(nickname_value)
        except AppError:
            nickname_key = ""
        with self.engine.connect() as connection:
            row = (
                connection.execute(
                    text("SELECT * FROM accounts WHERE nickname_key = :key"), {"key": nickname_key}
                )
                .mappings()
                .first()
            )
        account = dict(row) if row else None
        if not verify_password(account["password_hash"] if account else None, password):
            raise AppError("CREDENCIAIS_INVALIDAS", "Apelido ou senha incorretos.", 401)

        assert account is not None
        token = new_session_token()
        with self.engine.begin() as connection:
            if needs_rehash(account["password_hash"]):
                connection.execute(
                    text("UPDATE accounts SET password_hash = :hash WHERE id = :id"),
                    {"hash": hash_password(password), "id": account["id"]},
                )
            self._insert_session(connection, account["id"], token)
        return _public_account(account), token

    @staticmethod
    def _insert_session(connection, account_id: UUID, token: str) -> None:
        connection.execute(
            text(
                "INSERT INTO sessions (token_hash, account_id, expires_at) "
                "VALUES (:token_hash, :account_id, :expires_at)"
            ),
            {
                "token_hash": token_digest(token),
                "account_id": account_id,
                "expires_at": datetime.now(UTC) + SESSION_LIFETIME,
            },
        )

    def account_for_token(self, token: str | None) -> dict:
        if not token:
            raise AppError("SESSAO_INVALIDA", "Entre na conta para continuar.", 401)
        with self.engine.connect() as connection:
            row = (
                connection.execute(
                    text(
                        "SELECT a.id, a.nickname, a.matches_played, a.wins "
                        "FROM sessions s JOIN accounts a ON a.id = s.account_id "
                        "WHERE s.token_hash = :hash AND s.expires_at > now()"
                    ),
                    {"hash": token_digest(token)},
                )
                .mappings()
                .first()
            )
        if not row:
            raise AppError("SESSAO_INVALIDA", "Sessão expirada ou inválida.", 401)
        return _public_account(dict(row))

    def logout(self, token: str | None) -> None:
        if token:
            with self.engine.begin() as connection:
                connection.execute(
                    text("DELETE FROM sessions WHERE token_hash = :hash"),
                    {"hash": token_digest(token)},
                )

    def create_room(
        self,
        account: dict,
        display_name: str,
        avatar: str,
        allow_spectator_hands: bool,
        allow_plus_two_on_plus_four: bool,
    ) -> dict:
        name = validate_display_name(display_name)
        chosen_avatar = validate_avatar(avatar)
        account_id = UUID(account["id"])
        for _ in range(3):
            code = invite_code()
            room_id = uuid4()
            try:
                with self.engine.begin() as connection:
                    connection.execute(
                        text(
                            "INSERT INTO rooms "
                            "(id, code, owner_id, allow_spectator_hands, "
                            "allow_plus_two_on_plus_four) "
                            "VALUES (:id, :code, :owner_id, :hands, :stack)"
                        ),
                        {
                            "id": room_id,
                            "code": code,
                            "owner_id": account_id,
                            "hands": allow_spectator_hands,
                            "stack": allow_plus_two_on_plus_four,
                        },
                    )
                    connection.execute(
                        text(
                            "INSERT INTO room_members "
                            "(room_id, account_id, display_name, avatar) "
                            "VALUES (:room_id, :account_id, :name, :avatar)"
                        ),
                        {
                            "room_id": room_id,
                            "account_id": account_id,
                            "name": name,
                            "avatar": chosen_avatar,
                        },
                    )
            except IntegrityError as error:
                if _is_unique_violation(error):
                    continue
                raise
            return self.room(account, code)
        raise AppError("CONVITE_INDISPONIVEL", "Tente criar a sala novamente.", 503)

    def join_room(self, account: dict, raw_code: str, display_name: str, avatar: str) -> dict:
        code = validate_code(raw_code)
        name = validate_display_name(display_name)
        chosen_avatar = validate_avatar(avatar)
        account_id = UUID(account["id"])
        with self.engine.begin() as connection:
            room = (
                connection.execute(
                    text("SELECT id, phase FROM rooms WHERE code = :code FOR UPDATE"),
                    {"code": code},
                )
                .mappings()
                .first()
            )
            if not room or room["phase"] == "ENCERRADA":
                raise AppError("SALA_INEXISTENTE", "Sala não encontrada ou encerrada.", 404)
            existing = connection.execute(
                text(
                    "SELECT 1 FROM room_members WHERE room_id = :room_id "
                    "AND account_id = :account_id"
                ),
                {"room_id": room["id"], "account_id": account_id},
            ).first()
            if not existing:
                count = connection.execute(
                    text("SELECT count(*) FROM room_members WHERE room_id = :room_id"),
                    {"room_id": room["id"]},
                ).scalar_one()
                if count >= ROOM_CAPACITY:
                    raise AppError("SALA_CHEIA", "A sala está cheia (10 pessoas).", 409)
                connection.execute(
                    text(
                        "INSERT INTO room_members "
                        "(room_id, account_id, display_name, avatar, role) "
                        "VALUES (:room_id, :account_id, :name, :avatar, :role)"
                    ),
                    {
                        "room_id": room["id"],
                        "account_id": account_id,
                        "name": name,
                        "avatar": chosen_avatar,
                        "role": "PLAYER" if room["phase"] == "LOBBY" else "SPECTATOR",
                    },
                )
                connection.execute(
                    text("UPDATE rooms SET version = version + 1 WHERE id = :id"),
                    {"id": room["id"]},
                )
        return self.room(account, code)

    def room(self, account: dict, raw_code: str) -> dict:
        code = validate_code(raw_code)
        with self.engine.connect() as connection:
            room = (
                connection.execute(text("SELECT * FROM rooms WHERE code = :code"), {"code": code})
                .mappings()
                .first()
            )
            if not room:
                raise AppError("SALA_INEXISTENTE", "Sala não encontrada.", 404)
            members = (
                connection.execute(
                    text(
                        "SELECT m.account_id, m.display_name, m.avatar, m.role, "
                        "a.matches_played, a.wins FROM room_members m "
                        "JOIN accounts a ON a.id = m.account_id "
                        "WHERE m.room_id = :room_id ORDER BY m.joined_at, m.account_id"
                    ),
                    {"room_id": room["id"]},
                )
                .mappings()
                .all()
            )
        member_list = [dict(member) for member in members]
        if UUID(account["id"]) not in {member["account_id"] for member in member_list}:
            raise AppError("ACESSO_NEGADO", "Você não participa desta sala.", 403)
        players = sum(member["role"] == "PLAYER" for member in member_list)
        return {
            "code": room["code"],
            "phase": room["phase"],
            "owner_id": str(room["owner_id"]),
            "version": room["version"],
            "allow_spectator_hands": room["allow_spectator_hands"],
            "allow_plus_two_on_plus_four": room["allow_plus_two_on_plus_four"],
            "can_start": room["owner_id"] == UUID(account["id"])
            and room["phase"] == "LOBBY"
            and players >= 2,
            "members": [
                {
                    "account_id": str(member["account_id"]),
                    "display_name": member["display_name"],
                    "avatar": member["avatar"],
                    "role": member["role"],
                    "matches_played": member["matches_played"],
                    "wins": member["wins"],
                }
                for member in member_list
            ],
        }

    def check_start(self, account: dict, raw_code: str) -> dict:
        room = self.room(account, raw_code)
        can_start(
            UUID(room["owner_id"]),
            UUID(account["id"]),
            room["phase"],
            sum(member["role"] == "PLAYER" for member in room["members"]),
        )
        return {"eligible": True}

    def update_member(self, account: dict, raw_code: str, display_name: str, avatar: str) -> dict:
        code = validate_code(raw_code)
        name = validate_display_name(display_name)
        chosen_avatar = validate_avatar(avatar)
        with self.engine.begin() as connection:
            room = (
                connection.execute(
                    text("SELECT id, phase FROM rooms WHERE code = :code FOR UPDATE"),
                    {"code": code},
                )
                .mappings()
                .first()
            )
            if not room or room["phase"] == "ENCERRADA":
                raise AppError("SALA_INEXISTENTE", "Sala não encontrada ou encerrada.", 404)
            if room["phase"] != "LOBBY":
                raise AppError("FASE_INVALIDA", "Nome e avatar só mudam no lobby.", 409)
            result = connection.execute(
                text(
                    "UPDATE room_members SET display_name = :name, avatar = :avatar "
                    "WHERE room_id = :room_id AND account_id = :account_id"
                ),
                {
                    "name": name,
                    "avatar": chosen_avatar,
                    "room_id": room["id"],
                    "account_id": UUID(account["id"]),
                },
            )
            if result.rowcount != 1:
                raise AppError("ACESSO_NEGADO", "Você não participa desta sala.", 403)
            connection.execute(
                text("UPDATE rooms SET version = version + 1 WHERE id = :id"), {"id": room["id"]}
            )
        return self.room(account, code)

    def update_settings(
        self,
        account: dict,
        raw_code: str,
        allow_spectator_hands: bool,
        allow_plus_two_on_plus_four: bool,
    ) -> dict:
        code = validate_code(raw_code)
        with self.engine.begin() as connection:
            room = (
                connection.execute(
                    text("SELECT id, owner_id, phase FROM rooms WHERE code = :code FOR UPDATE"),
                    {"code": code},
                )
                .mappings()
                .first()
            )
            if not room or room["phase"] == "ENCERRADA":
                raise AppError("SALA_INEXISTENTE", "Sala não encontrada ou encerrada.", 404)
            if room["owner_id"] != UUID(account["id"]):
                raise AppError("NAO_E_RESPONSAVEL", "Só o responsável altera as opções.", 403)
            if room["phase"] != "LOBBY":
                raise AppError("FASE_INVALIDA", "As opções só mudam no lobby.", 409)
            connection.execute(
                text(
                    "UPDATE rooms SET allow_spectator_hands = :hands, "
                    "allow_plus_two_on_plus_four = :stack, version = version + 1 WHERE id = :id"
                ),
                {
                    "hands": allow_spectator_hands,
                    "stack": allow_plus_two_on_plus_four,
                    "id": room["id"],
                },
            )
        return self.room(account, code)

    def leave_room(self, account: dict, raw_code: str) -> None:
        code = validate_code(raw_code)
        account_id = UUID(account["id"])
        with self.engine.begin() as connection:
            room = (
                connection.execute(
                    text("SELECT id, owner_id, phase FROM rooms WHERE code = :code FOR UPDATE"),
                    {"code": code},
                )
                .mappings()
                .first()
            )
            if not room or room["phase"] == "ENCERRADA":
                raise AppError("SALA_INEXISTENTE", "Sala não encontrada ou encerrada.", 404)
            result = connection.execute(
                text(
                    "DELETE FROM room_members WHERE room_id = :room_id AND account_id = :account_id"
                ),
                {"room_id": room["id"], "account_id": account_id},
            )
            if result.rowcount != 1:
                raise AppError("ACESSO_NEGADO", "Você não participa desta sala.", 403)
            next_player = connection.execute(
                text(
                    "SELECT account_id FROM room_members WHERE room_id = :room_id "
                    "AND role = 'PLAYER' ORDER BY joined_at, account_id LIMIT 1"
                ),
                {"room_id": room["id"]},
            ).scalar_one_or_none()
            if next_player is None:
                connection.execute(
                    text(
                        "UPDATE rooms SET phase = 'ENCERRADA', closed_at = now(), "
                        "version = version + 1 WHERE id = :id"
                    ),
                    {"id": room["id"]},
                )
            else:
                owner = next_player if room["owner_id"] == account_id else room["owner_id"]
                connection.execute(
                    text(
                        "UPDATE rooms SET owner_id = :owner, version = version + 1 WHERE id = :id"
                    ),
                    {"owner": owner, "id": room["id"]},
                )

    def my_rooms(self, account: dict) -> list[dict]:
        with self.engine.connect() as connection:
            rows = (
                connection.execute(
                    text(
                        "SELECT r.code, r.phase FROM rooms r "
                        "JOIN room_members m ON m.room_id = r.id "
                        "WHERE m.account_id = :account_id AND r.phase <> 'ENCERRADA' "
                        "ORDER BY r.created_at DESC"
                    ),
                    {"account_id": UUID(account["id"])},
                )
                .mappings()
                .all()
            )
        return [dict(row) for row in rows]
