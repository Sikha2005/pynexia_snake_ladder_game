"""Entry point for the Snake & Ladder game (Terminal or GUI)."""

from __future__ import annotations

import argparse
from typing import List, Optional

from gui import run_gui
from terminal_ui import run_terminal_game


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Digital Snake & Ladder Game (1-100 grid)")
    parser.add_argument(
        "--mode",
        choices=("terminal", "gui"),
        default="terminal",
        help="Display mode: 'terminal' for live CLI board or 'gui' for Tkinter desktop window.",
    )
    parser.add_argument(
        "--players",
        nargs="+",
        default=["Player 1", "Player 2"],
        help="1 to 4 player names (e.g. --players Alice Bob).",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=0.35,
        help="Seconds between automatic turns in terminal mode (use 0 for instant).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Optional random seed for reproducible dice rolls.",
    )
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Wait for Enter before each roll in terminal mode instead of auto-rolling.",
    )
    parser.add_argument(
        "--no-clear",
        action="store_true",
        help="Do not clear the terminal between turns (useful for logs/scrollback).",
    )
    parser.add_argument(
        "--auto-start",
        action="store_true",
        help="Start auto-play immediately when launching GUI mode.",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> None:
    args = parse_args(argv)
    if args.mode == "gui":
        run_gui(player_names=args.players, seed=args.seed, auto_start=args.auto_start)
    else:
        run_terminal_game(
            player_names=args.players,
            delay=args.delay,
            seed=args.seed,
            clear_screen=not args.no_clear,
            interactive=args.interactive,
        )


if __name__ == "__main__":
    main()
