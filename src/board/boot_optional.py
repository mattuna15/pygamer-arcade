# OPTIONAL: rename to boot.py to let games save high scores to flash.
#
# Normal start-up  -> the board can write files (scores saved), but your PC
#                     sees CIRCUITPY as read-only.
# Hold SELECT while plugging in / pressing reset -> USB editing mode (PC can
#                     write files, scores are not saved).
# If you ever get stuck: tap reset, then tap again while the LED is yellow
# (safe mode) - boot.py is skipped and you can edit/delete it.
import time
import board
import keypad
import storage

keys = keypad.ShiftRegisterKeys(clock=board.BUTTON_CLOCK, data=board.BUTTON_OUT,
                                latch=board.BUTTON_LATCH, key_count=8,
                                value_when_pressed=True)
select_held = False
end = time.monotonic() + 0.3
while time.monotonic() < end:
    ev = keys.events.get()
    if ev and ev.key_number == 3 and ev.pressed:
        select_held = True
keys.deinit()
if not select_held:
    storage.remount("/", readonly=False)
