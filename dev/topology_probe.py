"""Time both MCTS arms on the same saved positions and validate their root classes."""

import argparse
import json
from collections.abc import Iterator
from pathlib import Path
from time import perf_counter

import numpy as np

from dev.arena import State, place, replay
from dev.reply_cases import Case
from dev.reply_search import _Search
from dev.topology_player import make_player

# Plies *already played* in the first recorded game. Each next move uses UCT.
PREFIX_LENGTHS = (0, 12, 24, 36, 41, 43)
BUDGET = 0.20


def mask(array: np.ndarray, cols: int) -> int:
    return sum(1 << (int(r) * cols + int(c)) for r, c in np.argwhere(array))


def positions(record: dict) -> Iterator[tuple[int, int, State, int]]:
    replay(record)
    rows, cols = record["size"]
    state = (
        np.zeros((rows, cols), dtype=int),
        np.array(record["horizontal_edges"], dtype=bool),
        np.array(record["vertical_edges"], dtype=bool),
    )
    case = Case(
        "first-match",
        "replay",
        rows,
        cols,
        mask(state[1], cols),
        mask(state[2], cols),
        0,
        0,
        1,
    )
    reference = _Search(case, threats=False, equiv=True)
    for ply, move in enumerate(record["moves"]):
        if ply in PREFIX_LENGTHS:
            black, white = mask(state[0] == 1, cols), mask(state[0] == -1, cols)
            empty = (1 << (rows * cols)) - 1 - (black | white)
            _, _, active = reference._features(black, white, empty)
            representatives, _ = reference._groups(empty, active)
            yield (
                ply,
                move["color"],
                (state[0].copy(), state[1], state[2]),
                representatives.bit_count(),
            )
        place(state, move["color"], tuple(move["point"]))


def probe(record: dict) -> dict:
    saved = list(positions(record))
    observations = []
    players = [
        make_player(merged, BUDGET, observations.append) for merged in (False, True)
    ]
    # Warm the two players on the same topology. The paired matches include cold setup.
    for player in players:
        np.random.seed(5002)
        player(saved[0][2], saved[0][1])
        observations.clear()
    measurements = []
    for repeat in range(4):
        for index, (ply, color, state, reps) in enumerate(saved):
            seed = 70000 + repeat * 100 + ply
            order = (0, 1) if (repeat + index) % 2 == 0 else (1, 0)
            for arm in order:
                np.random.seed(seed)
                start = perf_counter()
                point = players[arm](state, color)
                elapsed = perf_counter() - start
                obs = observations.pop()
                expected = reps if arm else int(np.count_nonzero(state[0] == 0))
                assert (
                    obs["decision"] == "uct" and obs["root_representatives"] == expected
                ), (ply, arm, expected, obs)
                measurements.append(
                    {
                        "after_plies": ply,
                        "color": color,
                        "repeat": repeat,
                        "seed": seed,
                        "merged": bool(arm),
                        "point": list(map(int, point)),
                        "seconds": elapsed,
                        **obs,
                    }
                )
    return {
        "seconds_per_move": BUDGET,
        "source_seed": record["seed"],
        "observations": measurements,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    record = json.loads(
        (Path(__file__).resolve().parents[1] / "games/first-match.json").read_text()
    )
    result = probe(record)
    args.output.write_text(json.dumps(result, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
