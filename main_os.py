import configparser
import importlib
import json
import os
from pathlib import Path
from guizero import App, Box, Text, PushButton
from icon_button import IconButton
import datetime
import platform
from onscreen_keyboard import OnScreenKeyboard

# Get the directory of the current file
BASE_DIR = Path(__file__).parent.resolve()

config = configparser.ConfigParser()
config_path = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "config.ini"
)
config.read(config_path)

pinned_app_1 = config["PINNED_APPS"]["app1"]
pinned_app_2 = config["PINNED_APPS"]["app2"]
pinned_app_3 = config["PINNED_APPS"]["app3"]

root = App(title="Linux Ereader OS", width=1072, height=1448, bg="#ffffff")
# Force app window to take focus on startup and keep it
root.full_screen = True
root.tk.focus_force()

root.tk.option_add("*Button.borderWidth", 0)
root.tk.option_add("*Button.highlightThickness", 0)
root.tk.option_add("*Button.relief", "flat")

def get_app_info(name):
    app_path = os.path.join("apps", name)
    info_path = os.path.join(app_path, "info.json")

    with open(info_path, "r") as file:
        info = json.load(file)

    return info

def get_app_icon(name):
    app_path = os.path.join("apps", name)
    info_path = os.path.join(app_path, "info.json")

    with open(info_path, "r") as file:
        info = json.load(file)

    return os.path.join(app_path, info["icon"])



# --------------------------------------------------
# Header
# --------------------------------------------------

header = Box(root, align="top", width="fill", height=80)



header_text = Text(header, align="left", text="00:00", size=48)

search_icon = PushButton(header, align="right", image='apps/search/search.png', command=lambda: load_app('search'))
sync_icon = PushButton(header, align="right", image='sync.png', command=lambda: load_app('settings', data='sync'))
wifi_icon = PushButton(header, align="right", image='images/wi-fi.png', command=lambda: load_app('settings', data='wifi'))
bell_icon = PushButton(header, align="right", image='images/bell.png')
keyboard_icon = PushButton(header, align="right", image='images/keyboard.png', height=64, width=86, command=lambda: keyboard.toggle())

header_stuff = [header_text, search_icon, sync_icon, wifi_icon, bell_icon, keyboard_icon]

for item in header_stuff:
    item.tk.pack_configure(padx=10, ipady=10)
    print(item)
    print(type(item))
# --------------------------------------------------
# Bottom navigation
# --------------------------------------------------


bottom_bar = Box(root, align="bottom", layout="grid", width="fill", height=120)

line = Box(root, height=2, width="fill", align="bottom")
line.bg = "black"

ICON_SIZE = (64, 64)  # icon size in the bottom bar; tweak to taste

home_button = IconButton(
    bottom_bar,
    icon_size=ICON_SIZE,
    pady=2,
    text="Home",
    grid=[0, 0],
    image=get_app_icon("home"),
    command=lambda: load_app("home"),
)

pinned_button_1 = IconButton(
    bottom_bar,
    icon_size=ICON_SIZE,
    pady=2,
    text=get_app_info(pinned_app_1)["name"],
    grid=[1, 0],
    image=get_app_icon(pinned_app_1),
    command=lambda: load_app(pinned_app_1),
)

pinned_button_2 = IconButton(
    bottom_bar,
    icon_size=ICON_SIZE,
    pady=2,
    text=get_app_info(pinned_app_2)["name"],
    grid=[2, 0],
    image=get_app_icon(pinned_app_2),
    command=lambda: load_app(pinned_app_2),
)

pinned_button_3 = IconButton(
    bottom_bar,
    icon_size=ICON_SIZE,
    pady=2,
    text=get_app_info(pinned_app_3)["name"],
    grid=[3, 0],
    image=get_app_icon(pinned_app_3),
    command=lambda: load_app(pinned_app_3),
)

apps_button = IconButton(
    bottom_bar,
    icon_size=ICON_SIZE,
    pady=2,
    text="Apps",
    grid=[4, 0],
    image=get_app_icon("all_apps"),
    command=lambda: load_app("all_apps"),
)

