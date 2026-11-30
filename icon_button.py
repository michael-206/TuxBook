"""IconButton: a guizero PushButton that shows an image AND text."""
from guizero import PushButton
from guizero.utilities import GUIZeroImage


class IconButton(PushButton):
    """Drop-in replacement for PushButton.

    Same arguments (grid, align, command, args, ...) plus:
      compound  where the image sits relative to the text:
                "top", "bottom", "left", "right" or "center"
      icon_size (width, height) to resize the image to, or None to keep its
                native size (resizing needs Pillow). This is independent of
                the button's own width/height.

    `.text` and `.image` can be changed at any time without wiping each other.
    """

    def __init__(self, master, text="", image=None, compound="top",
                 icon_size=None, **kwargs):
        # Must be set before PushButton.__init__, which may load the image.
        self._icon_size = icon_size
        super().__init__(master, text=text, image=image, **kwargs)
        self.tk.config(compound=compound)

    # guizero's PushButton clears the text when an image is loaded (and the
    # image when text is set). These overrides keep both.
    def _load_image(self):
        width, height = self._icon_size or (None, None)
        self._image = GUIZeroImage(self._image_source, width, height)
        self._update_tk_image(self._image.tk_image)

    @property
    def text(self):
        return self._text.get()

    @text.setter
    def text(self, value):
        self._text.set(str(value))

    @property
    def image(self):
        return None if self._image is None else self._image.image_source

    @image.setter
    def image(self, value):
        self._image_source = value
        if value is None:
            self._image = None
            self.tk.config(image="")
        else:
            self._load_image()
