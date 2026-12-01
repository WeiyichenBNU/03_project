import unittest
from unittest.mock import patch

import numpy as np

import project_skeleton as game


class PlayerTests(unittest.TestCase):
    def setUp(self) -> None:
        random_state = np.random.get_state()
        self.addCleanup(np.random.set_state, random_state)
        np.random.seed(5002)

    def test_only_legal_move_on_an_unfamiliar_rectangle(self) -> None:
        board = np.array([[1, -1, 1], [-1, 1, 0]])
        state = board, np.zeros((2, 2), bool), np.ones((1, 3), bool)
        for array in state:
            array.flags.writeable = False
        for side in (1, -1):
            with self.subTest(side=side):
                self.assertEqual(tuple(game.best_move(state, side)), (1, 2))

    def test_search_prefers_the_only_black_win_to_a_white_draw(self) -> None:
        board = np.array([[1, 1, 1, 1, 0, -1, 0]])
        state = board, np.ones((1, 6), bool), np.empty((0, 7), bool)
        observations = []
        with patch.object(game.best_move, "observe", observations.append, create=True):
            self.assertEqual(tuple(game.best_move(state, 1)), (0, 4))
        decision, roots = observations.pop()
        self.assertEqual(decision, "uct")
        wins, win_mean = roots[(0, 4)]
        draws, draw_mean = roots[(0, 6)]
        self.assertGreater(wins, draws)
        self.assertEqual(win_mean, 1)
        self.assertEqual(draw_mean, 0)
