"""Motor de cartas determinístico e independente de rede e persistência."""

from dataclasses import dataclass, field
from random import Random
from typing import Literal

from cao_backend.domain import AppError

Color = Literal["vermelho", "amarelo", "verde", "azul"]
Kind = Literal["NUM", "SKIP", "REVERSE", "DRAW2", "WILD", "DRAW4"]
COLORS: tuple[Color, ...] = ("vermelho", "amarelo", "verde", "azul")
WILD_KINDS = ("WILD", "DRAW4")


@dataclass(frozen=True, slots=True)
class Card:
    kind: Kind
    color: Color | None = None
    number: int | None = None

    def __post_init__(self) -> None:
        if self.kind == "NUM":
            valid = self.color in COLORS and type(self.number) is int and 0 <= self.number <= 9
        elif self.kind in ("SKIP", "REVERSE", "DRAW2"):
            valid = self.color in COLORS and self.number is None
        elif self.kind in WILD_KINDS:
            valid = self.color is None and self.number is None
        else:
            valid = False
        if not valid:
            raise ValueError("Carta inválida para o baralho do Caô!")


@dataclass(slots=True)
class Game:
    players: tuple[str, ...]
    hands: dict[str, list[Card]]
    draw_pile: list[Card]
    discard: list[Card]
    current_index: int
    active_color: Color
    allow_plus_two_on_plus_four: bool = False
    direction: int = 1
    pending_draw: int = 0
    pending_kind: Kind | None = None
    drawn_player: str | None = None
    drawn_index: int | None = None
    announced_for: str | None = None
    fault_players: set[str] = field(default_factory=set)
    empty_order: list[str] = field(default_factory=list)
    winner: str | None = None
    ranking: list[dict] = field(default_factory=list)

    @property
    def current_player(self) -> str:
        return self.players[self.current_index]

    @property
    def finished(self) -> bool:
        return self.winner is not None


def standard_deck() -> list[Card]:
    """Composição aprovada em RF-24: 108 cartas."""
    deck: list[Card] = []
    for color in COLORS:
        deck.append(Card("NUM", color, 0))
        for number in range(1, 10):
            deck.extend((Card("NUM", color, number),) * 2)
        for kind in ("SKIP", "REVERSE", "DRAW2"):
            deck.extend((Card(kind, color),) * 2)
    deck.extend((Card("WILD"),) * 4)
    deck.extend((Card("DRAW4"),) * 4)
    return deck


def _require_turn(game: Game, player: str) -> None:
    if game.finished:
        raise AppError("PARTIDA_ENCERRADA", "A partida já terminou.", 409)
    if player != game.current_player:
        raise AppError("FORA_DA_VEZ", "Aguarde sua vez.", 409)


def _draw_cards(game: Game, count: int, rng: Random) -> list[Card]:
    cards: list[Card] = []
    while len(cards) < count:
        if not game.draw_pile:
            if len(game.discard) > 1:
                top = game.discard[-1]
                recycled = game.discard[:-1]
                rng.shuffle(recycled)
                game.draw_pile.extend(recycled)
                game.discard[:] = [top]
            if not game.draw_pile:
                fresh = standard_deck()
                rng.shuffle(fresh)
                game.draw_pile.extend(fresh)
        cards.append(game.draw_pile.pop())
    return cards


def start_game(
    players: list[str] | tuple[str, ...], rng: Random, allow_plus_two_on_plus_four: bool = False
) -> Game:
    if not 2 <= len(players) <= 10 or len(set(players)) != len(players):
        raise AppError("JOGADORES_INVALIDOS", "A partida exige de 2 a 10 jogadores distintos.")
    deck = standard_deck()
    rng.shuffle(deck)
    hands = {player: [deck.pop() for _ in range(7)] for player in players}
    effects: list[Card] = []
    first = deck.pop()
    while first.kind != "NUM":
        effects.append(first)
        first = deck.pop()
    deck.extend(effects)
    rng.shuffle(deck)
    assert first.color is not None
    return Game(
        players=tuple(players),
        hands=hands,
        draw_pile=deck,
        discard=[first],
        current_index=rng.randrange(len(players)),
        active_color=first.color,
        allow_plus_two_on_plus_four=allow_plus_two_on_plus_four,
    )


def playable(game: Game, card: Card) -> bool:
    if game.pending_draw:
        return card.kind == "DRAW4" or (
            card.kind == "DRAW2"
            and (game.pending_kind == "DRAW2" or game.allow_plus_two_on_plus_four)
        )
    top = game.discard[-1]
    return (
        card.kind in WILD_KINDS
        or card.color == game.active_color
        or (card.kind == "NUM" and top.kind == "NUM" and card.number == top.number)
        or (card.kind == top.kind and card.kind != "NUM")
    )


