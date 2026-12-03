"""Regression checks for the experimental player, independent of the course suite."""

from itertools import count
from unittest import TestCase
from unittest.mock import patch

import numpy as np

from dev.topology_player import make_player
from project_skeleton import best_move


class TopologyPlayerTests(TestCase):
    def test_unmerged_root_matches_submission_at_fixed_iterations(self) -> None:
        board = np.zeros((5, 7), int)
        board[1, 1:4] = 1
        board[3, 2:5] = -1
        state = board, np.ones((5, 6), bool), np.ones((4, 7), bool)
        budget = 160
        for color in (1, -1):
            submission = []
            with (
                patch.object(best_move, "budget", budget, create=True),
                patch.object(best_move, "observe", submission.append, create=True),
                patch("time.perf_counter", side_effect=count()),
                patch.object(np.random, "shuffle", np.random.RandomState(13).shuffle),
            ):
                expected_move = best_move(state, color)
            [(expected_decision, expected_arms)] = submission

            observed = []
            player = make_player(False, budget, observed.append)
            player.root_stats = True
            with (
                patch("time.perf_counter", side_effect=count()),
                patch.object(np.random, "shuffle", np.random.RandomState(13).shuffle),
            ):
                actual_move = player(state, color)
            [record] = observed
            arms = {
                (r, c): (visits, wins / visits)
                for r, c, visits, wins in record["root_visits"]
            }
            self.assertEqual(
                (record["decision"], record["simulations"]), ("uct", budget)
            )
            self.assertEqual(
                (actual_move, record["decision"], arms),
                (expected_move, expected_decision, expected_arms),
            )

    def test_merged_square_can_be_played_by_either_player_after_expansion(self) -> None:
        # Columns 3 and 4 complete the same five. Column 8 is isolated. Black
        # opens at representative 3; White can block at 4, or leave 4 for Black.
        state = (
            np.array([[1, 1, 1, 0, 0, -1, -1, -1, 0]]),
            np.array([[1, 1, 1, 1, 0, 0, 0, 0]], bool),
            np.empty((0, 9), bool),
        )
        for columns, expected_wins in (((4, 8, 3), 0), ((8, 4, 3), 1)):
            order = [1 << col for col in columns]

            def shuffle(moves: list[int]) -> None:
                moves.sort(key=order.index)

            for budget in (1, 120):
                observed = []
                player = make_player(True, budget, observed.append)
                player.root_stats = True
                with (
                    patch("time.perf_counter", side_effect=count()),
                    patch.object(np.random, "shuffle", shuffle),
                ):
                    player(state, 1)
                [record] = observed
                self.assertEqual(
                    (record["root_legal"], record["root_representatives"]), (3, 2)
                )
                arms = {(r, c): (n, w) for r, c, n, w in record["root_visits"]}
                visits, wins = arms[(0, 3)]
                if budget == 1:
                    self.assertEqual((visits, wins), (1, expected_wins))
                else:
                    # In the deeper tree White learns to block, but both lines occur.
                    self.assertGreater(wins, 0)
                    self.assertLess(wins, visits / 2)
