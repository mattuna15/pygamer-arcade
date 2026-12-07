# High scores and settings.
# Saved to the microSD card (mounted at /sd) when one is present and readable,
# otherwise to flash where the filesystem is writable. The SD card is always
# writable, even while USB holds CIRCUITPY read-only.
import json
import time
from . import config

SD_PATH = "/sd"
LAST_ERR = ""   # why the SD card could not be used (shown on the menu)


def _note(stage, e):
    """Remember the FIRST reason the card failed (later retries only echo it)."""
    global LAST_ERR
    if not LAST_ERR:
        LAST_ERR = stage + ":" + type(e).__name__ + " " + str(e)


def _mount_sd():
    """Mount the SD card at /sd. Returns True if /sd is usable, else False."""
    import os
    try:
        import storage
        storage.getmount(SD_PATH)    # already mounted (e.g. a second Store)
        return True
    except Exception:
        pass
    stage = "IMPORT"
    card = None
    try:
        import board
        import sdcardio
        import storage
        stage = "SPI"
        try:
            spi = board.SPI()
        except Exception:
            import busio
            spi = busio.SPI(board.SCK, board.MOSI, board.MISO)
        stage = "CARD"
        card = sdcardio.SDCard(spi, board.SD_CS)
        stage = "FAT"
        vfs = storage.VfsFat(card)
        stage = "MOUNT"
        # CircuitPython needs an /sd folder on CIRCUITPY to mount onto. The
        # folder ships with the arcade; recreate it if flash allows writing.
        try:
            os.listdir(SD_PATH)
        except OSError:
            try:
                os.mkdir(SD_PATH)
            except OSError:
                pass
        storage.mount(vfs, SD_PATH)
        return True
    except Exception as e:
        # No card, not FAT, bus busy... fall back to flash quietly, but
        # remember why. Release the chip-select pin so a retry can claim it
        # again (otherwise the retry fails with "D4 in use" and hides the cause).
        _note(stage, e)
        try:
            if card is not None:
                card.deinit()
        except Exception:
            pass
        card = None
        try:
            import gc
            gc.collect()
        except Exception:
            pass
        return False


class Store:
    def __init__(self):
        self.hi = {}
        self.sound = config.DEFAULT_SOUND
        self.lights = config.DEFAULT_LIGHTS
        self.persistent = True
        self.save_err = ""
        self.on_sd = self._try_mount(4)
        self._paths = []
        if self.on_sd:
            self._paths.append(SD_PATH + config.SAVE_FILE)
        self._paths.append(config.SAVE_FILE)
        for p in self._paths:
            try:
                with open(p) as f:
                    d = json.load(f)
                self.hi = d.get("hi", {})
                self.sound = d.get("sound", self.sound)
                self.lights = d.get("lights", self.lights)
                break
            except Exception:
                pass
        # Make sure the first save works so the menu warning is accurate.
        self.save()

    def _try_mount(self, tries):
        # The card can take a moment to wake up on a cold boot, so retry.
        for i in range(tries):
            if _mount_sd():
                return True
            if i < tries - 1:
                time.sleep(0.25)
        return False

    def status(self):
        """One short line for the menu: where scores go, or why not."""
        if self.on_sd and self.persistent:
            return "SCORES: SD CARD OK"
        if self.on_sd:
            return "SD WRITE: " + self.save_err
        return "NO SD: " + (LAST_ERR or "NOT FOUND")

    def get_hi(self, game_id):
        return int(self.hi.get(game_id, 0))

    def submit(self, game_id, score):
        """Record a score. Returns True if it is a new high score."""
        if score > self.get_hi(game_id):
            self.hi[game_id] = int(score)
            self.save()
            return True
        return False

    def save(self):
        if not self.on_sd and self._try_mount(1):
            self.on_sd = True
            self._paths.insert(0, SD_PATH + config.SAVE_FILE)
        data = {"hi": self.hi, "sound": self.sound, "lights": self.lights}
        ok = False
        for p in self._paths:
            try:
                with open(p, "w") as f:
                    json.dump(data, f)
                ok = True
                break
            except Exception as e:
                self.save_err = type(e).__name__ + " " + str(e)
        # If nothing could be written (USB read-only, no card) scores last
        # until power-off and the menu shows a warning.
        self.persistent = ok
