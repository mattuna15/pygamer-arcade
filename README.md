# Pixel Arcade for the Adafruit PyGamer

Small games written for the Adafruit PyGamer on CircuitPython 10.3.2.
Only built-in modules are used, so no `/lib` libraries are needed.

## Games

- Squid Squadron
- Rock Ranger
- Grub Garden
- Chomp Maze
- Toad Crossing
- Brick Bonk
- Moon Hopper
- Canyon Raider (A: laser, B: bomb; shoot fuel tanks to refuel; fly into people to rescue them, and do not shoot them)
- Road Rascal (joystick steers and sets speed, A: guns, B: special weapon,
  SELECT: low / high gear;
  drive up the back of the weapons van for the next upgrade)
- The Blue Baron (a 1917 biplane shooter: joystick flies, hold A for the guns,
  B: barrel roll to dodge, SELECT: drop a carried bomb; shoot the yellow
  planes for power-ups)

## Controls

The buttons mean the same thing in every game. The joystick moves.

| Where | START | SELECT | A | B |
| --- | --- | --- | --- | --- |
| Menu | play the highlighted game | cycle sound and LEDs | play | - |
| Start screen | start | quit to the menu | - | - |
| Playing | pause | the game's extra action | main action | second action |
| Paused | resume | quit to the menu | - | - |
| Game over | back to the menu | - | - | - |

| Game | A | B | SELECT |
| --- | --- | --- | --- |
| Squid Squadron, Grub Garden | fire | fire | - |
| Rock Ranger | fire | hyperspace | - |
| Chomp Maze, Toad Crossing | - | - | - |
| Brick Bonk | launch the ball | - | - |
| Moon Hopper | thrust (or joystick up) | - | - |
| Canyon Raider | laser | bomb | - |
| Road Rascal | guns | special weapon | change gear |
| The Blue Baron | guns | barrel roll | drop a bomb |

Moon Hopper also waits for START before each new attempt and level.
Sound is off by default.

The framework (`arcade/game.py`) handles START; games only read A, B and SELECT.

## Deploy to the board

Copy the **contents** of `src/board/` to the root of the `CIRCUITPY` drive.
Keep the `sd/` folder there: CircuitPython needs it to mount the SD card at
`/sd`, where high scores are saved. Its only content is a short note.

There is also a script that backs up the board's existing files first and never
formats the drive:

```powershell
.\src\deploy.ps1 -Drive D:
```

The script copies `code.py`, `arcade/` and `games/` only, so create the empty
`sd` folder on the drive yourself the first time.

Without an SD card, scores can be saved to flash instead: add `-WithSaving`, or
rename `boot_optional.py` to `boot.py` on the drive (read its comments first,
because it makes the drive read-only to the PC).

## Desktop simulator

The simulator in `src/sim/` stands in for the CircuitPython modules, so it needs
only Python 3. Run from the repository root:

```powershell
python src/sim/run_invaders.py bot 60
python src/sim/run_rocks.py
python src/sim/run_grub.py
python src/sim/run_chomp.py
python src/sim/run_toad.py
python src/sim/run_bonk.py
python src/sim/run_raider.py
python src/sim/run_rascal.py
python src/sim/run_baron.py
python src/sim/run_menu.py sd
python src/sim/run_menu_scroll.py
python src/sim/test_store.py
python src/sim/test_scores.py
python src/sim/test_unload.py
python src/sim/test_buttons.py
```

The `run_*` scripts play a game automatically and write PNG screenshots into
`src/sim/` (ignored by git). Nothing opens a window.

## Layout

- `src/board/code.py`: launcher entry point
- `src/board/arcade/`: shared framework (graphics, input, sound, lights, score store, game base, menu)
- `src/board/games/`: one module per game. To add a game, add a file and list it in `GAMES` in `arcade/menu.py`.
  Keep each file under about 20 KB: the board compiles it in what memory is left, so split bigger games into
  helper modules, as `raider*.py` does
- `src/board/arcade/config.py`: settings, including `JOY_INVERT_X/Y` if the joystick feels backwards
- `src/deploy.ps1`: copy to the board
- `src/sim/`: desktop simulator and tests
