"""display_bridge.py - push the Xvfb screen to the IT8951 e-ink panel.

Public API (call from main_os):

    from display_bridge import update

    update()                         # partial refresh, DU (fast, black/white)
    update("full")                   # full-frame flash, DU
    update("full", "GC16")           # full flash, 16 grays (clears ghosting)
    update("partial", "GL16")        # partial, 16 grays (reader / images)
    update("partial", "A2")          # fastest, 1-bit, ghosts more
    update(block=True)               # wait until the panel has been driven

Calls are cheap and non-blocking by default: bursts are coalesced into a single
refresh by a background worker, which is the only thread that touches the panel.

Env vars:
    DISPLAY_BACKEND=hardware   use the real IT8951 (default: virtual, PNG preview)
    XVFB_FB=/path/to/Xvfb_screen0
"""
import os
import sys
import threading
import time
import traceback

import numpy as np
from PIL import Image

from fb_grab import XvfbFramebuffer

# ----------------------------------------------------------------- config ---
WIDTH = 1072
HEIGHT = 1448

BACKEND = os.environ.get("DISPLAY_BACKEND", "virtual").lower()
XVFB_FB = os.environ.get("XVFB_FB", "/dev/shm/tuxfb/Xvfb_screen0")
PREVIEW_PATH = "/tmp/linux-ereader-preview.png"

VCOM = -2.82
SPI_HZ = 24_000_000

DEFAULT_MODE = "DU"
GHOST_CLEAR_MODE = "GC16"   # used for the automatic anti-ghosting full refresh
GHOST_CLEAR_EVERY = 40      # partial pushes between automatic full refreshes

ONE_BIT_MODES = {"DU", "A2"}  # these waveforms can only show black or white
THRESHOLD = 200               # gray < THRESHOLD -> black. Higher = thicker strokes

COALESCE_S = 0.05             # merge update() bursts into one refresh
IDLE_POLL_S = 0.5             # also re-check for changes (clock, async redraws)
                              # set to None to only refresh when update() is called

# --------------------------------------------------------------- hardware ---
display = None
DisplayModes = None
VALID_MODES = None  # None = unchecked (virtual backend)

if BACKEND == "hardware":
    from IT8951.display import AutoEPDDisplay
    from IT8951.constants import DisplayModes

    # The HD panel is physically 1448x1072 landscape; rotate into portrait.
    display = AutoEPDDisplay(vcom=VCOM, rotate="CW", spi_hz=SPI_HZ)
    print("IT8951 initialized:", display.width, "x", display.height)

    if (display.width, display.height) != (WIDTH, HEIGHT):
        raise RuntimeError(
            f"Unexpected display size: {display.width} x {display.height}"
        )

    VALID_MODES = {n for n in dir(DisplayModes) if n.isupper()}
    display.clear()

# Xvfb must be started with:  -fbdir /dev/shm/tuxfb   (see start.sh)
fb = XvfbFramebuffer(XVFB_FB)


# ---------------------------------------------------------------- helpers ---
def _resolve_mode(mode):
    """Turn a name / enum value / None into a valid upper-case mode name."""
    if mode is None:
        return DEFAULT_MODE
    if isinstance(mode, str):
        name = mode.strip().upper()
    elif DisplayModes is not None:
        # allow passing DisplayModes.GC16 directly
        name = next((n for n in VALID_MODES if getattr(DisplayModes, n) == mode), None)
    else:
        name = None
    if name is None or (VALID_MODES is not None and name not in VALID_MODES):
        print(
            f"[display_bridge] unknown mode {mode!r}, using {DEFAULT_MODE}. "
            f"Valid: {sorted(VALID_MODES) if VALID_MODES else 'n/a'}",
            file=sys.stderr,
        )
        return DEFAULT_MODE
    return name


def _parse_kind(kind):
    k = str(kind).strip().lower()
    if k in ("full", "f"):
        return True
    if k in ("partial", "p"):
        return False
    raise ValueError(f"kind must be 'partial' or 'full', got {kind!r}")


def _to_bw(arr):
    """Hard threshold to pure black/white (keeps antialiased text from thinning)."""
    return np.where(arr < THRESHOLD, 0, 255).astype(np.uint8)


# ------------------------------------------------------------- render path ---
def _render(full, mode, exact):
    """Grab the frame and drive the panel. Returns True if something was pushed.
    Only ever called from the worker thread."""
    if full:
        gray = fb.gray(exact)
        x0 = y0 = 0
        sub = gray
    else:
        hit = fb.grab_if_changed(exact)
        if hit is None:
            return False  # identical to last frame: skip SPI + panel entirely
        gray, (x0, y0, x1, y1) = hit
        sub = gray[y0:y1, x0:x1]

    if mode in ONE_BIT_MODES:
        sub = _to_bw(sub)

    if display is None:
        # Virtual mode: write a preview instead of driving hardware.
        Image.fromarray(sub if full else gray).save(PREVIEW_PATH, compress_level=1)
        return True

    # Only paste the changed rectangle into the driver's framebuffer.
    display.frame_buf.paste(Image.fromarray(sub), (x0, y0))

    wave = getattr(DisplayModes, mode)
    if full:
        display.draw_full(wave)
    else:
        display.draw_partial(wave)
    return True


# ------------------------------------------------------------ request queue ---
_lock = threading.Lock()
_wake = threading.Event()
_pending = None  # merged request dict, or None


def update(kind="partial", mode=DEFAULT_MODE, block=False, exact=False):
    """Ask for a screen refresh.

    kind   "partial" (only changed area) or "full" (whole-frame flash)
    mode   waveform name: DU (default), A2, DU4, GL16, GC16, ...
    block  wait until the refresh finished
    exact  true luma instead of green-channel (use for colour images)

    Merging rules while a request is still queued: a full request wins over
    partial ones, and the latest mode wins (a full request keeps its own mode).
    """
    global _pending
    full = _parse_kind(kind)
    mode = _resolve_mode(mode)
    done = threading.Event() if block else None

    print('refreshing')

    with _lock:
        if _pending is None:
            _pending = {"full": full, "mode": mode, "exact": exact, "waiters": []}
        else:
            if full or not _pending["full"]:
                _pending["mode"] = mode
            _pending["full"] = _pending["full"] or full
            _pending["exact"] = _pending["exact"] or exact
        if done is not None:
            _pending["waiters"].append(done)

    _wake.set()
    if done is not None:
        done.wait()


def _worker():
    global _pending
    since_full = 0

    while True:
        _wake.wait(timeout=IDLE_POLL_S)
        _wake.clear()
        time.sleep(COALESCE_S)

        with _lock:
            req, _pending = _pending, None

        if req is None:  # idle poll: cheap diff check, usually pushes nothing
            req = {"full": False, "mode": DEFAULT_MODE, "exact": False, "waiters": []}

        try:
            pushed = _render(req["full"], req["mode"], req["exact"])
            if pushed:
                since_full = 0 if req["full"] else since_full + 1
            if since_full >= GHOST_CLEAR_EVERY:
                _render(True, GHOST_CLEAR_MODE, False)
                since_full = 0
        except Exception:
            traceback.print_exc()
        finally:
            for w in req["waiters"]:
                w.set()


threading.Thread(target=_worker, name="display-worker", daemon=True).start()


# ---------------------------------------------- backwards-compatible aliases ---
def request_update(mode=None):
    update("partial", mode)


def update_display(partial=True, mode=None, exact=False):
    update("partial" if partial else "full", mode, block=True, exact=exact)
