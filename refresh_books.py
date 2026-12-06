from database import db, Book, Chapter
from ebooklib import epub
import ebooklib
import os
import datetime

books_list = os.listdir("books/")

Book.delete().where(Book.file_name.not_in(books_list)).execute()

def flatten_toc(toc, out=None):
    if out is None:
        out = {}
    for entry in toc:
        if isinstance(entry, tuple):  # (Section, [children])
            section, children = entry
            out[section.href.split("#")[0]] = section.title
            flatten_toc(children, out)
        elif isinstance(entry, epub.Link):
            out[entry.href.split("#")[0]] = entry.title
    return out

existing = {b.file_name for b in Book.select()}

for count, filename in enumerate(books_list):
    if filename in existing:
        continue
    print(filename)
    epub_book = epub.read_epub("books/" + filename)
    
    title = epub_book.get_metadata("DC", "title")[0][0]
    creator = epub_book.get_metadata("DC", "creator")[0][0]
    size = round(os.path.getsize("books/" + filename) / (1024 * 1024), 1)

    toc_titles = flatten_toc(epub_book.toc)
    
    chapters = []
    for item_id, _ in epub_book.spine:
        item = epub_book.get_item_with_id(item_id)
        if item is None or item.get_type() != ebooklib.ITEM_DOCUMENT:
            continue
        html = item.get_content().decode("utf-8")
        ch_title = toc_titles.get(item.get_name()) or f"Chapter {len(chapters) + 1}"
        chapters.append((ch_title, html))

    with db.atomic():
        db_book = Book.create(
            title=title,
            author=creator,
            file_name=filename,
            current_ch=0,
            ch_progress=0,
            last_opened=datetime.datetime.now(),
            size=size,
            finished=False
        )
        Chapter.insert_many([
            {"book": db_book, "chapter_num": idx, "title": ch_title, "html": ch_html}
            for idx, (ch_title, ch_html) in enumerate(chapters)
        ]).execute()

    print(f"Done {count + 1}/{len(books_list)} Books", end="\r")

db.close()