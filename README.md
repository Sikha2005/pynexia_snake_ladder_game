# Snake & Ladder Game (1–100)

A digital Snake & Ladder game implemented in Python using the standard `random` module, featuring both a live Terminal board display and an interactive Tkinter GUI.

## Features
- **1–100 Boustrophedon Grid**: Authentic alternating left-to-right / right-to-left numbering from square `1` (bottom-left) to `100` (top-left).
- **Automatic Dice Simulation**: Fair 6-sided rolls (`random.Random.randint(1, 6)`) with automatic turn progression.
- **Snakes & Ladders**: 8 snakes (penalties) and 8 ladders (advancements) that update player coordinates immediately upon landing.
- **Exact-100 Win Condition**: Players must land exactly on square `100`; overshoots keep the player on their current square.
- **Dual Display Modes**:
  - **Terminal UI** (`--mode terminal`): Live 10×10 ASCII board showing snakes (`Sxx`), ladders (`Lxx`), player tokens (`P1`–`P4`), turn-by-turn feed, and winner banner.
  - **Desktop GUI** (`--mode gui`): Visual Tkinter board with drawn snakes, ladders, pip dice, auto-play/pause, speed slider, scoreboard, and live turn log.

## Usage

Run in **Terminal mode** (automatic simulation):
```bash
python main.py --mode terminal --players Alice Bob --delay 0.3
```

Run in **Terminal interactive step mode** (press Enter per roll):
```bash
python main.py --mode terminal --interactive
```

Run in **Desktop GUI mode**:
```bash
python main.py --mode gui --players Alice Bob Charlie
```

Add `--auto-start` to begin auto-playing immediately in GUI mode, or `--seed 42` for reproducible rolls.

## Running Tests
```bash
python -m unittest -v test_game.py
```
