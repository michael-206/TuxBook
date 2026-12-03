import os
import queue
import threading

import requests
from dotenv import load_dotenv
from guizero import PushButton, Text, TextBox, Box

load_dotenv()

API_KEY = os.getenv("OPENAI_API_KEY")


def ask_chatgpt(prompt):
    response = requests.post(
        "https://api.openai.com/v1/responses",
        headers={
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": "gpt-5.6-luna",
            "input": prompt,
        },
        timeout=30,
    )
    response.raise_for_status()
    data = response.json()
    return data["output"][0]["content"][0]["text"]


def build(parent, **kwargs):

    def request_response(prompt):
        try:
            result_queue.put((ask_chatgpt(prompt), None))
        except requests.RequestException as error:
            result_queue.put((None, f"Request failed: {error}"))
        except (KeyError, IndexError, TypeError, ValueError) as error:
            result_queue.put((None, f"Unexpected response format: {error}"))

    def submit():
        prompt = entry.value.strip()
        if not prompt:
            message.value = "Enter a prompt before submitting."
            return
        if not API_KEY:
            message.value = "Set OPENAI_API_KEY to use ChatGPT."
            return

        message.value = "Thinking..."
        submit_button.enabled = False
        threading.Thread(
            target=request_response,
            args=(prompt,),
            daemon=True,
        ).start()
        parent.after(100, poll_for_response)


    app = Box(parent, width='fill', height='fill', layout='grid')
    app.tk.pack_configure(fill='both', expand=True)
    entry = TextBox(app, width=40, height=2, multiline=True, grid=[0, 0])
    entry.text_size = 32

    submit_button = PushButton(app, text="Submit", command=submit, grid=[1, 0])
    submit_button.text_size = 32

    # message should ASK for almost no height, so the grid decides its size
    message = Text(app, text="", size=32, grid=[0, 1, 2, 1])
    message.tk.config(height='fill', anchor='nw', justify='left')
    result_queue = queue.Queue()

    def poll_for_response():
        try:
            result, error = result_queue.get_nowait()
        except queue.Empty:
            parent.after(100, poll_for_response)
            return

        message.value = error or result
        submit_button.enabled = True

    app.tk.grid_columnconfigure(0, weight=1, minsize=0)
    app.tk.grid_columnconfigure(1, weight=0, minsize=0)
    app.tk.grid_rowconfigure(0, weight=0)
    app.tk.grid_rowconfigure(1, weight=1)

    for child in app.children:
        child.tk.grid_configure(sticky='nsew')

    # padding avoids the resize feedback loop
    message.tk.bind(
        "<Configure>",
        lambda e: message.tk.config(wraplength=max(e.width - 20, 100)),
    )