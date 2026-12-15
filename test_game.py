"""Unit tests for Snake & Ladder game engine and renderers."""

import random
import unittest

from game import (
    BOARD_SIZE,
    DEFAULT_LADDERS,
    DEFAULT_SNAKES,
    SnakeAndLadderGame,
    grid_to_square,
    square_to_grid,
)
from terminal_ui import render_board, render_status


class _StubRandom(random.Random):
    """Deterministic stub returning a fixed sequence of dice rolls."""

    def __init__(self, rolls):
        super().__init__(0)
        self._rolls = list(rolls)
        self._idx = 0

    def randint(self, a: int, b: int) -> int:
        if self._idx >= len(self._rolls):
            raise IndexError("Stub dice sequence exhausted")
        val = self._rolls[self._idx]
        self._idx += 1
        return val


class TestBoardCoordinates(unittest.TestCase):
    def test_boustrophedon_corners(self):
        self.assertEqual(square_to_grid(1), (9, 0))
        self.assertEqual(square_to_grid(10), (9, 9))
        self.assertEqual(square_to_grid(11), (8, 9))
        self.assertEqual(square_to_grid(20), (8, 0))
        self.assertEqual(square_to_grid(91), (0, 9))
        self.assertEqual(square_to_grid(100), (0, 0))

    def test_round_trip_all_squares(self):
        for sq in range(1, BOARD_SIZE + 1):
            row, col = square_to_grid(sq)
            self.assertEqual(grid_to_square(row, col), sq)

    def test_default_snakes_and_ladders_disjoint(self):
        endpoints = (
            set(DEFAULT_LADDERS.keys())
            | set(DEFAULT_LADDERS.values())
            | set(DEFAULT_SNAKES.keys())
            | set(DEFAULT_SNAKES.values())
        )
        expected_total = 2 * len(DEFAULT_LADDERS) + 2 * len(DEFAULT_SNAKES)
        self.assertEqual(len(endpoints), expected_total)


class TestSnakeAndLadderGame(unittest.TestCase):
    def test_ladder_climb_and_snake_bite(self):
        # P1 rolls 4 -> lands on ladder 4 -> climbs to 14
        # P2 rolls 6, P1 rolls 3 -> lands on snake 17 -> drops to 7
        game = SnakeAndLadderGame(
            player_names=["Alice", "Bob"],
            rng=_StubRandom([4, 6, 3]),
        )
        t1 = game.step()
        self.assertEqual(t1.event, "ladder")
        self.assertEqual(t1.landed_pos, 4)
        self.assertEqual(t1.end_pos, 14)
        self.assertEqual(game.players[0].position, 14)
        self.assertEqual(game.players[0].ladders_climbed, 1)

        t2 = game.step()
        self.assertEqual(t2.event, "normal")
        self.assertEqual(game.players[1].position, 6)

        t3 = game.step()
        self.assertEqual(t3.event, "snake")
        self.assertEqual(t3.landed_pos, 17)
        self.assertEqual(t3.end_pos, 7)
        self.assertEqual(game.players[0].position, 7)
        self.assertEqual(game.players[0].snakes_hit, 1)

    def test_overshoot_and_exact_win(self):
        game = SnakeAndLadderGame(
            player_names=["Solo"],
            snakes={},
            ladders={},
            rng=_StubRandom([5, 4]),
        )
        game.players[0].position = 96

        overshoot = game.step()
        self.assertEqual(overshoot.event, "overshoot")
        self.assertEqual(game.players[0].position, 96)
        self.assertFalse(game.is_over)

        win = game.step()
        self.assertEqual(win.event, "win")
        self.assertEqual(game.players[0].position, 100)
        self.assertTrue(game.is_over)
        self.assertEqual(game.winner.name, "Solo")

    def test_step_after_win_raises(self):
        game = SnakeAndLadderGame(player_names=["Solo"], snakes={}, ladders={}, rng=_StubRandom([1]))
        game.players[0].position = 99
        game.step()
        self.assertTrue(game.is_over)
        with self.assertRaises(RuntimeError):
            game.step()

    def test_invalid_board_rejected(self):
        with self.assertRaises(ValueError):
            SnakeAndLadderGame(snakes={10: 20}, ladders={})
        with self.assertRaises(ValueError):
            SnakeAndLadderGame(snakes={15: 5}, ladders={15: 30})
        with self.assertRaises(ValueError):
            SnakeAndLadderGame(player_names=["A", "B", "C", "D", "E"])

    def test_full_auto_simulation_with_seed(self):
        game = SnakeAndLadderGame(player_names=["P1", "P2", "P3"], rng=random.Random(42))
        turns = game.play_all()
        self.assertGreater(len(turns), 0)
        self.assertTrue(game.is_over)
        self.assertIsNotNone(game.winner)
        self.assertEqual(game.winner.position, BOARD_SIZE)
        self.assertEqual(turns[-1].event, "win")

    def test_terminal_render_contains_grid_and_winner(self):
        game = SnakeAndLadderGame(player_names=["Alice", "Bob"], rng=random.Random(7))
        turns = game.play_all()
        board = render_board(game)
        status = render_status(game, turns[-1])
        self.assertIn("100 WIN", board)
        self.assertIn("  1    ", board)
        self.assertIn("WINNER:", status)
        self.assertIn(game.winner.name, status)


if __name__ == "__main__":
    unittest.main()
