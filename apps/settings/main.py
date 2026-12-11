import configparser
from pathlib import Path
from .screens import about, sync, dev, pinned_apps, wifi, reading
from guizero import Box
from icon_button import IconButton

BASE_DIR = Path(__file__).resolve().parents[2]

config = configparser.ConfigParser()
config.read(BASE_DIR / "config.ini")

def select_pinned_app(number, app_name, update_pinned_apps):
    config["PINNED_APPS"][f"app{number}"] = app_name

    with open(BASE_DIR / "config.ini", "w") as file:
        config.write(file)

    update_pinned_apps()

settings_options = ["Wifi", "Sync", "Reading", "Pinned Apps", "About", "Developer"]  # list = stable order

SCREENS = {
    "Wifi": wifi.build_wifi,
    "Sync": sync.build_sync,
    "Reading": reading.build_read_settings,
    "Pinned Apps": pinned_apps.build_pinned_apps,
    "About": about.build_about,
    "Developer": dev.build_dev,
}

def load_setting_screen(name, parent, kwargs):
    for child in list(parent.children):   # copy, so removal doesn't skip items
        child.destroy()

    SCREENS[name](parent, kwargs)

def build(parent, **kwargs):

    data = kwargs['data']

    sidebar = Box(parent, width=parent.tk.winfo_width() // 3, height="fill", align='left')
    bottom_border = Box(parent, width=2, height='fill', align="left")
    bottom_border.bg = "black"

    options = Box(parent, height='fill', align='right', width='fill')
    if data == 'wifi':
        wifi.build_wifi(options, kwargs)
    elif data == 'sync':
        sync.build_sync(option, kwargs)
    elif data == 'pinned_apps':
        pinned_apps.build_pinned_apps(option, kwargs)
    elif data == 'dev':
        dev.build_dev(option, kwargs)
    elif data == 'reading':
        reading.build_read_settings(option, kwargs)
    else:
        about.build_about(options, kwargs)

    for i, option in enumerate(settings_options):
        i = IconButton(
            sidebar,
            width='fill',
            text=option,
            command=lambda opt=option: load_setting_screen(opt, options, kwargs),  # opt=option freezes the value
            pady = 20
        )
        i.text_size = 32
