from guizero import Box, TextBox, PushButton, TitleBox
import requests
from pathlib import Path
import configparser
import json

BASE_DIR = Path(__file__).resolve().parents[3]

config = configparser.ConfigParser()
config.read(BASE_DIR / "config.ini")

def sync():
    token = config['Sync']['token']
    responce = requests.get('http://localhost:8080/sync', headers={"Authorization": f"Bearer {token}"})

    print(responce.json())

def update_token(inputfield):
    responce = requests.post('http://localhost:8080/device/pair', json={"pairing_code": inputfield.value})

    data = responce.json()

    print(data)

    config['Sync']['token'] = data['auth_token']
    with open(BASE_DIR / "config.ini", 'w', encoding='utf-8') as configfile:
        config.write(configfile)

    sync()


def build_sync(parent, kwargs):

    sync_button = PushButton(parent, width='fill', height=5, text='Sync Now', command=sync)
    sync_button.bg = 'black'
    sync_button.text_size = 36
    sync_button.text_color = 'white'

    pair_new_box = TitleBox(parent, width='fill', text="Connect to account")
    pair_new_box.text_size = 32
    pair_new_box.tk.pack_configure(padx=10, pady=10)

    new_code = TextBox(pair_new_box, align='left', width='fill', height=1)
    new_code.text_size = 32
    update_button = PushButton(pair_new_box, align='right', text='Pair and Sync', command=update_token, args=[new_code])
    update_button.text_size = 32
