"""Probe gomoku.best_move with a hard iteration cap instead of a wall-clock cap.

The course player decides by time, which makes repeated runs of the same
position choose different moves.  Research comparisons need a fixed amount of
search instead.  This module rewrites the source of ``gomoku.best_move`` in
memory: it removes the deadline and early-stop exits, and stops the root loop
after ``iteration_limit`` iterations.  The course file is not modified.

Usage:
    uv run --locked python -m dev.iteration_probe
    uv run --locked python -m dev.iteration_probe --limits 64 256 1024 8192
"""

from __future__ import annotations

import argparse
import inspect
import json
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, Callable

import numpy as np  # pyright: ignore[reportMissingImports]

import gomoku
from dev import arena

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_LIMITS = (16, 32, 64, 128, 256, 512, 1024, 2048, 4096, 8192)

# label, game record relative to ROOT, number of moves already played
DEFAULT_CASES = (
    (
        "2026-b13",
        "candidates/results/2026-12-03/three-way-spread/games/"
        "yPeng-black-vs-kWang-white-s2026.json",
        12,
    ),
    (
        "2026-b33",
        "candidates/results/2026-12-03/three-way-spread/games/"
        "yPeng-black-vs-kWang-white-s2026.json",
        32,
    ),
    (
        "79-w72",
        "candidates/results/2026-12-03/three-way-spread/games/"
        "kWang-black-vs-yPeng-white-s79.json",
        71,
    ),
    (
        "42-b21",
        "candidates/results/2026-12-03/three-way-spread/games/"
        "yPeng-black-vs-kWang-white-s42.json",
        20,
    ),
    (
        "7101-b13",
        "candidates/results/2026-12-03/seed10/games/"
        "yPeng-black-vs-zhZhang-white-s7101.json",
        12,
    ),
    (
        "7102-w60",
        "candidates/results/2026-12-03/seed10/games/"
        "zhZhang-black-vs-yPeng-white-s7102.json",
        60,
    ),
)


def _fixed_best_move(iteration_limit: int) -> Callable[[Any, int], Any]:
    """Compile a copy of best_move whose root loop has a hard iteration cap."""
    source = inspect.getsource(gomoku.best_move)
    replacements = (
        ("deadline = t_start + time_budget", "deadline = float('inf')"),
        (
            "while root.status == 0:",
            "while root.status == 0 and iters < iteration_limit:",
        ),
        (
            "if iters >= 384 and len(root.valid_idxs) >= 2:",
            "if False and iters >= 384 and len(root.valid_idxs) >= 2:",
        ),
        ("if now >= deadline:", "if False and now >= deadline:"),
    )
    for old, new in replacements:
        if old not in source:
            raise RuntimeError(f"best_move source no longer contains: {old!r}")
        source = source.replace(old, new, 1)
    namespace: dict[str, Any] = dict(gomoku.__dict__)
    namespace["iteration_limit"] = iteration_limit
    exec(compile(source, "<iteration_probe best_move>", "exec"), namespace)
    return namespace["best_move"]


def _load_case(path: Path, moves_played: int) -> tuple[dict[str, Any], Any, int]:
    record = json.loads(path.read_text())
    moves = record["moves"]
    if not 0 <= moves_played < len(moves):
        raise ValueError(f"{path}: no move at index {moves_played}")
    np.random.seed(record["seed"])
    state = arena.initial_state()
    for move in moves[:moves_played]:
        arena.place(state, move["color"], tuple(move["point"]))
    return record, state, moves[moves_played]["color"]


def probe(
    cases: tuple[tuple[str, str, int], ...],
    limits: tuple[int, ...],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for label, raw_path, moves_played in cases:
        path = ROOT / raw_path
        if not path.exists():
            print(f"skip {label}: missing {path}")
            continue
        record, state, color = _load_case(path, moves_played)
        for limit in limits:
            choose = _fixed_best_move(limit)
            np.random.seed(record["seed"])
            started = time.perf_counter()
            move = choose(state, color)
            elapsed = time.perf_counter() - started
            rows.append(
                {
                    "case": label,
                    "limit": limit,
                    "move": list(move) if move is not None else None,
                    "seconds": round(elapsed, 4),
                }
            )
        np.random.seed(record["seed"])
        started = time.perf_counter()
        move = gomoku.best_move(state, color)
        elapsed = time.perf_counter() - started
        rows.append(
            {
                "case": label,
                "limit": 0,
                "move": list(move) if move is not None else None,
                "seconds": round(elapsed, 4),
            }
        )
    return rows


def summarize(rows: list[dict[str, Any]], limits: tuple[int, ...]) -> None:
    by_case: dict[str, dict[int, dict[str, Any]]] = defaultdict(dict)
    for row in rows:
        by_case[row["case"]][row["limit"]] = row
    reference = max(limits)
    print()
    print(
        f"{'limit':>5}  {'same as ' + str(reference):>12}  {'mean s':>8}  {'max s':>8}"
    )
    for limit in limits:
        same = total = 0
        seconds: list[float] = []
        for case, values in by_case.items():
            if limit not in values or reference not in values:
                continue
            total += 1
            if values[limit]["move"] == values[reference]["move"]:
                same += 1
            seconds.append(values[limit]["seconds"])
        mean = sum(seconds) / len(seconds) if seconds else 0.0
        print(
            f"{limit:5d}  {same:3d}/{total:<3d}  {mean:8.3f}  {max(seconds, default=0):8.3f}"
        )
    print()
    for case, values in by_case.items():
        reference_move = values[reference]["move"]
        moves = " ".join(
            f"{limit}:{values[limit]['move']}" for limit in limits if limit in values
        )
        print(f"{case:10s} ref={reference_move}  {moves}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--limits",
        nargs="+",
        type=int,
        default=list(DEFAULT_LIMITS),
        help="iteration counts to compare; the largest is the reference",
    )
    parser.add_argument("--json", action="store_true", help="print raw rows as JSON")
    args = parser.parse_args()
    limits = tuple(sorted(set(args.limits)))
    if len(limits) < 2:
        parser.error("need at least two iteration limits")
    rows = probe(DEFAULT_CASES, limits)
    if args.json:
        print(json.dumps(rows, indent=2))
        return
    summarize(rows, limits)


if __name__ == "__main__":
    main()
