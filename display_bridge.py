import os

from PIL import Image

from fb_grab import XvfbFramebuffer

# display_bridge.py
import threading, time

WIDTH = 1072
HEIGHT = 1448

# Set DISPLAY_BACKEND=hardware to use a connected IT8951.
BACKEND = os.environ.get("DISPLAY_BACKEND", "virtual").lower()

display = None
DisplayModes = None

if BACKEND == "hardware":
    from IT8951.display import AutoEPDDisplay
    from IT8951.constants import DisplayModes

    # The HD panel is physically 1448 x 1072 in landscape.
    # Rotate the framebuffer into portrait orientation.
    display = AutoEPDDisplay(
        vcom=-2.82,
        rotate="CW",
        spi_hz=24000000,
    )

    print(
        "IT8951 initialized:",
        display.width,
        "x",
        display.height,
    )

    if (display.width, display.height) != (WIDTH, HEIGHT):
        raise RuntimeError(
            f"Unexpected display size: "
            f"{display.width} x {display.height}"
        )

    display.clear()

# Xvfb must be started with:  -fbdir /dev/shm/tuxfb   (see start.sh)
# This module is imported after the GUI exists, so the file is already there.
fb = XvfbFramebuffer(os.environ.get("XVFB_FB", "/dev/shm/tuxfb/Xvfb_screen0"))


def update_display(partial=True, mode=None, exact=False):
    """Push the Xvfb screen to the e-ink panel.

    partial=True   only send what changed; skip the panel entirely if nothing did
    partial=False  full-frame flash (clears ghosting)
    mode           waveform for partial updates; default DU = fast, black/white UI.
                   Pass DisplayModes.GC16 / GL16 for the reader or images.
    exact=True     real luma instead of green-channel (use for colour images)
    """
    if partial:
        hit = fb.grab_if_changed(exact)
        if hit is None:
            return  # identical to last frame: don't touch SPI or the panel
        gray, (x0, y0, x1, y1) = hit
        region = Image.fromarray(gray[y0:y1, x0:x1])
    else:
        gray = fb.gray(exact)
        region, x0, y0 = Image.fromarray(gray), 0, 0

    if display is None:
        # Virtual-only mode: save a preview without hardware.
        Image.fromarray(gray).save("/tmp/linux-ereader-preview.png")
        return

    # Only paste the changed rectangle into the driver's framebuffer.
    display.frame_buf.paste(region, (x0, y0))

    if partial:
        display.draw_partial(mode if mode is not None else DisplayModes.DU)
        #display.draw_partial(DisplayModes.DU)
    else:
        display.draw_full(DisplayModes.GC16)

_dirty = threading.Event()
_mode = [None]

def request_update(mode=None):
    _mode[0] = mode
    _dirty.set()

def _worker():
    n = 0
    while True:
        _dirty.wait(timeout=0.5)       # timeout also catches clock/async changes
        _dirty.clear()
        time.sleep(0.05)               # coalesce bursts into one refresh
        if update_display(mode=_mode[0] or DisplayModes.DU):  # make it return True when it pushed
            n += 1
        if n >= 40:
            update_display(partial=False); n = 0

threading.Thread(target=_worker, daemon=True).start()