# Configure the 5 grid columns to expand equally across the full width
for i in range(5):
    bottom_bar.tk.grid_columnconfigure(i, weight=1, uniform="buttons")
bottom_bar.tk.grid_rowconfigure(0, weight=1)

# Make each button fill its grid cell completely
buttons = [
    home_button,
    pinned_button_1,
    pinned_button_2,
    pinned_button_3,
    apps_button,
    ]

def wrap_button_text(event):
    wraplength = max(1, event.width // len(buttons) - 16)
    for btn in buttons:
        if btn.tk.cget("wraplength") != wraplength:
            btn.tk.configure(wraplength=wraplength)


bottom_bar.tk.bind("<Configure>", wrap_button_text)

for btn in buttons:
    btn.tk.grid(sticky="nsew")
    btn.tk.configure(
        font=("Arial", 20),
        foreground="#000000",
        background="#ffffff",
        activeforeground="#000000",
        activebackground="#ffffff",
        justify="center",
        anchor="center",
    )


def update_pinned_apps():
    config.read(BASE_DIR / "config.ini")

    p1 = config["PINNED_APPS"]["app1"]
    p2 = config["PINNED_APPS"]["app2"]
    p3 = config["PINNED_APPS"]["app3"]


    pinned_button_1.text = get_app_info(p1)["name"]
    pinned_button_1.when_clicked =lambda: load_app(p1)
    pinned_button_1.image = get_app_icon(p1)
    pinned_button_2.text = get_app_info(p2)["name"]
    pinned_button_2.when_clicked =lambda: load_app(p2)
    pinned_button_2.image = get_app_icon(p2)
    pinned_button_3.text = get_app_info(p3)["name"]
    pinned_button_3.when_clicked =lambda: load_app(p3)
    pinned_button_3.image = get_app_icon(p3)



# --------------------------------------------------
# Content area
# --------------------------------------------------

content_frame = Box(root, align="top", width="fill", height="fill")


# --------------------------------------------------
# On-screen keyboard
# --------------------------------------------------

keyboard = OnScreenKeyboard(root.tk, nav_height=120)


# --------------------------------------------------
# App loading
# --------------------------------------------------


def load_app(app_name, data=None):

    if platform.system() == "Linux":
        root.tk.after_idle(lambda: update("full", "GC16"))

    print("app loading in progress")

    app_path = os.path.join("apps", app_name)
    info_path = os.path.join(app_path, "info.json")

    with open(info_path, "r") as file:
        info = json.load(file)

    entrypoint = info["entrypoint"]
    load_screen(app_name, entrypoint, data=data)


def load_screen(app_name, screen_name, data=None):
    # Wipe all child widgets from the frame.
    for widget in content_frame.tk.winfo_children():
        widget.destroy()
    content_frame.children.clear()

    # Import screen dynamically
    screen = importlib.import_module(f"apps.{app_name}.{screen_name}")

    def navigate(destination, data=None):
        load_screen(app_name, destination, data=data)

    screen.build(
        content_frame,
        navigate=navigate,
        load_app=load_app,
        update_pinned_apps=update_pinned_apps,
        get_app_icon=get_app_icon,
        get_app_info=get_app_info,
        update=update,
        data=data,
    )


# --------------------------------------------------
# Start OS
# --------------------------------------------------


def get_time():
    if header_text.value != datetime.datetime.now().strftime("%H:%M"):
        header_text.value = datetime.datetime.now().strftime("%H:%M")
        update()
    else:
        pass


# Import the display bridge after the GUI is created.
if platform.system() == "Linux":
    from display_bridge import update, request_update  # request_update: old name, in case other code calls it
    from touch_bridge import start_touch_reader

    start_touch_reader()
    print("GUI DISPLAY:", os.environ.get("DISPLAY"), flush=True)

    # after_idle: let Tk finish redrawing before the frame gets grabbed
    root.tk.bind_all("<ButtonRelease-1>", lambda e: root.tk.after_idle(update))
else:
    from ui_scale import SCALE, s, apply_scale
    apply_scale(root)

    def update(*args, **kwargs):
        print('refreshing')

    def request_update(**kwargs):
        print('refreshing')

header_text.repeat(1000, get_time)

load_app("home")

root.display()