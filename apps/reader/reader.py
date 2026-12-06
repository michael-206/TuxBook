from tkinter import Scrollbar
from guizero import TextBox, Box, PushButton
from database import Book, Chapter, db
import datetime
from bs4 import BeautifulSoup

def find_scrollbar(textbox):
    # guizero wraps multiline textboxes in a frame, scrollbar lives in there
    for child in textbox.tk.master.winfo_children():
        if isinstance(child, Scrollbar):
            return child

def render_html(text_widget, html):
    soup = BeautifulSoup(html, "html.parser")
    text_widget.config(state="normal")
    text_widget.delete("1.0", "end")

    # define styles once
    text_widget.tag_configure("h1", font=("Georgia", 48, "bold"), spacing3=20)
    text_widget.tag_configure("h2", font=("Georgia", 36, "bold"), spacing3=14)
    text_widget.tag_configure("p",  font=("Georgia", 32), spacing3=14, lmargin1=0)
    text_widget.tag_configure("b",  font=("Georgia", 32, "bold"))
    text_widget.tag_configure("i",  font=("Georgia", 32, "italic"))

    def walk(node, tags=()):
        if isinstance(node, str):
            text_widget.insert("end", node, tags)
            return
        name = node.name
        new_tags = tags
        if name in ("h1", "h2", "h3", "p"):
            new_tags = tags + ("h2" if name == "h3" else name,)
        elif name in ("b", "strong"):
            new_tags = tags + ("b",)
        elif name in ("i", "em"):
            new_tags = tags + ("i",)
        elif name == "br":
            text_widget.insert("end", "\n")
        for child in node.children:
            walk(child, new_tags)
        if name in ("h1", "h2", "h3", "p", "div"):
            text_widget.insert("end", "\n")

    walk(soup.body or soup)
    text_widget.config(state="disabled")
    text_widget.yview_moveto(0)

def build(parent, **kwargs):
    navigate = kwargs['navigate']
    book_id = kwargs['data']

    book = Book.get(Book.id == book_id)


    print("TITLE:", book.title)

    for chapter in book.chapters:
        print(f'Chapter {chapter.id}: {chapter.title}')

    app = Box(parent, width='fill', height='fill', layout='grid')

    chapter = Chapter.get(Chapter.chapter_num == book.current_ch)

    box = TextBox(app, multiline=True, scrollbar=True, width="fill", height=10, grid=[0,0,3,1])
    box.tk.config(wrap="word", state="disabled")
    #box.text_size = 32

    render_html(box.tk, chapter.html)

    def callback(event_data):
        
        print(event_data.x)

    def change_page(direction):
        top, bottom = box.tk.yview()
        at_start = top <= 0.001
        at_end = bottom >= 0.999

        scroll_by = 0.9

        # only change chapter when paging past the edge in that direction
        if (direction > 0 and at_end) or (direction < 0 and at_start):
            new_ch = int(book.current_ch) + direction
            if not (0 <= new_ch < len(book.chapters)):
                return
            book.current_ch = new_ch
            book.save()

            chapter = Chapter.get(Chapter.chapter_num == book.current_ch)

            box.tk.config(state="normal")
            render_html(box.tk, chapter.html)
            box.tk.config(state="disabled")

            box.tk.update_idletasks()                         # let Tk lay out the new text first
            box.tk.yview_moveto(0.0 if direction > 0 else 1.0)  # Next: start of chapter, Prev: last page
        else:
            new_top = ((bottom - top) * scroll_by * direction) + top
            box.tk.yview_moveto(max(0.0, min(new_top, 1.0)))
    '''
    prev_button = PushButton(app, text="Prev", height=1, width='fill', grid=[0,1], command=change_page, args=[-1], padx=30, pady=20)
    exit_button = PushButton(app, text="Exit", height=1, width='fill', grid=[1,1], command=navigate, args=['main'], padx=30, pady=20)
    next_button = PushButton(app, text="Next", height=1, width='fill', grid=[2,1], command=change_page, args=[1], padx=30, pady=20)

    prev_button.text_size = 32
    exit_button.text_size = 32
    next_button.text_size = 32
    '''
    #app.tk.grid_rowconfigure(0, weight=1)
    #app.tk.grid_rowconfigure(1, weight=0)

    sb = find_scrollbar(box)
    if sb:
        sb.config(width=0)

    for col in range(3):
        app.tk.grid_columnconfigure(col, weight=1)

    # make the textbox actually stick to all four edges of its cell
    box.tk.grid_configure(sticky="nsew")
    box.tk.grid_configure(padx=8, pady=4)
    box.tk.config(borderwidth=0, highlightthickness=0)

    def on_tap(event):
        w = box.winfo_width()
        if event.x < w / 3:
            change_page(-1)             # left third: previous page
        elif event.x > w * 2 / 3:
            change_page(1)              # right third: next page
        else:
            navigate('main')            # middle third: exit
        return "break"                  # stop Tk's default click handling

    box.bind("<Button-1>", on_tap)
    # block text selection and drag-selecting
    for seq in ("<B1-Motion>", "<Double-Button-1>", "<Triple-Button-1>"):
        box.bind(seq, lambda e: "break")
