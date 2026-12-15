"""Tkinter GUI for the Snake & Ladder game."""

from __future__ import annotations

import math
import random
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Dict, List, Optional, Sequence, Tuple

from game import BOARD_SIZE, GRID_DIM, SnakeAndLadderGame, TurnResult, grid_to_square, square_to_grid


CELL_SIZE = 58
BOARD_MARGIN = 16
CANVAS_SIZE = GRID_DIM * CELL_SIZE + BOARD_MARGIN * 2

DIE_PIPS: Dict[int, Tuple[Tuple[float, float], ...]] = {
    1: ((0.5, 0.5),),
    2: ((0.25, 0.25), (0.75, 0.75)),
    3: ((0.25, 0.25), (0.5, 0.5), (0.75, 0.75)),
    4: ((0.25, 0.25), (0.75, 0.25), (0.25, 0.75), (0.75, 0.75)),
    5: ((0.25, 0.25), (0.75, 0.25), (0.5, 0.5), (0.25, 0.75), (0.75, 0.75)),
    6: ((0.25, 0.22), (0.75, 0.22), (0.25, 0.5), (0.75, 0.5), (0.25, 0.78), (0.75, 0.78)),
}


def square_center(square: int) -> Tuple[float, float]:
    """Return canvas (x, y) center coordinates for a 1-100 square."""
    row, col = square_to_grid(square)
    x = BOARD_MARGIN + col * CELL_SIZE + CELL_SIZE / 2
    y = BOARD_MARGIN + row * CELL_SIZE + CELL_SIZE / 2
    return x, y


