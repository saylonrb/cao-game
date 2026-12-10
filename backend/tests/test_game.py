"""Cenários das regras do motor isolado de I2."""

from collections import Counter
from random import Random

import pytest

from cao_backend.domain import AppError
from cao_backend.game import (
    Card,
    Game,
    announce,
    denounce,
    draw,
    pass_after_draw,
    play,
    playable,
    settle_stack,
    standard_deck,
    start_game,
)

R = "vermelho"
B = "azul"
G = "verde"
Y = "amarelo"


def game(
    hands: dict[str, list[Card]],
    top: Card = Card("NUM", R, 5),
    draw_pile: list[Card] | None = None,
    plus_two_on_four: bool = False,
) -> Game:
    assert top.color is not None
    return Game(
        players=tuple(hands),
        hands=hands,
        draw_pile=draw_pile if draw_pile is not None else standard_deck(),
        discard=[top],
        current_index=0,
        active_color=top.color,
        allow_plus_two_on_plus_four=plus_two_on_four,
    )


def test_deck_has_approved_108_cards() -> None:
    deck = standard_deck()
    assert len(deck) == 108
    counts = Counter(deck)
    assert counts[Card("NUM", R, 0)] == 1
    assert counts[Card("NUM", R, 7)] == 2
    assert counts[Card("SKIP", R)] == 2
    assert counts[Card("REVERSE", R)] == 2
    assert counts[Card("DRAW2", R)] == 2
    assert counts[Card("WILD")] == counts[Card("DRAW4")] == 4


@pytest.mark.parametrize(
    "card",
    [Card("NUM", R, 1), Card("SKIP", B), Card("DRAW4")],
)
def test_valid_card_shapes(card: Card) -> None:
    assert card in standard_deck()


def test_invalid_card_shapes_are_rejected() -> None:
    for kind, color, number in (("NUM", None, 2), ("NUM", R, 10),
                                ("SKIP", R, 1), ("WILD", B, None)):
        with pytest.raises(ValueError):
            Card(kind, color, number)


def test_start_deals_seven_numeric_top_and_seed_is_reproducible() -> None:
    first = start_game(["a", "b", "c"], Random(42))
    second = start_game(["a", "b", "c"], Random(42))
    assert first == second
    assert all(len(hand) == 7 for hand in first.hands.values())
    assert first.discard[-1].kind == "NUM"
    assert len(first.draw_pile) == 86
    assert 0 <= first.current_index < 3
    with pytest.raises(AppError):
        start_game(["a", "a"], Random(1))


def test_matching_and_wilds() -> None:
    state = game({"a": [Card("NUM", R, 2)], "b": [Card("NUM", B, 7)]})
    assert playable(state, Card("NUM", R, 9))
    assert playable(state, Card("NUM", B, 5))
    assert playable(state, Card("WILD"))
    assert playable(state, Card("DRAW4"))
    assert not playable(state, Card("NUM", B, 9))
    with pytest.raises(AppError, match="cor"):
        play(state, "a", 0, B)
    assert len(state.hands["a"]) == 1


def test_common_draw_requires_no_play_and_allows_only_bought_card() -> None:
    state = game(
        {"a": [Card("NUM", B, 1), Card("NUM", G, 2)], "b": [Card("NUM", Y, 3)]},
        draw_pile=[Card("NUM", R, 9)],
    )
    bought = draw(state, "a", Random(1))
    assert bought == Card("NUM", R, 9)
    assert state.current_player == "a"
    with pytest.raises(AppError):
        draw(state, "a", Random(1))
    with pytest.raises(AppError):
        play(state, "a", 0)
    play(state, "a", 2)
    assert state.current_player == "b"


def test_common_draw_unplayable_passes_and_playable_may_be_declined() -> None:
    state = game(
        {"a": [Card("NUM", B, 1)], "b": [Card("NUM", R, 2)]},
        draw_pile=[Card("NUM", R, 9), Card("NUM", G, 7)],
    )
    draw(state, "a", Random(1))
    assert state.current_player == "b"
    assert len(state.hands["a"]) == 2
    play(state, "b", 0)
    assert state.finished

    state = game({"a": [Card("NUM", B, 1)], "b": [Card("NUM", G, 3)]},
                 draw_pile=[Card("NUM", R, 9)])
    draw(state, "a", Random(1))
    pass_after_draw(state, "a")
    assert state.current_player == "b"


