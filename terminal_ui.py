"""Terminal renderer and live runner for the Snake & Ladder game."""

from __future__ import annotations

import os
import random
import time
from typing import Dict, List, Optional, Sequence

from game import BOARD_SIZE, GRID_DIM, SnakeAndLadderGame, TurnResult, grid_to_square


CELL_WIDTH = 7


def _format_players(tokens: List[str]) -> str:
    if not tokens:
        return " " * CELL_WIDTH
    joined = " ".join(tokens)
    if len(joined) <= CELL_WIDTH:
        return joined.center(CELL_WIDTH)
    compact = "".join(tokens)
    if len(compact) <= CELL_WIDTH:
        return compact.center(CELL_WIDTH)
    # 4 players -> "P1234"
    short = "P" + "".join(t.lstrip("P") for t in tokens)
    return short[:CELL_WIDTH].center(CELL_WIDTH)


def render_board(game: SnakeAndLadderGame) -> str:
    """Render the 10x10 (1-100) boustrophedon board with snakes, ladders, and player tokens."""
    players_by_square: Dict[int, List[str]] = {}
    for player in game.players:
        if player.position > 0:
            players_by_square.setdefault(player.position, []).append(player.token)

    horizontal_border = "+" + ("-" * CELL_WIDTH + "+") * GRID_DIM
    lines: List[str] = [horizontal_border]

    for row in range(GRID_DIM):
        top_cells: List[str] = []
        bot_cells: List[str] = []
        for col in range(GRID_DIM):
            sq = grid_to_square(row, col)
            if sq in game.ladders:
                tag = f"L{game.ladders[sq]:<2}"
            elif sq in game.snakes:
                tag = f"S{game.snakes[sq]:<2}"
            elif sq == BOARD_SIZE:
                tag = "WIN"
            else:
                tag = "   "

            top_cells.append(f"{sq:>3} {tag}")
            bot_cells.append(_format_players(players_by_square.get(sq, [])))

        lines.append("|" + "|".join(top_cells) + "|")
        lines.append("|" + "|".join(bot_cells) + "|")
        lines.append(horizontal_border)

    return "\n".join(lines)


def render_status(game: SnakeAndLadderGame, last_turn: Optional[TurnResult] = None) -> str:
    """Render the live scoreboard, legend, last move, and winner banner."""
    lines: List[str] = []
    lines.append("Legend: Lxx = Ladder up to xx | Sxx = Snake down to xx | WIN = Square 100")
    lines.append("Players:")
    for idx, player in enumerate(game.players):
        marker = "->" if (not game.is_over and idx == game.current_player_index) else "  "
        pos_str = f"Square {player.position:>3}" if player.position > 0 else "Start (0)"
        lines.append(
            f"  {marker} [{player.token}] {player.name:<14} | {pos_str} | "
            f"Rolls: {player.rolls:<3} | Ladders: {player.ladders_climbed:<2} | Snakes: {player.snakes_hit:<2}"
        )

    if last_turn is not None:
        lines.append(f"\nTurn {last_turn.turn_number}: [Dice: {last_turn.roll}] {last_turn.message}")

    if game.winner is not None:
        banner = f" WINNER: {game.winner.name} ({game.winner.token}) reached square {BOARD_SIZE} in {game.winner.rolls} rolls! "
        border = "=" * len(banner)
        lines.append(f"\n{border}\n{banner}\n{border}")

    return "\n".join(lines)


def clear_terminal() -> None:
    os.system("cls" if os.name == "nt" else "clear")


def run_terminal_game(
    player_names: Optional[Sequence[str]] = None,
    delay: float = 0.4,
    seed: Optional[int] = None,
    clear_screen: bool = True,
    interactive: bool = False,
) -> SnakeAndLadderGame:
    """Run a Snake & Ladder match in the terminal until a player wins."""
    rng = random.Random(seed) if seed is not None else random.Random()
    game = SnakeAndLadderGame(player_names=player_names, rng=rng)
    last_turn: Optional[TurnResult] = None

    def display() -> None:
        if clear_screen:
            clear_terminal()
        print("=== SNAKE & LADDER (1-100) ===")
        print(render_board(game))
        print(render_status(game, last_turn))

    display()
    while not game.is_over:
        if interactive:
            input(f"\nPress Enter for {game.current_player.name}'s roll...")
        elif delay > 0:
            time.sleep(delay)

        last_turn = game.step()
        display()

    return game
