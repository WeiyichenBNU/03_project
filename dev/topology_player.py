"""Experimental instrumented UCT with optional per-node action equivalence."""

import time
from collections.abc import Callable

import numpy as np

from dev.arena import Player, State
from dev.reply_cases import Case
from dev.reply_search import _windows


def _bits(array: np.ndarray, stride: int) -> int:
    padded = np.zeros((len(array), stride), dtype=bool)
    padded[:, : array.shape[1]] = array
    return int.from_bytes(np.packbits(padded, bitorder="little").tobytes(), "little")


class _Geometry:
    """Window incidence indexed by the submission's single-bit, padded moves."""

    def __init__(self, state: State) -> None:
        board, horizontal, vertical = state
        rows, cols = board.shape
        case = Case(
            "", "", rows, cols, _bits(horizontal, cols), _bits(vertical, cols), 0, 0, 1
        )
        windows = _windows(case)
        self.width = len(windows)
        self.all_live = (1 << self.width) - 1
        padded_moves = [1 << (i + i // cols) for i in range(rows * cols)]
        self.bodies = dict.fromkeys(padded_moves, 0)
        self.guards = dict.fromkeys(padded_moves, 0)
        for index, window in enumerate(windows):
            for cells, incidence in zip(
                window, (self.bodies, self.guards), strict=True
            ):
                while cells:
                    cell = cells & -cells
                    cells ^= cell
                    incidence[padded_moves[cell.bit_length() - 1]] |= 1 << index
        self.roles = {
            move: self.bodies[move] | (self.guards[move] << self.width)
            for move in padded_moves
        }

    def live(self, own: int, other: int) -> int:
        live = self.all_live
        for stones, killed in ((own, self.guards), (other, self.bodies)):
            while stones:
                move = stones & -stones
                stones ^= move
                live &= ~killed[move]
        return live

    def partition(self, moves: list[int], live: int) -> tuple[list[int], list[int]]:
        # Keep the lowest physical square per class, preserving shuffled arm order.
        mask = live | (live << self.width)
        representatives = {}
        for move in moves:
            signature = self.roles[move] & mask
            previous = representatives.get(signature)
            if previous is None or move < previous:
                representatives[signature] = move
        if len(representatives) == len(moves):
            return moves, []
        chosen = set(representatives.values())
        return [m for m in moves if m in chosen], [m for m in moves if m not in chosen]


def make_player(merged: bool, budget: float, observe: Callable[[dict], None]) -> Player:
    """Make a paired-arena player; geometry is cached per player and edge layout.

    Both arms use the same clock, tactics, UCT, physical rollouts and observer.
    A node contributes to branching totals once, when it first expands a child.
    Tactical turns thus have zero measured nodes and no root representative count.
    Set player.root_stats = True to include per-arm visits and wins in the record.
    """
    cached_key = None
    geometry = None

    def player(state: State, color: int) -> tuple[int, int]:
        nonlocal cached_key, geometry
        deadline = time.perf_counter() + budget
        board, horizontal, vertical = state
        stride = board.shape[1] + 1
        across, down = _bits(horizontal, stride), _bits(vertical, stride)
        directions = (1, across), (stride, down), (stride - 1, -1), (stride + 1, -1)
        nodes_grouped = grouped_nodes = legal_total = representative_total = 0
        root_representatives = None

        def wins(stones: int) -> bool:
            for shift, edges in directions:
                starts = stones
                for _ in range(4):
                    starts = stones & edges & (starts >> shift)
                six = stones & edges & (starts >> shift)
                if starts & ~(six | (six << shift)):
                    return True
            return False

        class Node:
            def __init__(
                self, own: int, other: int, turn: int, moves: list[int]
            ) -> None:
                self.own, self.other, self.turn = own, other, turn
                self.won = wins(other)
                self.untried = [] if self.won else moves
                np.random.shuffle(self.untried)
                self.children: dict[int, Node] = {}
                self.visits = self.wins = 0
                self.own_live = self.other_live = 0
                self.excluded: list[int] = []

            def expand(self) -> "Node":
                nonlocal nodes_grouped, grouped_nodes, legal_total, representative_total
                nonlocal root_representatives
                if not self.children:
                    legal = len(self.untried)
                    if geometry is not None:
                        self.untried, self.excluded = geometry.partition(
                            self.untried, self.own_live | self.other_live
                        )
                    count = len(self.untried)
                    nodes_grouped += 1
                    grouped_nodes += count < legal
                    legal_total += legal
                    representative_total += count
                    if root_representatives is None:
                        root_representatives = count

                move = self.untried.pop()
                remaining = self.untried + list(self.children)
                remaining.extend(self.excluded)
                child = Node(self.other, self.own | move, -self.turn, remaining)
                if geometry is not None:
                    child.own_live = self.other_live & ~geometry.bodies[move]
                    child.other_live = self.own_live & ~geometry.guards[move]
                self.children[move] = child
                return child

            def select(self) -> "Node":
                exploration = 2 * np.log(self.visits)

                def score(child: "Node") -> float:
                    return child.wins / child.visits + np.sqrt(
                        exploration / child.visits
                    )

                return max(self.children.values(), key=score)

            def simulate(self) -> int:
                # A newly created leaf still holds every remaining physical cell.
                own, other, turn = self.own, self.other, self.turn
                remaining = self.untried.copy()
                np.random.shuffle(remaining)
                for move in remaining:
                    own |= move
                    if wins(own):
                        return turn
                    own, other, turn = other, own, -turn
                return -1

            def iterate(self) -> None:
                node = self
                path = [node]
                while not node.untried and node.children:
                    node = node.select()
                    path.append(node)
                if node.untried:
                    node = node.expand()
                    path.append(node)
                winner = -node.turn if node.won else node.simulate()
                for ancestor in path:
                    ancestor.visits += 1
                    ancestor.wins += winner == -ancestor.turn

            def tactic(self) -> tuple[str, int] | None:
                for move in self.untried:
                    if wins(self.own | move):
                        return "win", move
                threats = [move for move in self.untried if wins(self.other | move)]
                if len(threats) == 1:
                    return "block", threats[0]
                return None

        coords = {
            1 << (int(r) * stride + int(c)): (int(r), int(c))
            for r, c in np.argwhere(board == 0)
        }
        root = Node(
            _bits(board == color, stride),
            _bits(board == -color, stride),
            color,
            list(coords),
        )
        tactic = root.tactic()
        if tactic is None:
            if merged:
                key = board.shape, across, down
                if key != cached_key:
                    geometry = _Geometry(state)
                    cached_key = key
                root.own_live = geometry.live(root.own, root.other)
                root.other_live = geometry.live(root.other, root.own)
            while True:
                root.iterate()
                if time.perf_counter() >= deadline:
                    break
            decision, move = (
                "uct",
                max(root.children, key=lambda m: root.children[m].visits),
            )
        else:
            decision, move = tactic

        record = {
            "decision": decision,
            "simulations": root.visits,
            "nodes_grouped": nodes_grouped,
            "grouped_nodes": grouped_nodes,
            "legal_total": legal_total,
            "representative_total": representative_total,
            "root_legal": len(coords),
            "root_representatives": root_representatives,
        }
        if getattr(player, "root_stats", False):
            record["root_visits"] = [
                [*coords[m], node.visits, node.wins]
                for m, node in root.children.items()
            ]
        observe(record)
        return coords[move]

    return player