def test_cannot_draw_with_playable_card_or_pass_before_drawing() -> None:
    state = game({"a": [Card("NUM", R, 2)], "b": [Card("NUM", G, 3)]})
    with pytest.raises(AppError) as error:
        draw(state, "a", Random(1))
    assert error.value.code == "COMPRA_INVALIDA"
    with pytest.raises(AppError):
        pass_after_draw(state, "a")
    with pytest.raises(AppError):
        play(state, "b", 0)


def test_skip_and_reverse_with_two_players() -> None:
    state = game({"a": [Card("SKIP", R), Card("REVERSE", R), Card("NUM", B, 1)],
                  "b": [Card("NUM", B, 2)]})
    play(state, "a", 0)
    assert state.current_player == "a"
    play(state, "a", 0)
    assert state.current_player == "a" and state.direction == -1


def test_reverse_changes_direction_with_three_players() -> None:
    state = game({"a": [Card("REVERSE", R), Card("NUM", B, 1)],
                  "b": [Card("NUM", B, 2)], "c": [Card("NUM", G, 3)]})
    play(state, "a", 0)
    assert state.current_player == "c" and state.direction == -1


@pytest.mark.parametrize(
    ("optional", "expected"),
    [(False, False), (True, True)],
)
def test_stack_rules_and_full_penalty(optional: bool, expected: bool) -> None:
    state = game(
        {"a": [Card("DRAW4"), Card("NUM", B, 1)],
         "b": [Card("DRAW2", G), Card("NUM", Y, 2)],
         "c": [Card("DRAW4"), Card("NUM", R, 3)]},
        plus_two_on_four=optional,
    )
    play(state, "a", 0, B)
    assert state.pending_draw == 4 and state.current_player == "b"
    assert playable(state, Card("DRAW2", G)) is expected
    assert playable(state, Card("DRAW4"))
    if optional:
        play(state, "b", 0)
        assert state.pending_draw == 6 and state.current_player == "c"
        play(state, "c", 0, Y)
        assert state.pending_draw == 10 and state.current_player == "a"
        assert settle_stack(state, "a", Random(2)) == 10
        assert len(state.hands["a"]) == 11
        assert state.current_player == "b"
    else:
        assert settle_stack(state, "b", Random(2)) == 4
        assert len(state.hands["b"]) == 6
        assert state.current_player == "c"


def test_draw_two_may_be_answered_by_draw_two_or_draw_four() -> None:
    state = game({"a": [Card("DRAW2", R), Card("NUM", B, 1)],
                  "b": [Card("DRAW2", B), Card("DRAW4"), Card("NUM", G, 2)]})
    play(state, "a", 0)
    assert playable(state, Card("DRAW2", B))
    assert playable(state, Card("DRAW4"))
    assert not playable(state, Card("NUM", R, 5))


def test_announce_denounce_once_and_independent_faults() -> None:
    state = game({"a": [Card("NUM", R, 1), Card("NUM", B, 2)],
                  "b": [Card("NUM", G, 3), Card("NUM", R, 2)]})
    announce(state, "a")
    play(state, "a", 0)
    assert not state.fault_players
    play(state, "b", 1)
    play(state, "a", 0)
    assert state.finished

    state = game({"a": [Card("NUM", R, 1), Card("NUM", B, 2)],
                  "b": [Card("NUM", G, 3), Card("NUM", R, 2)]})
    play(state, "a", 0)
    assert state.fault_players == {"a"}
    denounce(state, "b", "a", Random(2))
    assert len(state.hands["a"]) == 2
    with pytest.raises(AppError):
        denounce(state, "b", "a", Random(2))
    play(state, "b", 1)
    play(state, "a", 0)
    assert state.fault_players == {"a", "b"}
    denounce(state, "a", "b", Random(3))
    assert state.fault_players == {"a"}