def announce(game: Game, player: str) -> None:
    _require_turn(game, player)
    if len(game.hands[player]) != 2 or game.drawn_player is not None:
        raise AppError("ANUNCIO_INVALIDO", "Anuncie antes de jogar a penúltima carta.", 409)
    game.announced_for = player


def _advance(game: Game, steps: int = 1) -> None:
    game.current_index = (game.current_index + steps * game.direction) % len(game.players)
    game.drawn_player = None
    game.drawn_index = None


def _finish_if_ready(game: Game) -> None:
    if game.pending_draw or not game.empty_order:
        return
    empties = [player for player in game.empty_order if not game.hands[player]]
    if not empties:
        game.empty_order.clear()
        return
    game.winner = empties[0]
    others = sorted(
        (player for player in game.players if player != game.winner),
        key=lambda player: len(game.hands[player]),
    )
    ranking = [{"player": game.winner, "remaining": 0, "position": 1}]
    previous_count: int | None = None
    previous_position = 0
    for index, player in enumerate(others, start=2):
        count = len(game.hands[player])
        position = previous_position if count == previous_count else index
        ranking.append({"player": player, "remaining": count, "position": position})
        previous_count, previous_position = count, position
    game.ranking = ranking


def play(game: Game, player: str, hand_index: int, color: Color | None = None) -> None:
    _require_turn(game, player)
    hand = game.hands[player]
    if not 0 <= hand_index < len(hand):
        raise AppError("CARTA_INVALIDA", "Carta não encontrada na mão.", 409)
    card = hand[hand_index]
    if game.drawn_player == player and hand_index != game.drawn_index:
        raise AppError("CARTA_INVALIDA", "Só a carta comprada pode ser jogada agora.", 409)
    if not playable(game, card):
        raise AppError("JOGADA_INVALIDA", "A carta não pode ser jogada agora.", 409)
    if card.kind in WILD_KINDS and color not in COLORS:
        raise AppError("COR_INVALIDA", "Escolha uma cor para a carta coringa.", 409)
    if card.kind not in WILD_KINDS and color is not None:
        raise AppError("COR_INVALIDA", "Esta carta não escolhe uma cor.", 409)

    game.fault_players.discard(player)
    if len(hand) == 2:
        if game.announced_for != player:
            game.fault_players.add(player)
        game.announced_for = None
    hand.pop(hand_index)
    game.discard.append(card)
    if card.kind in WILD_KINDS:
        assert color is not None
        game.active_color = color
    else:
        assert card.color is not None
        game.active_color = card.color
    if not hand and player not in game.empty_order:
        game.empty_order.append(player)
    game.drawn_player = None
    game.drawn_index = None

    if card.kind == "REVERSE":
        game.direction *= -1
        _advance(game, 2 if len(game.players) == 2 else 1)
    elif card.kind == "SKIP":
        _advance(game, 2)
    elif card.kind in ("DRAW2", "DRAW4"):
        game.pending_draw += 2 if card.kind == "DRAW2" else 4
        game.pending_kind = card.kind
        _advance(game)
    else:
        _advance(game)
    _finish_if_ready(game)


def draw(game: Game, player: str, rng: Random) -> Card:
    _require_turn(game, player)
    if game.pending_draw or game.drawn_player is not None:
        raise AppError("COMPRA_INVALIDA", "Esta compra não está disponível.", 409)
    if any(playable(game, card) for card in game.hands[player]):
        raise AppError("COMPRA_INVALIDA", "Você ainda tem uma carta jogável.", 409)
    game.announced_for = None
    card = _draw_cards(game, 1, rng)[0]
    game.hands[player].append(card)
    if playable(game, card):
        game.drawn_player = player
        game.drawn_index = len(game.hands[player]) - 1
    else:
        _advance(game)
    return card


def pass_after_draw(game: Game, player: str) -> None:
    _require_turn(game, player)
    if game.drawn_player != player:
        raise AppError("PASSE_INVALIDO", "Compre antes de passar a vez.", 409)
    _advance(game)


def settle_stack(game: Game, player: str, rng: Random) -> int:
    _require_turn(game, player)
    if not game.pending_draw:
        raise AppError("PILHA_INEXISTENTE", "Não há pilha de compra.", 409)
    count = game.pending_draw
    game.hands[player].extend(_draw_cards(game, count, rng))
    game.pending_draw = 0
    game.pending_kind = None
    game.announced_for = None
    _advance(game)
    _finish_if_ready(game)
    return count


def denounce(game: Game, player: str, offender: str, rng: Random) -> None:
    if game.finished or player not in game.players or offender not in game.fault_players:
        raise AppError("DENUNCIA_INVALIDA", "Não há falta aberta para denunciar.", 409)
    if player == offender:
        raise AppError("DENUNCIA_INVALIDA", "Você não pode denunciar sua própria falta.", 409)
    game.hands[offender].extend(_draw_cards(game, 1, rng))
    game.fault_players.remove(offender)
    if game.announced_for == offender:
        game.announced_for = None
