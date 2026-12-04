import os

import threading

def _preload():
    import openai  # just warms the import cache

from dotenv import load_dotenv
from guizero import PushButton, Text, TextBox, Box

load_dotenv()

API_KEY = os.getenv("OPENAI_API_KEY")


def ask_chatgpt(q, a):
    from openai import OpenAI

    prompt = q.value
    q.value = ""
    a.value += "You: " + prompt

    a.tk.update_idletasks()   # force a redraw before the slow API call
    with OpenAI() as client:
        response = client.responses.create(
            model="gpt-4o",
            instructions="You are a concise, helpful AI assistant inside an linux based ereader.",
            input=prompt,
        )
        a.value += "AI: " + response.output_text + "\n\n"


def build(parent, **kwargs):
    threading.Thread(target=_preload, daemon=True).start()
    box = Box(parent, width='fill', height='fill', layout='grid')

    question = TextBox(box, width='fill', height=3, multiline=True, grid=[0,0])
    question.text_size = 32

    answer = Text(box, grid=[0,1,2,1], text="", size=32)  # removed align + width

    submit = PushButton(box, width='fill', height=1, text="Submit", command=lambda: ask_chatgpt(question, answer), grid=[1,0])

    submit.text_size = 32
    submit.bg = (200,200,200)

    box.tk.columnconfigure(0, weight=1)
    box.tk.columnconfigure(1, weight=0)
    box.tk.rowconfigure(1, weight=1)

    # stretch widgets to fill their cells, and pin the answer to top-left
    question.tk.grid_configure(sticky="ew")
    answer.tk.grid_configure(sticky="nw")      # n = top, w = left
    answer.tk.config(justify="left", anchor="nw")

    # wrap based on the parent box width, not the label's own width
    def update_wrap(event):
        answer.tk.config(wraplength=max(event.width - 20, 50))

    box.tk.bind("<Configure>", update_wrap)

    box.tk.after(50, lambda: submit.tk.grid_configure(padx=(10, 10)))