def test_fault_expires_when_offender_plays_again() -> None:
    state = game({"a": [Card("NUM", R, 1), Card("NUM", R, 7)],
                  "b": [Card("NUM", R, 4), Card("NUM", R, 6), Card("NUM", G, 5)]})
    play(state, "a", 0)
    assert state.fault_players == {"a"}
    play(state, "b", 0)
    play(state, "a", 0)
    assert state.finished
    assert "a" not in state.fault_players


def test_denouncing_another_player_preserves_current_announcement() -> None:
    state = game({"a": [Card("NUM", B, 1)],
                  "b": [Card("NUM", R, 2), Card("NUM", G, 3)],
                  "c": [Card("NUM", B, 4)]}, draw_pile=[Card("NUM", Y, 9)])
    state.current_index = 1
    state.fault_players.add("a")
    announce(state, "b")
    denounce(state, "c", "a", Random(1))
    assert state.announced_for == "b"
    play(state, "b", 0)
    assert "b" not in state.fault_players


def test_draw_recycles_discard_then_adds_new_deck() -> None:
    state = game(
        {"a": [Card("NUM", B, 1)], "b": [Card("NUM", G, 2)]},
        top=Card("NUM", R, 5),
        draw_pile=[],
    )
    state.discard.insert(0, Card("NUM", Y, 9))
    assert draw(state, "a", Random(1)) == Card("NUM", Y, 9)
    assert state.discard == [Card("NUM", R, 5)]
    assert len(state.hands["a"]) == 2
    state.draw_pile.clear()
    assert len(state.draw_pile) == 0
    # A próxima compra obrigatória usa um novo conjunto, pois só resta a carta da mesa.
    state.current_index = 0
    state.pending_draw = 4
    state.pending_kind = "DRAW4"
    assert settle_stack(state, "a", Random(3)) == 4
    assert len(state.hands["a"]) == 6
    assert len(state.draw_pile) == 104


def test_winner_waits_for_stack_and_ranking_ties() -> None:
    state = game({"a": [Card("DRAW2", R)],
                  "b": [Card("DRAW2", B)],
                  "c": [Card("NUM", G, 2), Card("NUM", Y, 3)]})
    play(state, "a", 0)
    assert not state.finished
    play(state, "b", 0)
    assert not state.finished and state.pending_draw == 4
    settle_stack(state, "c", Random(1))
    assert state.winner == "a"
    assert [entry["position"] for entry in state.ranking] == [1, 2, 3]

    state = game({"a": [Card("DRAW2", R)],
                  "b": [Card("DRAW2", B)],
                  "c": [Card("DRAW2", G)]})
    play(state, "a", 0)
    play(state, "b", 0)
    play(state, "c", 0)
    settle_stack(state, "a", Random(1))
    assert state.winner == "b"
    assert state.ranking[1]["player"] == "c"
    assert state.ranking[1]["remaining"] == 0


def test_wild_requires_color_and_winner_blocks_later_actions() -> None:
    state = game({"a": [Card("WILD")], "b": [Card("NUM", B, 1)]})
    with pytest.raises(AppError) as error:
        play(state, "a", 0)
    assert error.value.code == "COR_INVALIDA"
    play(state, "a", 0, G)
    assert state.winner == "a" and state.active_color == G
    with pytest.raises(AppError):
        draw(state, "b", Random(1))


def test_ranking_shares_position_for_equal_remaining_counts() -> None:
    state = game({"a": [Card("NUM", R, 1)],
                  "b": [Card("NUM", B, 2), Card("NUM", G, 3)],
                  "c": [Card("NUM", Y, 4), Card("NUM", B, 6)],
                  "d": [Card("NUM", G, 7), Card("NUM", G, 8), Card("NUM", Y, 9)]})
    play(state, "a", 0)
    assert state.winner == "a"
    assert [(entry["remaining"], entry["position"]) for entry in state.ranking] == [
        (0, 1), (2, 2), (2, 2), (3, 4)
    ]
