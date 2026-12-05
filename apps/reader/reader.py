from tkinter import Scrollbar
from guizero import TextBox, Box, PushButton
from database import Book, Chapter, db
import datetime
from epub_utils import EpubBook

def find_scrollbar(textbox):
    # guizero wraps multiline textboxes in a frame, scrollbar lives in there
    for child in textbox.tk.master.winfo_children():
        if isinstance(child, Scrollbar):
            return child

def build(parent, **kwargs):
    navigate = kwargs['navigate']
    book_id = kwargs['data']

    book = Book.get(Book.id == book_id)
    
    file = EpubBook('books/'+book.file_name)

    print("TITLE:", book.title)

    for chapter in book.chapters:
        print(f'Chapter {chapter.id}: {chapter.title}')

    app = Box(parent, width='fill', height='fill', layout='grid')

    box = TextBox(app, text=file.chapters[int(book.current_ch)]["text"], multiline=True, scrollbar=True, width="fill", height=10, grid=[0,0,3,1])
    box.tk.config(wrap="word", state="disabled")
    box.text_size = 32

    def change_chapter(direction):
        new_ch = int(book.current_ch) + direction
        if not (0 <= new_ch < len(file.chapters)):   # don't go out of bounds
            return
        book.current_ch = new_ch
        book.save()                                   # persist your progress (peewee)

        box.tk.config(state="normal")
        box.value = file.chapters[new_ch]["text"]
        box.tk.config(state="disabled")

    prev_button = PushButton(app, text="Prev", height=1, width='fill', grid=[0,1], command=change_chapter, args=[-1], padx=30, pady=20)
    exit_button = PushButton(app, text="Exit", height=1, width='fill', grid=[1,1], command=navigate, args=['main'], padx=30, pady=20)
    next_button = PushButton(app, text="Next", height=1, width='fill', grid=[2,1], command=change_chapter, args=[1], padx=30, pady=20)

    prev_button.text_size = 32
    exit_button.text_size = 32
    next_button.text_size = 32

    app.tk.grid_rowconfigure(0, weight=1)
    app.tk.grid_rowconfigure(1, weight=0)

    sb = find_scrollbar(box)
    if sb:
        sb.config(width=36)

    for col in range(3):
        app.tk.grid_columnconfigure(col, weight=1)

    # make the textbox actually stick to all four edges of its cell
    box.tk.grid_configure(sticky="nsew")
