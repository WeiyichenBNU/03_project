import argparse
import json
import runpy
from collections.abc import Callable
from hashlib import sha256
from itertools import cycle
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np

import project_skeleton as game

type State = tuple[np.ndarray, np.ndarray, np.ndarray]
type Point = tuple[int, int]
type Player = Callable[[State, int], Point]
type Judge = Callable[[State], tuple[bool, np.ndarray]]


def initial_state() -> State:
    rows, cols = game.NUM_OF_ROWS, game.NUM_OF_COLS
    return (
        np.zeros((rows, cols), dtype=int),
        np.random.random((rows, cols - 1)) < game.CONNECTIVITY_HORIZONTAL,
        np.random.random((rows - 1, cols)) < game.CONNECTIVITY_VERTICAL,
    )


def observed_player(
    path: Path, budget: float, tactics: bool, decisions: list
) -> Player:
    search = runpy.run_path(str(path))["best_move"]
    search.budget = budget
    search.tactics = tactics
    search.observe = decisions.append
    return search


def place(state: State, color: int, point: Point) -> None:
    board = state[0]
    if point not in zip(*np.nonzero(board == 0)):
        raise ValueError(f"Illegal move for {color}: {point!r}")
    board[point] = color


def outcome(state: State, judge: Judge, color: int) -> dict | None:
    finished, line = judge(state)
    if not finished:
        return None
    draw = np.all(line == -1)
    winner = 0 if draw else color
    return {
        "board_winner": winner,
        "competition_winner": winner or -1,
        "winning_line": [] if draw else line.astype(int).tolist(),
    }


def play_game(
    state: State, black: Player, white: Player, judge: Judge
) -> tuple[list, dict]:
    moves = []
    for color, player in cycle(((1, black), (-1, white))):
        start = perf_counter()
        point = player(state, color)
        elapsed = perf_counter() - start
        place(state, color, point)
        moves.append(
            {"color": color, "point": list(map(int, point)), "seconds": elapsed}
        )
        result = outcome(state, judge, color)
        if result is not None:
            return moves, result


def search_stats(observation: tuple) -> dict:
    decision, roots = observation
    children = [
        [int(row), int(col), int(visits), float(mean)]
        for (row, col), (visits, mean) in roots.items()
    ]
    return {
        "decision": decision,
        "simulations": sum(visits for _, _, visits, _ in children),
        "children": children,
    }


def record(black: Path, white: Path, seed: int, budget: float) -> dict:
    if not 0 < budget <= 5:
        raise ValueError(
            "Move budget must be greater than zero and at most five seconds"
        )
    np.random.seed(seed)
    state = initial_state()
    decisions = []
    black_player = observed_player(black, budget, False, decisions)
    white_player = observed_player(white, budget, True, decisions)
    moves, result = play_game(state, black_player, white_player, game.check_result)
    for move, observation in zip(moves, decisions, strict=True):
        move.update(search_stats(observation))
    return {
        "seed": seed,
        "size": list(state[0].shape),
        "horizontal_edges": state[1].tolist(),
        "vertical_edges": state[2].tolist(),
        "seconds_per_move": budget,
        "black": {
            "source": black.name,
            "sha256": sha256(black.read_bytes()).hexdigest(),
            "strategy": "pure UCT",
        },
        "white": {
            "source": white.name,
            "sha256": sha256(white.read_bytes()).hexdigest(),
            "strategy": "UCT + root tactics",
        },
        "moves": moves,
        "result": result,
    }


def replay(game_record: dict) -> dict:
    state = (
        np.zeros(game_record["size"], dtype=int),
        np.array(game_record["horizontal_edges"], dtype=bool),
        np.array(game_record["vertical_edges"], dtype=bool),
    )
    colors = cycle((1, -1))
    result = None
    for move in game_record["moves"]:
        color = next(colors)
        if result is not None or move["color"] != color:
            raise ValueError(f"Unexpected turn: {move}")
        place(state, color, tuple(move["point"]))
        result = outcome(state, game.check_result, color)
    if result is None or result != game_record["result"]:
        raise ValueError(f"Recorded outcome differs from replay: {result!r}")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Play or replay a headless course match."
    )
    commands = parser.add_subparsers(dest="action", required=True)
    play = commands.add_parser("play")
    play.add_argument("path", type=Path)
    play.add_argument("--seed", type=int, default=5002)
    play.add_argument("--budget", type=float, default=0.20)
    for color in ("black", "white"):
        play.add_argument(f"--{color}", type=Path, default=Path(game.__file__))
    commands.add_parser("replay").add_argument("path", type=Path)
    args = parser.parse_args()
    if args.action == "play":
        if args.path.exists():
            raise FileExistsError(args.path)
        match = record(args.black, args.white, args.seed, args.budget)
        result = replay(match)
        # Publish a complete replay without replacing a simultaneous recording.
        with TemporaryDirectory(dir=args.path.parent) as directory:
            staged = Path(directory) / "match.json"
            staged.write_text(json.dumps(match, separators=(",", ":")) + "\n")
            args.path.hardlink_to(staged)
    else:
        result = replay(json.loads(args.path.read_text()))
    print(json.dumps(result))


if __name__ == "__main__":
    main()
