# GeoGuessr Party Bot

Computer-vision bot that automates one-round games between two tiled browser windows in a private GeoGuessr party. The left window (host) starts the game and guesses inside a target region. The right window (guest) guesses far away. Both then click Continue, and the loop repeats.

> **Disclaimer:** GeoGuessr's terms prohibit automation. Use at your own risk, in private parties only. Your accounts may be banned.

## Requirements

- Python 3.10+
- Windows (DPI handling is Windows-specific; other OSes may work with tweaks)

```
pip install opencv-python mss pyautogui numpy
```

## Setup

1. Log in with two accounts (separate browser profiles, or Chrome + Firefox) and join both to the same party.
2. Use a **custom map restricted to a small region** (e.g. only Denmark) and set the game to **1 round**. On the full world map, scoring is not deterministic.
3. Tile the windows: host on the left (Win + Left), guest on the right (Win + Right).
4. Set both browsers to 100% zoom and Windows display scaling to 100%. Don't change these afterwards.
5. Create a `templates/` folder next to `bot.py` and add tight PNG crops of the buttons, taken from your actual tiled windows:

| File | Button | Window |
|---|---|---|
| `play.png` | Play / Start | Left (lobby) |
| `continue_left.png` | Continue | Left (results screen) |
| `continue_right.png` | Continue | Right (results screen) |

(If both windows look identical, a single `continue.png` works as a fallback.)

## Usage

**1. Calibrate.** Put both windows on the in-round screen, then run:

```
python bot.py calibrate
```

For each prompt you get a 5-second countdown. Hover over the requested spot in the correct window:

1. Left: guess map corner (hovering expands the map)
2. Left: a point **inside** your target region
3. Right: guess map corner
4. Right: a point **far** from the region (e.g. mid-Pacific)

Values are saved to `calibration.json`. Re-run after resizing windows or changing zoom.

**2. Test.** Moves the cursor to each calibrated point without clicking, and reports which templates are visible:

```
python bot.py test
```

**3. Run.** Start with both windows on the party lobby:

```
python bot.py
```

## How it works

1. Find and click **Play** (left window)
2. In each window: hover to expand the map, click to drop the pin, press **Space** to submit
3. Find and click **Continue** in both windows
4. Wait a random few seconds, then repeat

## Stopping

Slam the mouse into any screen corner (PyAutoGUI failsafe), or press `Ctrl+C` in the terminal.

## Troubleshooting

- **Clicks land in the wrong place:** DPI scaling. Set it to 100% and recalibrate.
- **Template not found:** retake the crop at your final zoom, or lower `THRESH` in `bot.py` to about 0.7.
- **Guess doesn't submit:** increase the sleeps in `make_guess`, or recalibrate `map_hover`.
- **Wrong screen:** change `MONITOR_INDEX` in `bot.py`.
- **Stalls after a while:** a popup or disconnect is blocking the UI. Check the terminal log.
- **Don't touch the mouse** while the bot runs. It controls the real cursor.
