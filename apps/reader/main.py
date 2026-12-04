from guizero import Box, Text
from peewee import *
from ...database import Book, Chapter, db


def build(parent, **kwargs):
    navigate = kwargs["navigate"]

    books = Book.select()

    for book in books:
        book_frame = Box(parent, width="fill", border=True, align="top", height=200)

        title = Text(
            book_frame,
            text=book.title,
            size=48,
            align="left",
            width="fill",
        )

        finished = Text(
            book_frame,
            text="Finished" if book.finished else "Unfinished",
            size=24,
            align="right",
        )

        author = Text(
            book_frame,
            text=book.author,
            size=32,
            align="left",
            width="fill",
        )

        size_text = Text(
            book_frame,
            text=f'{book.size} MB',
            size=24,
            align="right",
        )

        print(book.title, book.author, book.size)

        def open_book(book_id, widget=None):
            navigate("reader", data=book_id)

        for widget in (book_frame, title, finished, author, size_text):
            widget.when_clicked = lambda book_id=book.id: open_book(book_id)
