"""Exact W/L search for the reply-merging experiment. Bit i denotes square i."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dev.reply_cases import Case


def _windows(case: Case) -> list[tuple[int, int]]:
    """Five-square bodies and their edge-connected, same-line endpoint guards."""
    result = []
    rows, cols = case.rows, case.cols
    for dr, dc, edges in ((0, 1, case.h), (1, 0, case.v), (1, 1, None), (1, -1, None)):
        stride = dr * cols + dc
        for r in range(rows):
            for c in range(cols):
                end_r, end_c = r + 4 * dr, c + 4 * dc
                if end_r >= rows or not 0 <= end_c < cols:
                    continue
                first = 1 << (r * cols + c)
                body = sum(first << (i * stride) for i in range(5))
                last = first << (4 * stride)
                if edges is not None and (body ^ last) & ~edges:
                    continue
                guards = 0
                if r >= dr and 0 <= c - dc < cols:
                    before = first >> stride
                    if edges is None or before & edges:
                        guards |= before
                if end_r + dr < rows and 0 <= end_c + dc < cols:
                    if edges is None or last & edges:
                        guards |= last << stride
                result.append((body, guards))
    return result


class _Search:
    def __init__(self, case: Case, threats: bool, equiv: bool) -> None:
        self.threats = threats
        self.equiv = equiv
        self.windows = _windows(case)
        size = case.rows * case.cols
        self.by_last: list[list[tuple[int, int]]] = [[] for _ in range(size)]
        self.roles = [0] * size
        for index, (body, guards) in enumerate(self.windows):
            role = 1 << (2 * index)
            bits = body
            while bits:
                move = bits & -bits
                bits ^= move
                cell = move.bit_length() - 1
                self.by_last[cell].append((body, guards))
                if equiv:
                    self.roles[cell] |= role
            if equiv:
                bits = guards
                while bits:
                    move = bits & -bits
                    bits ^= move
                    self.roles[move.bit_length() - 1] |= role << 1
        self.memo: dict[tuple[int, int], int] = {}
        self.nodes = 0
        self.root_mask = 0
        self.stats = {
            "immediate_win_nodes": 0,
            "single_threat_nodes": 0,
            "double_threat_nodes": 0,
            "inert_moves_merged": 0,
            "other_equivalent_moves_merged": 0,
        }

    def _features(self, own: int, other: int, empty: int) -> tuple[int, int, int]:
        own_wins = other_wins = active = 0
        for index, (body, guards) in enumerate(self.windows):
            own_viable = not (body & other or guards & own)
            other_viable = not (body & own or guards & other)
            if not (own_viable or other_viable):
                continue
            if self.equiv:
                active |= 3 << (2 * index)
            if self.threats:
                missing = body & empty
                if missing and not missing & (missing - 1):
                    if own_viable:
                        own_wins |= missing
                    if other_viable:
                        other_wins |= missing
        return own_wins, other_wins, active

    def _groups(self, candidates: int, active: int) -> tuple[int, dict[int, int]]:
        """Keep the lowest-bit representative of each live body/guard signature."""
        masks: dict[int, int] = {}
        while candidates:
            move = candidates & -candidates
            candidates ^= move
            signature = self.roles[move.bit_length() - 1] & active
            masks[signature] = masks.get(signature, 0) | move
        representatives = 0
        groups = {}
        for signature, members in masks.items():
            representative = members & -members
            representatives |= representative
            groups[representative] = members
            if members != representative:
                key = (
                    "other_equivalent_moves_merged"
                    if signature
                    else "inert_moves_merged"
                )
                self.stats[key] += members.bit_count() - 1
        return representatives, groups

    def visit(self, own: int, other: int, empty: int, turn: int, last: int) -> int:
        self.nodes += 1
        key = (own, other)
        cached = self.memo.get(key)
        if cached is not None:
            return cached
        # Only a window through the last stone can have become a winning line.
        root = last == 0
        windows = self.windows if root else self.by_last[last.bit_length() - 1]
        for body, guards in windows:
            if other & body == body and not other & guards:
                self.memo[key] = -1
                return -1
            if root and own & body == body and not own & guards:
                return 1
        if not empty:
            self.memo[key] = -turn  # White wins a full board without a five.
            return -turn

        candidates = empty
        wins = active = 0
        if self.threats or self.equiv:
            wins, opposing_wins, active = self._features(own, other, empty)
            if wins:
                self.stats["immediate_win_nodes"] += 1
                if not root:
                    self.memo[key] = 1
                    return 1
                # At the root, a slower winning move also belongs in the W/L tie.
                candidates &= ~wins
            if opposing_wins & (opposing_wins - 1):
                self.stats["double_threat_nodes"] += 1
                candidates = 0
            elif opposing_wins:
                self.stats["single_threat_nodes"] += 1
                candidates &= opposing_wins

        groups = None
        if self.equiv and candidates & (candidates - 1):
            candidates, groups = self._groups(candidates, active)
        while candidates:
            move = candidates & -candidates
            candidates ^= move
            if self.visit(other, own | move, empty ^ move, -turn, move) == -1:
                if not root:
                    self.memo[key] = 1
                    return 1
                wins |= groups[move] if groups is not None else move

        if root:
            self.root_mask = wins or empty
        score = 1 if wins else -1
        self.memo[key] = score
        return score


def solve(
    case: Case, merged: bool, *, threats: bool = True, equiv: bool = True
) -> tuple[int, int, int, dict[str, int]]:
    """Return mover score, all tied best moves, visited nodes, and proof counters.

    Every invocation starts with fresh geometry and cache. An entry to visit counts
    once even if terminal or cached. Tactics counters count classified positions.
    Equivalence counters count nonrepresentatives in constructed candidate groups,
    before the ordinary binary minimax cutoff. A forced loss ties every legal move.
    """
    search = _Search(case, merged and threats, merged and equiv)
    own, other = (
        (case.black, case.white) if case.turn == 1 else (case.white, case.black)
    )
    empty = ((1 << (case.rows * case.cols)) - 1) ^ (own | other)
    score = search.visit(own, other, empty, case.turn, 0)
    return score, search.root_mask, search.nodes, search.stats
