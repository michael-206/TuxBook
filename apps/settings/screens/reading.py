from guizero import TitleBox, Text, Combo, TextBox
import configparser
from pathlib import Path
config = configparser.ConfigParser()
config_path = Path(__file__).resolve().parent.parent.parent.parent / "config.ini"

config.read(config_path)

def update_setting(setting, value):
    print(f"Setting {setting} to {value}")


FONTS = ['Helvetica','Arial','Times New Roman', 'Georgia', 'Courier','Monaco', 'Comic Sans MS', 'Impact']

SECTIONS = [
    ("Heading 1",    "Reading.H1"),
    ("Heading 2",    "Reading.H2"),
    ("Regular Text", "Reading.P"),
    ("Bold Text",    "Reading.B"),
    ("Italic Text",  "Reading.I"),
]

DEFAULT_SIZE = "32"
DEFAULT_FONT = "Helvetica"


def save_config():
    with open(config_path, "w") as f:
        config.write(f)


def update_setting(section, key, widget):
    """Called by the widgets whenever their value changes."""
    value = str(widget.value).strip()

    if key == "size":
        # TextBox fires on every keystroke, so ignore partial/invalid input
        if not value.isdigit() or not (4 <= int(value) <= 200):
            return

    if not config.has_section(section):
        config.add_section(section)

    config[section][key] = value
    save_config()
    print(f"Set {section}.{key} = {value}")


def make_handler(section, key, widget):
    def handler():
        update_setting(section, key, widget)
    return handler


def build_read_settings(parent, kwargs):
    for title, section in SECTIONS:
        box = TitleBox(parent, width='fill', height='fill', text=title, layout='grid')

        size = config.get(section, 'size', fallback=DEFAULT_SIZE)
        font = config.get(section, 'font', fallback=DEFAULT_FONT)
        if font not in FONTS:
            font = DEFAULT_FONT

        # size setting
        Text(box, text="Text Size:", size=32, grid=[0, 0])
        size_box = TextBox(box, width=10, grid=[0, 1])
        size_box.value = size
        size_box.update_command(make_handler(section, "size", size_box))

        # font setting
        Text(box, text="Font:", size=32, grid=[1, 0])
        font_combo = Combo(box, options=FONTS, selected=font, width='fill', height='fill', grid=[1, 1])
        font_combo.update_command(make_handler(section, "font", font_combo))

        box.text_size = 32
        box.tk.pack_configure(padx=10, pady=10)
        box.tk.columnconfigure(0, weight=1)
        box.tk.columnconfigure(1, weight=1)

    for child in parent.children:
        child.text_size = 32


