# Pixel Arcade for the Adafruit PyGamer

Small games written for the Adafruit PyGamer on CircuitPython 10.3.2.
Only built-in modules are used, so no `/lib` libraries are needed.

## Games

Thirteen to choose from, so pull up a stool and press START.

- **Squid Squadron**: a nod to Space Invaders. A gloopy fleet of jellies,
  beetles and blobs is marching down, and only you can send it packing.
  Joystick moves, hold A or B to fire. Duck behind the crumbling shields and
  pot the saucer overhead for mystery points.
- **Rock Ranger**: a nod to Asteroids. Blast the big tumbling rocks into
  smaller ones and watch out for visiting saucers. Joystick left/right turns,
  up thrusts, hold A to fire, B: hyperspace (handy, but risky!).
- **Grub Garden**: a nod to Centipede. A wriggling grub is winding its way down
  through the mushrooms, with spiders and fleas joining in. Joystick moves
  around the bottom of the garden, hold A or B to fire, and shoot mushrooms to
  clear a path.
- **Chomp Maze**: a nod to Pac-Man. Gobble every dot while four ghouls haunt
  the maze. Joystick steers (push early and the turn waits for the next
  corner). Big pellets turn the ghouls blue so you can gobble them back, and
  bonus fruit pops up now and then.
- **Toad Crossing**: a nod to Frogger. Hop across the busy road, ride the logs
  and turtles over the river and fill all five home bays before time runs out.
  One push of the joystick is one hop. Some turtles dive, and a tasty fly is
  worth extra.
- **Brick Bonk**: a nod to Breakout. Bat the ball and knock down the wall.
  Joystick moves the bat (push further to go faster), A: launch. Catch the
  falling capsules for a wide bat, multi-ball or a slow ball.
- **Moon Hopper**: a nod to Lunar Lander. Set your lander down gently and
  upright on a pad, where the narrower pads pay more. Joystick left/right
  tilts, up or A: thrust. Watch your fuel, and the wind on later levels.
- **Canyon Raider**: a nod to Scramble. Fly through the caverns, a neon city
  and a tunnel maze, then wreck the base. Joystick flies, hold A for the laser,
  B: bomb. Shoot fuel tanks to refuel, and fly into people to rescue them (do
  not shoot them!).
- **Road Rascal**: a nod to Spy Hunter. Race down a winding road, seeing off
  the road bullies but leaving the innocent motorists alone. Joystick steers
  and sets speed, hold A for the guns, B: special weapon, SELECT: change
  between low and high gear. Drive up the back of the weapons van for the next
  upgrade: oil slick, smoke screen, missiles or armour plate.
- **The Blue Baron**: a nod to 1942, moved back to 1917. Take your biplane over
  the front, tussle with the Red Baron and bring down the big bombers and
  zeppelins. Joystick flies, hold A for the guns, B: barrel roll to dodge,
  SELECT: drop a carried bomb. Shoot the yellow planes for power-ups.
- **Busy Bar**: a nod to Tapper. Four bars, a crowd of thirsty regulars and not
  one glass to be dropped. Joystick up/down changes bar, left/right runs along it
  for empties and tips, hold A to pour and let go when the glass is full, B: ring
  the bell to send everyone back a few steps (once a round). Cheers!
- **Space Battle**: a nod to Galaga, with a talkative enemy in the spirit of
  Gorf. Alien squadrons loop in, form up and then swoop at you. Joystick moves,
  hold A or B to fire. From stage 2 a green boss may open a tractor beam and
  carry off your fighter (if you have a spare): shoot that boss while it is
  swooping to win it back and fly as a pair, with double the firepower. Stage 3,
  and every fourth stage after it, is a challenge stage with no shooting back,
  so hit all 20 for a bonus.
- **Pinball Wizard**: a magic pinball table. Pull the joystick down and let go
  (or press SELECT) to plunge the ball, then work the two wand flippers with
  B and A (or joystick left and right); joystick up nudges the table. Light the
  six W-I-Z-A-R-D lanes for a bigger bonus multiplier (up to x5), light all three
  stars for a bonus, and bump the red, blue and yellow spell bumpers. Catch a ball
  in the cauldron: the third one starts multiball, and the next ball in it is the
  jackpot. You get three balls, a ball save in the first few seconds, and an extra
  ball for a high score. Pause with START if you want to quit (SELECT).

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
| Busy Bar | hold to pour, let go when full | ring the bell (once a round) | - |
| Space Battle | fire | fire | - |
| Pinball Wizard | right flipper | left flipper | plunge the ball |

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

The script copies `code.py`, `arcade/`, `games/` and `voice/` only, so create the empty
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
python src/sim/run_hopper.py
python src/sim/run_raider.py
python src/sim/run_rascal.py
python src/sim/run_baron.py
python src/sim/run_busybar.py
python src/sim/run_space.py
python src/sim/run_pinball.py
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
- `src/board/voice/`: Space Battle's spoken lines (8 kHz WAV). `src/tools/make_voice.py` rebuilds them from
  recordings. Speech plays only with sound on, through headphones or the speaker, and every line is also shown
  on screen
- `src/board/arcade/config.py`: settings, including `JOY_INVERT_X/Y` if the joystick feels backwards
- `src/deploy.ps1`: copy to the board
- `src/sim/`: desktop simulator and tests
