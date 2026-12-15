"""Core state logic and random dice simulation for Snake & Ladder."""

from __future__ import annotations

from dataclasses import dataclass
import random
from typing import Dict, List, Optional, Sequence, Tuple


BOARD_SIZE = 100
GRID_DIM = 10

# Classic non-overlapping ladders (bottom -> top) and snakes (head -> tail).
DEFAULT_LADDERS: Dict[int, int] = {
    4: 14,
    9: 31,
    20: 38,
    28: 84,
    40: 59,
    51: 67,
    63: 81,
    71: 91,
}

DEFAULT_SNAKES: Dict[int, int] = {
    17: 7,
    54: 34,
    62: 19,
    64: 60,
    87: 24,
    93: 73,
    95: 75,
    99: 78,
}

DEFAULT_PLAYER_COLORS: Tuple[str, ...] = (
    "#e63946",  # Red
    "#1d3557",  # Navy Blue
    "#2a9d8f",  # Teal
    "#f4a261",  # Orange
)


def square_to_grid(square: int) -> Tuple[int, int]:
    """Convert a 1-100 board square to (row_from_top, col_from_left) in a 10x10 boustrophedon grid."""
    if not 1 <= square <= BOARD_SIZE:
        raise ValueError(f"Square must be between 1 and {BOARD_SIZE}, got {square}")

    zero_idx = square - 1
    row_from_bottom = zero_idx // GRID_DIM
    offset = zero_idx % GRID_DIM
    col = offset if row_from_bottom % 2 == 0 else (GRID_DIM - 1 - offset)
    row_from_top = GRID_DIM - 1 - row_from_bottom
    return row_from_top, col


def grid_to_square(row_from_top: int, col: int) -> int:
    """Convert (row_from_top, col_from_left) back to a 1-100 square number."""
    if not (0 <= row_from_top < GRID_DIM and 0 <= col < GRID_DIM):
        raise ValueError(f"Grid coordinates out of range: ({row_from_top}, {col})")

    row_from_bottom = GRID_DIM - 1 - row_from_top
    offset = col if row_from_bottom % 2 == 0 else (GRID_DIM - 1 - col)
    return row_from_bottom * GRID_DIM + offset + 1


@dataclass
class Player:
    """Represents a player on the Snake & Ladder board."""

    name: str
    token: str
    color: str
    position: int = 0
    rolls: int = 0
    snakes_hit: int = 0
    ladders_climbed: int = 0


@dataclass
class TurnResult:
    """Immutable record of a single turn's dice roll and board transition."""

    turn_number: int
    player_index: int
    player_name: str
    roll: int
    start_pos: int
    landed_pos: int
    end_pos: int
    event: str  # "normal", "ladder", "snake", "overshoot", "win"
    message: str


