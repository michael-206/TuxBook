from guizero import TextBox

def build(parent, **kwargs):

    box = TextBox(parent, width=128)
    box.text_size = 48