class SnakeAndLadderGUI:
    """Interactive and auto-playing desktop GUI for Snake & Ladder."""

    def __init__(
        self,
        root: tk.Tk,
        player_names: Optional[Sequence[str]] = None,
        seed: Optional[int] = None,
        auto_start: bool = False,
    ) -> None:
        self.root = root
        self.root.title("Snake & Ladder (1-100)")
        self.root.configure(bg="#f4f1ea")
        self.root.resizable(False, False)

        self.seed = seed
        self.auto_playing = False
        self.after_id: Optional[str] = None

        initial_names = ", ".join(player_names) if player_names else "Player 1, Player 2"
        self.players_var = tk.StringVar(value=initial_names)
        self.speed_var = tk.IntVar(value=450)
        self.status_var = tk.StringVar(value="Click 'Auto Play' or 'Roll Dice' to begin!")
        self.winner_var = tk.StringVar(value="")

        self.game = self._create_game()
        self._build_layout()
        self._draw_static_board()
        self._refresh_ui()

        if auto_start:
            self.toggle_auto_play()

    def _create_game(self) -> SnakeAndLadderGame:
        raw = self.players_var.get()
        names = [part.strip() for part in raw.split(",") if part.strip()][:4]
        if not names:
            names = ["Player 1", "Player 2"]
            self.players_var.set(", ".join(names))
        rng = random.Random(self.seed) if self.seed is not None else random.Random()
        return SnakeAndLadderGame(player_names=names, rng=rng)

    def _build_layout(self) -> None:
        container = tk.Frame(self.root, bg="#f4f1ea", padx=14, pady=14)
        container.pack(fill=tk.BOTH, expand=True)

        # Left: Game Board Canvas
        board_frame = tk.Frame(container, bg="#2b2d42", bd=3, relief=tk.RIDGE)
        board_frame.pack(side=tk.LEFT, padx=(0, 14))

        self.canvas = tk.Canvas(
            board_frame,
            width=CANVAS_SIZE,
            height=CANVAS_SIZE,
            bg="#fdfaf3",
            highlightthickness=0,
        )
        self.canvas.pack()

        # Right: Controls & Live State
        side = tk.Frame(container, bg="#f4f1ea", width=330)
        side.pack(side=tk.RIGHT, fill=tk.Y)
        side.pack_propagate(False)

        tk.Label(
            side,
            text="Snake & Ladder",
            font=("Segoe UI", 18, "bold"),
            bg="#f4f1ea",
            fg="#1d3557",
        ).pack(anchor=tk.W)

        tk.Label(
            side,
            text="Players (comma-separated, 1-4):",
            font=("Segoe UI", 9),
            bg="#f4f1ea",
            fg="#495057",
        ).pack(anchor=tk.W, pady=(8, 2))

        setup_row = tk.Frame(side, bg="#f4f1ea")
        setup_row.pack(fill=tk.X)
        ttk.Entry(setup_row, textvariable=self.players_var).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
        ttk.Button(setup_row, text="New Game", command=self.new_game).pack(side=tk.RIGHT)

        # Dice + Controls Card
        dice_card = tk.Frame(side, bg="#ffffff", bd=1, relief=tk.SOLID, padx=10, pady=10)
        dice_card.pack(fill=tk.X, pady=(12, 8))

        self.dice_canvas = tk.Canvas(dice_card, width=68, height=68, bg="#ffffff", highlightthickness=0)
        self.dice_canvas.pack(side=tk.LEFT, padx=(0, 12))
        self._draw_die(None)

        btn_col = tk.Frame(dice_card, bg="#ffffff")
        btn_col.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.roll_btn = ttk.Button(btn_col, text="Roll Dice (1 Turn)", command=self.step_turn)
        self.roll_btn.pack(fill=tk.X, pady=(0, 6))

        self.auto_btn = ttk.Button(btn_col, text="Auto Play", command=self.toggle_auto_play)
        self.auto_btn.pack(fill=tk.X)

        # Speed control
        speed_row = tk.Frame(side, bg="#f4f1ea")
        speed_row.pack(fill=tk.X, pady=(2, 8))
        tk.Label(speed_row, text="Auto Speed (ms/turn):", font=("Segoe UI", 9), bg="#f4f1ea", fg="#495057").pack(
            side=tk.LEFT
        )
        tk.Scale(
            speed_row,
            from_=60,
            to=1200,
            orient=tk.HORIZONTAL,
            variable=self.speed_var,
            bg="#f4f1ea",
            highlightthickness=0,
            length=160,
        ).pack(side=tk.RIGHT)

        # Winner banner
        self.winner_label = tk.Label(
            side,
            textvariable=self.winner_var,
            font=("Segoe UI", 11, "bold"),
            bg="#f4f1ea",
            fg="#1b7f3b",
            wraplength=310,
            justify=tk.LEFT,
        )
        self.winner_label.pack(fill=tk.X, pady=(2, 4))

        # Status line
        tk.Label(
            side,
            textvariable=self.status_var,
            font=("Segoe UI", 9, "italic"),
            bg="#f4f1ea",
            fg="#343a40",
            wraplength=310,
            justify=tk.LEFT,
        ).pack(fill=tk.X, pady=(0, 8))

        # Scoreboard
        tk.Label(side, text="Scoreboard", font=("Segoe UI", 10, "bold"), bg="#f4f1ea", fg="#1d3557").pack(
            anchor=tk.W
        )
        self.scoreboard_frame = tk.Frame(side, bg="#ffffff", bd=1, relief=tk.SOLID, padx=8, pady=6)
        self.scoreboard_frame.pack(fill=tk.X, pady=(2, 8))

        # Turn Log
        tk.Label(side, text="Live Turn Log", font=("Segoe UI", 10, "bold"), bg="#f4f1ea", fg="#1d3557").pack(
            anchor=tk.W
        )
        log_frame = tk.Frame(side, bg="#ffffff", bd=1, relief=tk.SOLID)
        log_frame.pack(fill=tk.BOTH, expand=True, pady=(2, 0))

        self.log_text = tk.Text(
            log_frame,
            height=10,
            font=("Consolas", 9),
            wrap=tk.WORD,
            state=tk.DISABLED,
            bg="#ffffff",
            relief=tk.FLAT,
            padx=6,
            pady=6,
        )
        scrollbar = ttk.Scrollbar(log_frame, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.log_text.tag_configure("ladder", foreground="#1b7f3b")
        self.log_text.tag_configure("snake", foreground="#c1121f")
        self.log_text.tag_configure("overshoot", foreground="#b5651d")
        self.log_text.tag_configure("win", foreground="#1d3557", font=("Consolas", 9, "bold"))

    def _draw_static_board(self) -> None:
        self.canvas.delete("all")
        palette = ("#fff8e7", "#e9f2f9", "#edf6ec", "#fdeee4")

        for row in range(GRID_DIM):
            for col in range(GRID_DIM):
                sq = grid_to_square(row, col)
                x0 = BOARD_MARGIN + col * CELL_SIZE
                y0 = BOARD_MARGIN + row * CELL_SIZE
                x1 = x0 + CELL_SIZE
                y1 = y0 + CELL_SIZE

                fill = "#ffd166" if sq == BOARD_SIZE else palette[(row + col) % len(palette)]
                self.canvas.create_rectangle(x0, y0, x1, y1, fill=fill, outline="#cbd5e1", width=1)
                self.canvas.create_text(
                    x0 + 5,
                    y0 + 4,
                    text=str(sq),
                    anchor=tk.NW,
                    font=("Segoe UI", 8, "bold"),
                    fill="#334155",
                )

        # Draw Ladders (green rails & rungs)
        for bottom, top in self.game.ladders.items():
            self._draw_ladder(bottom, top)

        # Draw Snakes (wavy curves + head/eyes)
        for idx, (head, tail) in enumerate(self.game.snakes.items()):
            self._draw_snake(head, tail, idx)

    def _draw_ladder(self, bottom: int, top: int) -> None:
        x1, y1 = square_center(bottom)
        x2, y2 = square_center(top)
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * 7, dx / length * 7

        # Side rails
        self.canvas.create_line(x1 + nx, y1 + ny, x2 + nx, y2 + ny, fill="#2d6a4f", width=3, capstyle=tk.ROUND)
        self.canvas.create_line(x1 - nx, y1 - ny, x2 - nx, y2 - ny, fill="#2d6a4f", width=3, capstyle=tk.ROUND)

        # Rungs
        steps = max(3, int(length // 18))
        for i in range(1, steps):
            t = i / steps
            rx = x1 + dx * t
            ry = y1 + dy * t
            self.canvas.create_line(rx + nx, ry + ny, rx - nx, ry - ny, fill="#52b788", width=2)

    def _draw_snake(self, head: int, tail: int, index: int) -> None:
        x1, y1 = square_center(head)
        x2, y2 = square_center(tail)
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length, dx / length

        colors = ("#d62828", "#9b2226", "#e76f51", "#7b2cbf")
        color = colors[index % len(colors)]

        points: List[float] = []
        segments = 14
        amp = min(14.0, max(8.0, length * 0.08))
        for i in range(segments + 1):
            t = i / segments
            wave = math.sin(t * math.pi * 3) * amp * (1 - 0.35 * t)
            px = x1 + dx * t + nx * wave
            py = y1 + dy * t + ny * wave
            points.extend((px, py))

        self.canvas.create_line(*points, smooth=True, fill=color, width=5, capstyle=tk.ROUND)
        # Snake head circle + eyes
        r = 7
        self.canvas.create_oval(x1 - r, y1 - r, x1 + r, y1 + r, fill=color, outline="#ffffff", width=1.5)
        self.canvas.create_oval(x1 - 3, y1 - 3, x1 - 1, y1 - 1, fill="#ffffff", outline="")
        self.canvas.create_oval(x1 + 1, y1 - 3, x1 + 3, y1 - 1, fill="#ffffff", outline="")

    def _draw_die(self, value: Optional[int]) -> None:
        self.dice_canvas.delete("all")
        self.dice_canvas.create_rectangle(4, 4, 64, 64, fill="#f8f9fa", outline="#1d3557", width=2)
        if value is None:
            self.dice_canvas.create_text(34, 34, text="?", font=("Segoe UI", 22, "bold"), fill="#6c757d")
            return
        for px, py in DIE_PIPS[value]:
            cx = 4 + px * 60
            cy = 4 + py * 60
            self.dice_canvas.create_oval(cx - 5, cy - 5, cx + 5, cy + 5, fill="#1d3557", outline="")

    def _draw_players(self) -> None:
        self.canvas.delete("player_token")
        by_square: Dict[int, List[int]] = {}
        for idx, player in enumerate(self.game.players):
            if player.position > 0:
                by_square.setdefault(player.position, []).append(idx)

        offsets = ((-11, -11), (11, -11), (-11, 11), (11, 11))
        for sq, indices in by_square.items():
            cx, cy = square_center(sq)
            for slot, idx in enumerate(indices):
                player = self.game.players[idx]
                ox, oy = (0, 0) if len(indices) == 1 else offsets[slot % len(offsets)]
                px, py = cx + ox, cy + oy
                r = 10 if len(indices) == 1 else 8
                self.canvas.create_oval(
                    px - r,
                    py - r,
                    px + r,
                    py + r,
                    fill=player.color,
                    outline="#ffffff",
                    width=2,
                    tags="player_token",
                )
                self.canvas.create_text(
                    px,
                    py,
                    text=player.token,
                    fill="#ffffff",
                    font=("Segoe UI", 7, "bold"),
                    tags="player_token",
                )

    def _refresh_scoreboard(self) -> None:
        for child in self.scoreboard_frame.winfo_children():
            child.destroy()

        for idx, player in enumerate(self.game.players):
            is_active = not self.game.is_over and idx == self.game.current_player_index
            row = tk.Frame(self.scoreboard_frame, bg="#eef6ff" if is_active else "#ffffff", padx=4, pady=2)
            row.pack(fill=tk.X, pady=1)

            swatch = tk.Canvas(row, width=12, height=12, bg=row["bg"], highlightthickness=0)
            swatch.pack(side=tk.LEFT, padx=(0, 6))
            swatch.create_oval(1, 1, 11, 11, fill=player.color, outline="")

            prefix = "▶ " if is_active else "  "
            pos_txt = f"Sq {player.position}" if player.position > 0 else "Start"
            text = f"{prefix}{player.name} ({player.token}) — {pos_txt} | L:{player.ladders_climbed} S:{player.snakes_hit}"
            tk.Label(
                row,
                text=text,
                font=("Segoe UI", 9, "bold" if is_active else "normal"),
                bg=row["bg"],
                fg="#1e293b",
                anchor=tk.W,
            ).pack(side=tk.LEFT, fill=tk.X, expand=True)

    def _append_log(self, result: TurnResult) -> None:
        self.log_text.configure(state=tk.NORMAL)
        line = f"#{result.turn_number:>2} [{result.roll}] {result.message}\n"
        tag = result.event if result.event in ("ladder", "snake", "overshoot", "win") else ""
        self.log_text.insert(tk.END, line, tag)
        self.log_text.see(tk.END)
        self.log_text.configure(state=tk.DISABLED)

    def _refresh_ui(self) -> None:
        self._draw_players()
        self._refresh_scoreboard()
        if self.game.is_over and self.game.winner is not None:
            self.roll_btn.configure(state=tk.DISABLED)
            self.auto_btn.configure(state=tk.DISABLED, text="Auto Play")
            self.winner_var.set(
                f"🏆 {self.game.winner.name} wins in {self.game.winner.rolls} rolls!"
            )
            self.status_var.set("Game complete! Click 'New Game' to play again.")
        else:
            self.roll_btn.configure(state=tk.NORMAL)
            self.auto_btn.configure(state=tk.NORMAL, text="Pause" if self.auto_playing else "Auto Play")
            self.winner_var.set("")
            self.status_var.set(f"Next turn: {self.game.current_player.name} ({self.game.current_player.token})")

    def step_turn(self) -> None:
        if self.game.is_over:
            return
        result = self.game.step()
        self._draw_die(result.roll)
        self._append_log(result)
        self._refresh_ui()

        if self.game.is_over and self.game.winner is not None:
            self._stop_auto_play()
            messagebox.showinfo(
                "We Have a Winner!",
                f"{self.game.winner.name} ({self.game.winner.token}) reached square {BOARD_SIZE} "
                f"in {self.game.winner.rolls} rolls!",
            )

    def _auto_tick(self) -> None:
        if not self.auto_playing or self.game.is_over:
            self._stop_auto_play()
            return
        self.step_turn()
        if self.auto_playing and not self.game.is_over:
            self.after_id = self.root.after(self.speed_var.get(), self._auto_tick)

    def _stop_auto_play(self) -> None:
        self.auto_playing = False
        if self.after_id is not None:
            self.root.after_cancel(self.after_id)
            self.after_id = None
        if not self.game.is_over:
            self.auto_btn.configure(text="Auto Play")

    def toggle_auto_play(self) -> None:
        if self.game.is_over:
            return
        if self.auto_playing:
            self._stop_auto_play()
        else:
            self.auto_playing = True
            self.auto_btn.configure(text="Pause")
            self._auto_tick()

    def new_game(self) -> None:
        self._stop_auto_play()
        self.game = self._create_game()
        self._draw_die(None)
        self.log_text.configure(state=tk.NORMAL)
        self.log_text.delete("1.0", tk.END)
        self.log_text.configure(state=tk.DISABLED)
        self._refresh_ui()


def run_gui(
    player_names: Optional[Sequence[str]] = None,
    seed: Optional[int] = None,
    auto_start: bool = False,
) -> None:
    root = tk.Tk()
    SnakeAndLadderGUI(root, player_names=player_names, seed=seed, auto_start=auto_start)
    root.mainloop()
