from guizero import Box, TextBox, Pushbutton, Text
import os
from pathlib import Path
import configparser
import json

BASE_DIR = Path(__file__).resolve().parents[3]

config = configparser.ConfigParser()
config.read(BASE_DIR / "config.ini")

def build_sync(parent, kwargs):
    pass