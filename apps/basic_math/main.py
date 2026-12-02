from guizero import Box, Text, PushButton

layout = [[1,2,3,'+'], [4,5,6,'-'], [7,8,9,'*'], ['.',0,'/','=']]

content = ''

current_ex = ''

def is_string_int(s):
    try:
        int(s)
        return True
    except ValueError:
        return False

def add(value, update, field):
    global current_ex 
    if value != '=':
        current_ex += f"{value}{"" if is_string_int(value) else " "}"
        field.value += f"{"" if is_string_int(value) else " "}{value}{"" if is_string_int(value) else " "}"
    else:
        field.value += f"\n={eval(current_ex)}\n"
        current_ex = ''
    lines = field.value.splitlines(keepends=True)
    while len(lines) > 7:
        lines.pop(0)
    field.value = "".join(lines)

    update()

def calc():
    pass

def build(parent, **kwargs):
    update = kwargs['update']
    print(update)
    answerfield = Text(parent, text='', height=8, size=32, align='top')
    button_box = Box(parent, layout='grid', width='fill', height='fill', align='bottom')
    buttons = []
    for y, row in enumerate(layout):
        for x, button in enumerate(row):
            print(button)
            btn = PushButton(button_box, text=str(button), grid=[x,y], command=lambda value=button : add(str(value), update, answerfield), width='fill', height='3')
            btn.text_size = 32
            buttons.append(btn)
            btn = None

    for i in range(4):
        button_box.tk.grid_rowconfigure(i, weight=1, uniform="row")
        button_box.tk.grid_columnconfigure(i, weight=1, uniform="column")
    for btn in buttons:
        btn.tk.grid(sticky="nsew")
