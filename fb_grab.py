"""Read Xvfb's framebuffer straight out of shared memory (no X round-trip).

Start Xvfb with:   -fbdir /dev/shm/tuxfb     (directory must exist)
Xvfb then keeps its screen mmap'd as /dev/shm/tuxfb/Xvfb_screen0 (XWD format).
"""
import struct
import numpy as np


class XvfbFramebuffer:
    def __init__(self, path="/dev/shm/tuxfb/Xvfb_screen0"):
        with open(path, "rb") as f:
            hdr = struct.unpack(">25I", f.read(100))   # XWD header, big-endian
        header_size, w, h = hdr[0], hdr[4], hdr[5]
        bpp, bytes_per_line, ncolors = hdr[11], hdr[12], hdr[19]
        if bpp != 32 or bytes_per_line != w * 4:
            raise RuntimeError(f"expected a 24-bit (32bpp) Xvfb screen, got bpp={bpp}")
        offset = header_size + ncolors * 12            # skip header + colormap
        self.width, self.height = w, h
        px = np.memmap(path, dtype=np.uint8, mode="r", offset=offset, shape=(h, w * 4))
        self._px = px.reshape(h, w, 4)                 # [B,G,R,X] per pixel
        self._last = None

    def gray(self, exact=False):
        """Snapshot of the screen as an (h, w) uint8 array.

        Default uses the green channel only: identical to proper grayscale for
        a black/white/gray UI, and ~5x cheaper. exact=True does real luma.
        """
        if not exact:
            return np.ascontiguousarray(self._px[:, :, 1])
        p = self._px
        g = (p[:, :, 0].astype(np.uint16) * 29
             + p[:, :, 1].astype(np.uint16) * 150
             + p[:, :, 2].astype(np.uint16) * 77) >> 8
        return g.astype(np.uint8)

    def grab_if_changed(self, exact=False):
        """Return (gray, bbox) or None if nothing changed since the last call.
        bbox = (x0, y0, x1, y1) of the changed area."""
        g = self.gray(exact)
        if self._last is None:
            bbox = (0, 0, self.width, self.height)
        else:
            diff = g != self._last
            rows = diff.any(axis=1)
            if not rows.any():
                return None
            cols = diff.any(axis=0)
            y0 = int(rows.argmax());  y1 = self.height - int(rows[::-1].argmax())
            x0 = int(cols.argmax());  x1 = self.width - int(cols[::-1].argmax())
            bbox = (x0, y0, x1, y1)
        self._last = g
        return g, bbox
