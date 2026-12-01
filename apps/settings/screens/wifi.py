from guizero import Text, Box, PushButton, TitleBox
import devicectl as dc

def connect(network):
    pass

def disconnect_wifi():
    print("Disconnecting...")

def build_wifi(parent, kwargs):
    current = TitleBox(parent, text="Current Wifi", width='fill', layout="grid")
    current.tk.config(font=(None, 48))

    wifi = dc.wifi.current()

    if wifi['enabled']:

        enabled = Text(current, text=wifi['ssid'], size=32, grid=[0,0], align='left')
        security = Text(current, text=wifi['security'] + " - " + wifi['signal'], size=24, grid=[0,1], align='left', color=(100,100,100))

        disconnect = PushButton(current, text="Disconnect", grid=[2,0,1,2], command=lambda: disconnect_wifi())
    else:
        text = Text(current, text='Wifi not connected or unavailable', size=32)

    networks = []

    other_networks = TitleBox(parent, text="Available Networks", width='fill', height='fill')
    other_networks.tk.config(font=(None, 48))
    
    for i, network in enumerate(dc.wifi.scan()[:5]):
        entry = {}
        entry['parent'] = Box(other_networks, width='fill')
        entry['border'] = Box(other_networks, width='fill', height='2')  # fixed parent
        entry['border'].bg = "black"
        entry['name'] = Text(entry['parent'], text=network['ssid'], size=32, align='left')
        entry['btn'] = PushButton(entry['parent'], text="Connect", align='right', command=lambda network=network: connect(network))

        networks.append(entry)
        
    current.tk.pack_configure(padx=10, pady=10)
    other_networks.tk.pack_configure(padx=10, pady=10)
