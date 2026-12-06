from guizero import Box, Text
from peewee import *
from database import Book, Chapter, db


def build(parent, **kwargs):
    navigate = kwargs["navigate"]

    books = Book.select()

    for book in books:
        book_frame = Box(parent, width="fill", border=True, align="top", height=160, layout='grid')

        title = Text(
            book_frame,
            text=book.title,
            size=48,
            align="left",
            width="fill",
            grid=[0,0]
        )

        finished = Text(
            book_frame,
            text="Finished" if book.finished else "Unfinished",
            size=24,
            align="right",
            grid=[1,0]
        )

        author = Text(
            book_frame,
            text=book.author,
            size=32,
            align="left",
            width="fill",
            grid=[0,1]
        )

        size_text = Text(
            book_frame,
            text=f'{book.size} MB',
            size=24,
            align="right",
            grid=[1,1]
        )

        book_frame.tk.columnconfigure(0, weight=1)
        book_frame.tk.columnconfigure(1, weight=0)

        print(book.title, book.author, book.size)

        def make_open_handler(book_id):
            def handler():
                navigate("reader", data=book_id)
                print('opening book with id:', book_id)
            return handler

        for widget in (book_frame, title, finished, author, size_text):
            print(book.id)
            widget.when_clicked = make_open_handler(book.id)
