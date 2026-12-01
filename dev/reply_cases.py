"""Fixed legal positions and an exhaustive reference for the reply benchmark.

Row-major bit i labels a cell and the right/down edge starting at that cell.
Competition draws belong to White. A win has the same value at every depth.
"""

from dataclasses import dataclass
from functools import cache
from random import Random


@dataclass(frozen=True)
class Case:
    name: str
    group: str
    rows: int
    cols: int
    h: int
    v: int
    black: int
    white: int
    turn: int


def _five(case: Case, stones: int, cell: int) -> bool:
    """Count the full connected run through the last stone in each direction."""
    origin = divmod(cell, case.cols)
    for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
        length = 1
        for sign in (-1, 1):
            row, col = origin
            while True:
                nr, nc = row + sign * dr, col + sign * dc
                if not (0 <= nr < case.rows and 0 <= nc < case.cols):
                    break
                if not (stones >> (nr * case.cols + nc)) & 1:
                    break
                if dr == 0 and not (case.h >> (row * case.cols + min(col, nc))) & 1:
                    break
                if dc == 0 and not (case.v >> (min(row, nr) * case.cols + col)) & 1:
                    break
                length += 1
                row, col = nr, nc
        if length == 5:
            return True
    return False


def oracle(case: Case) -> tuple[int, int, int]:
    """Return player-relative W/L, every optimal move, and unique decision nodes."""
    full = (1 << (case.rows * case.cols)) - 1

    @cache
    def choose(mine: int, theirs: int, turn: int) -> tuple[int, int]:
        empty = full ^ (mine | theirs)
        best, optimal = -2, 0
        remaining = empty
        while remaining:
            move = remaining & -remaining
            remaining ^= move
            placed = mine | move
            if _five(case, placed, move.bit_length() - 1):
                score = 1
            elif move == empty:
                score = -turn  # Full board, White wins.
            else:
                opponent_score, _ = choose(theirs, placed, -turn)
                score = -opponent_score
            if score > best:
                best, optimal = score, move
            elif score == best:
                optimal |= move
        return best, optimal

    mine, theirs = (
        (case.black, case.white) if case.turn == 1 else (case.white, case.black)
    )
    score, optimal = choose(mine, theirs, case.turn)
    nodes = choose.cache_info().misses
    choose.cache_clear()
    return score, optimal, nodes


def _full_edges(rows: int, cols: int) -> tuple[int, int]:
    right = sum(1 << (r * cols + c) for r in range(rows) for c in range(cols - 1))
    down = (1 << ((rows - 1) * cols)) - 1
    return right, down


def _diagram(name: str, group: str, diagram: tuple[str, ...], h: int, v: int) -> Case:
    cells = "".join(diagram)
    black = sum(1 << i for i, stone in enumerate(cells) if stone == "B")
    white = sum(1 << i for i, stone in enumerate(cells) if stone == "W")
    turn = 1 if black.bit_count() == white.bit_count() else -1
    return Case(name, group, len(diagram), len(diagram[0]), h, v, black, white, turn)


def _sanity() -> list[Case]:
    positions = []
    for rows, cols in ((1, 5), (1, 6), (5, 1), (2, 5)):
        h, v = _full_edges(rows, cols)
        diagram = ("." * cols,) * rows
        for suffix, right, down in (("connected", h, v), ("cut", h & ~2, v & ~2)):
            label = f"empty-{rows}x{cols}-{suffix}"
            positions.append(_diagram(label, "sanity", diagram, right, down))
    return positions


def _curated() -> list[Case]:
    h, v = _full_edges(5, 6)
    # Black completes two lines at (2, 2). Restoring the top-left vertical
    # edge adds the distinct winning point (0, 0), on the same stones.
    cross = ("..BWWW", "BWBW.W", "BB.BB.", "BWBWBW", "B.BWW.")
    # Filling (0, 2) joins a two and a three. Cutting the far-right edge
    # changes the resulting horizontal run from six to five.
    overline = ("BB.BBB", "WBWWW.", "..BW.W", "BWW.W.", ".BBWWB")
    # Black (2, 4) threatens both ends. With the upper-left horizontal
    # edge present, White can instead win immediately at (0, 4).
    counter = ("WWWW.B", "B.BW.W", ".BBB..", "WWWBBB", "..WBBW")
    return [
        _diagram("cross-shared-cell", "curated", cross, h, v & ~1),
        _diagram("cross-distinct-reply", "curated", cross, h, v),
        _diagram("six-without-cut", "curated", overline, h, v),
        _diagram("five-with-cut", "curated", overline, h & ~(1 << 4), v),
        _diagram("fork-with-counterwin", "curated", counter, h, v),
        _diagram("fork-counterwin-cut", "curated", counter, h & ~1, v),
        # Both Black moves lose. In the second position White can win now
        # or choose the other empty cell and take the tournament draw.
        _diagram("equally-losing-block-and-pass", "curated", ("WWWW.B.BBB",), 15, 0),
        _diagram("equally-winning-now-and-later", "curated", ("WWWW.B.BBBB",), 15, 0),
    ]


def _prefix(group: str, rows: int, cols: int, empties: int, index: int) -> Case:
    # Isolate the streams so adding samples in a stratum keeps existing roots.
    seed = 5002_000000 + rows * 100000 + cols * 10000 + empties * 100 + index
    rng = Random(seed)
    h = sum(
        1 << (r * cols + c)
        for r in range(rows)
        for c in range(cols - 1)
        if rng.random() < 0.85
    )
    v = sum(
        1 << (r * cols + c)
        for r in range(rows - 1)
        for c in range(cols)
        if rng.random() < 0.70
    )
    name = f"prefix-{rows}x{cols}-e{empties}-{index:02}"
    board = Case(name, group, rows, cols, h, v, 0, 0, 1)
    while True:
        order = list(range(rows * cols))
        rng.shuffle(order)
        mine, theirs, turn = 0, 0, 1
        for cell in order[: rows * cols - empties]:
            mine |= 1 << cell
            if _five(board, mine, cell):
                break
            mine, theirs, turn = theirs, mine, -turn
        else:
            black, white = (mine, theirs) if turn == 1 else (theirs, mine)
            return Case(name, group, rows, cols, h, v, black, white, turn)


def cases() -> list[Case]:
    """Sanity checks, tactical fixtures, and legal prefixes at two depths."""
    strata = (
        ("ordinary", ((6, 6), (7, 12), (8, 6))),
        ("deeper", ((10, 4), (11, 4))),
    )
    prefixes = [
        _prefix(group, rows, cols, empties, index)
        for group, empty_counts in strata
        for rows, cols in ((5, 5), (5, 6), (6, 6))
        for empties, count in empty_counts
        for index in range(count)
    ]
    return _sanity() + _curated() + prefixes