class SnakeAndLadderGame:
    """Manages players, board transitions, random dice rolls, and win detection."""

    def __init__(
        self,
        player_names: Optional[Sequence[str]] = None,
        snakes: Optional[Dict[int, int]] = None,
        ladders: Optional[Dict[int, int]] = None,
        rng: Optional[random.Random] = None,
        exact_win: bool = True,
    ) -> None:
        names = list(player_names) if player_names else ["Player 1", "Player 2"]
        if not 1 <= len(names) <= 4:
            raise ValueError("Game supports between 1 and 4 players.")

        self.snakes: Dict[int, int] = dict(DEFAULT_SNAKES if snakes is None else snakes)
        self.ladders: Dict[int, int] = dict(DEFAULT_LADDERS if ladders is None else ladders)
        self._validate_board()

        self.rng: random.Random = rng if rng is not None else random.Random()
        self.exact_win: bool = exact_win

        self.players: List[Player] = [
            Player(
                name=name.strip() or f"Player {idx + 1}",
                token=f"P{idx + 1}",
                color=DEFAULT_PLAYER_COLORS[idx % len(DEFAULT_PLAYER_COLORS)],
            )
            for idx, name in enumerate(names)
        ]
        self.current_player_index: int = 0
        self.turn_count: int = 0
        self.winner: Optional[Player] = None
        self.history: List[TurnResult] = []

    def _validate_board(self) -> None:
        for head, tail in self.snakes.items():
            if not (1 < head < BOARD_SIZE and 1 <= tail < head):
                raise ValueError(f"Invalid snake ({head} -> {tail})")
        for bottom, top in self.ladders.items():
            if not (1 <= bottom < top <= BOARD_SIZE):
                raise ValueError(f"Invalid ladder ({bottom} -> {top})")

        overlap = set(self.snakes.keys()) & set(self.ladders.keys())
        if overlap:
            raise ValueError(f"Squares cannot have both a snake and a ladder: {sorted(overlap)}")

    @property
    def current_player(self) -> Player:
        return self.players[self.current_player_index]

    @property
    def is_over(self) -> bool:
        return self.winner is not None

    def roll_dice(self) -> int:
        """Roll a fair 6-sided die using Python's random module."""
        return self.rng.randint(1, 6)

    def step(self) -> TurnResult:
        """Execute one turn for the current player and update board coordinates."""
        if self.winner is not None:
            raise RuntimeError(f"Game is already over; {self.winner.name} has won.")

        player_idx = self.current_player_index
        player = self.current_player
        self.turn_count += 1
        roll = self.roll_dice()
        player.rolls += 1
        start_pos = player.position
        target_pos = start_pos + roll

        if target_pos > BOARD_SIZE:
            if self.exact_win:
                result = TurnResult(
                    turn_number=self.turn_count,
                    player_index=self.current_player_index,
                    player_name=player.name,
                    roll=roll,
                    start_pos=start_pos,
                    landed_pos=start_pos,
                    end_pos=start_pos,
                    event="overshoot",
                    message=(
                        f"{player.name} rolled {roll} at {start_pos} "
                        f"(needs {BOARD_SIZE - start_pos} to land on {BOARD_SIZE})."
                    ),
                )
                self.history.append(result)
                self.current_player_index = (self.current_player_index + 1) % len(self.players)
                return result
            target_pos = BOARD_SIZE

        landed_pos = target_pos
        end_pos = landed_pos
        event = "normal"

        if landed_pos in self.ladders:
            end_pos = self.ladders[landed_pos]
            player.ladders_climbed += 1
            event = "ladder"
            msg = f"{player.name} rolled {roll}: {start_pos} -> {landed_pos}, climbed ladder to {end_pos}!"
        elif landed_pos in self.snakes:
            end_pos = self.snakes[landed_pos]
            player.snakes_hit += 1
            event = "snake"
            msg = f"{player.name} rolled {roll}: {start_pos} -> {landed_pos}, bitten by snake down to {end_pos}!"
        else:
            msg = f"{player.name} rolled {roll}: {start_pos} -> {end_pos}."

        player.position = end_pos

        if end_pos == BOARD_SIZE:
            event = "win"
            self.winner = player
            msg = f"{player.name} rolled {roll} and reached {BOARD_SIZE}! {player.name} WINS!"
        else:
            self.current_player_index = (self.current_player_index + 1) % len(self.players)

        result = TurnResult(
            turn_number=self.turn_count,
            player_index=player_idx,
            player_name=player.name,
            roll=roll,
            start_pos=start_pos,
            landed_pos=landed_pos,
            end_pos=end_pos,
            event=event,
            message=msg,
        )
        self.history.append(result)
        return result

    def play_all(self, max_turns: int = 10_000) -> List[TurnResult]:
        """Automatically simulate turns until a player reaches square 100."""
        turns: List[TurnResult] = []
        while not self.is_over:
            if len(turns) >= max_turns:
                raise RuntimeError(f"Game did not finish within {max_turns} turns.")
            turns.append(self.step())
        return turns
