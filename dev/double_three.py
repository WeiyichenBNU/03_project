"""A four-ply certificate for a real double three. Run python -m dev.double_three."""

import json
from itertools import combinations

import numpy as np

import project_skeleton as game
from dev.arena import Point, State, initial_state, place

CROSSING = (8, 6)
# Alternate Black, White, ending with the Black crossing on ply nine.
PREFIX = ((7, 5), (2, 4), (9, 7), (2, 5), (7, 7), (2, 6), (9, 5), (2, 7), CROSSING)
# A Black extension and the two exact-five finishing points it creates.
FORKS = (((6, 4), (5, 3), (10, 8)), ((6, 8), (5, 9), (10, 4)))
WHITE_ROW = 2


def position(seed: int, restore_edge: bool) -> State:
    np.random.seed(seed)
    state = initial_state()
    if restore_edge:
        assert not state[1][2, 5]
        state[1][2, 5] = True
    for ply, point in enumerate(PREFIX):
        place(state, 1 if ply % 2 == 0 else -1, point)
        assert not game.check_result(state)[0]
    return state


def winning_line(state: State, color: int, *moves: Point) -> tuple[Point, ...]:
    """Course verdict after adding this color's stones to the fixed prefix."""
    board, horizontal, vertical = state
    board = board.copy()
    for point in moves:
        assert board[point] == 0
        board[point] = color
    finished, line = game.check_result((board, horizontal, vertical))
    if finished:
        assert len(line) == 5 and (board[tuple(line.T)] == color).all()
        return tuple((int(r), int(c)) for r, c in line)
    return ()


def demonstrate(seed: int, restore_edge: bool = False) -> dict:
    state = position(seed, restore_edge)
    board = state[0]
    legal = [(int(r), int(c)) for r, c in np.argwhere(board == 0)]
    result = {
        "seed": seed,
        "single_edge_restored": restore_edge,
        "edge_(2,5)-(2,6)": bool(state[1][2, 5]),
        "first_white_replies": len(legal),
    }

    # Both triples can extend to a four with two distinct exact-five finishes.
    for extension, *finishes in FORKS:
        assert not winning_line(state, 1, extension)
        for finish in finishes:
            line = winning_line(state, 1, extension, finish)
            assert {CROSSING, extension, finish} <= set(line)
    white_wins = [point for point in legal if winning_line(state, -1, point)]
    if white_wins:
        return result | {"verdict": "WHITE_WIN_IN_1_PLY", "win_points": white_wins}

    assert not any(winning_line(state, 1, point) for point in legal)
    # With just two new stones, each White five needs at least three original
    # White stones. Only row 2 has three collinear Whites. As a single extra
    # stone cannot win, BOTH new Whites must be on that row to win by ply 3.
    assert set(np.nonzero(board == -1)[0]) == {WHITE_ROW}
    row_points = [point for point in legal if point[0] == WHITE_ROW]
    white_pairs = {
        frozenset(pair)
        for pair in combinations(row_points, 2)
        if winning_line(state, -1, *pair)
    }

    count = 0
    first_reply_counts = [0] * len(FORKS)
    for first in legal:
        arm = next(i for i, fork in enumerate(FORKS) if first not in fork)
        extension, finish_a, finish_b = FORKS[arm]
        first_reply_counts[arm] += 1
        for second in legal:
            if second in (first, extension):
                continue
            # Check White's win before Black's continuation. Both prescribed
            # extensions are off row 2, so they cannot obstruct a winning pair.
            assert extension[0] != WHITE_ROW
            assert frozenset((first, second)) not in white_pairs
            finish = finish_b if second == finish_a else finish_a
            # Neither White stone occupies the chosen end. The certified
            # maximal Black run therefore has exactly the same five stones.
            assert finish not in (first, second)
            count += 1
    return result | {
        "verdict_at_2_plies": "UNKNOWN",
        "verdict": "BLACK_WIN_IN_4_PLIES",
        "white_reply_pairs": count,
        "black_extension_responses": list(zip(FORKS, first_reply_counts, strict=True)),
    }


if __name__ == "__main__":
    for parameters in ((5002, False), (5003, False), (5002, True)):
        print(json.dumps(demonstrate(*parameters)))
