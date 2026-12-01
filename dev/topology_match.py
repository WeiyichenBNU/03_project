"""Play a color-swapped pair comparing UCT with and without topology grouping."""

import argparse
import json
from collections.abc import Iterator
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from dev import arena
from dev.topology_player import make_player


def describe(merged: bool) -> dict:
    return {
        "source": "dev/topology_player.py",
        "strategy": "merged" if merged else "baseline",
        "description": (
            "Tactical UCT with exact role-equivalent actions grouped at expansion"
            if merged
            else "Experimental control reproducing tactical UCT with all actions"
        ),
    }


def seeded_player(player: arena.Player, seeds: Iterator[int]) -> arena.Player:
    def play(state: arena.State, color: int) -> arena.Point:
        np.random.seed(next(seeds))
        return player(state, color)

    return play


def record_game(
    initial: arena.State, merged_black: bool, budget: float, turn_seeds: list[int]
) -> dict:
    observations = []
    seeds = iter(turn_seeds)
    black = seeded_player(make_player(merged_black, budget, observations.append), seeds)
    white = seeded_player(
        make_player(not merged_black, budget, observations.append), seeds
    )
    board, horizontal, vertical = initial
    state = board.copy(), horizontal, vertical
    moves, result = arena.play_game(state, black, white, arena.game.check_result)
    for ply, (move, observed) in enumerate(zip(moves, observations, strict=True)):
        move.update(observed)
        move["rng_seed"] = turn_seeds[ply]
    return {
        "size": list(board.shape),
        "horizontal_edges": horizontal.tolist(),
        "vertical_edges": vertical.tolist(),
        "black": describe(merged_black),
        "white": describe(not merged_black),
        "moves": moves,
        "result": result,
    }


def record_pair(seed: int, budget: float) -> dict:
    if not 0 < budget <= 5:
        raise ValueError(
            "Move budget must be greater than zero and at most five seconds"
        )
    np.random.seed(seed)
    initial = arena.initial_state()
    # Pair the search draws by color and turn number, even after trajectories diverge.
    turn_seeds = [
        int(np.random.SeedSequence([ply % 2, ply // 2, seed]).generate_state(1)[0])
        for ply in range(initial[0].size)
    ]
    merged_first = seed % 2 == 0
    games = []
    for merged_black in (merged_first, not merged_first):
        game = record_game(initial, merged_black, budget, turn_seeds)
        arena.replay(game)
        games.append(game)
    return {"seed": seed, "seconds_per_move": budget, "games": games}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("seed", type=int)
    parser.add_argument("output", type=Path)
    parser.add_argument("--budget", type=float, default=0.20)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    pair = record_pair(args.seed, args.budget)
    with TemporaryDirectory(dir=args.output.parent) as directory:
        staged = Path(directory) / "pair.json"
        staged.write_text(
            json.dumps(pair, separators=(",", ":")) + "\n", encoding="utf-8"
        )
        args.output.hardlink_to(staged)
    print(json.dumps([game["result"] for game in pair["games"]]))


if __name__ == "__main__":
    main()
