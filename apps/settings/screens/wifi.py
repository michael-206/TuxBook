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

    enabled = Text(current, text=f"{f'Conncted to {wifi['ssid']}' if wifi['enabled'] else 'Wifi Not Connected or Unavailable'}", size=32, grid=[0,0], align='left')
    security = Text(current, text=f"{f'Security: {wifi['security']}' if wifi['enabled'] else 'Wifi Not Connected or Unavailable'}", size=32, grid=[0,1], align='left')
    strength = Text(current, text=f"{f'Signal: {wifi['signal']}' if wifi['enabled'] else 'Wifi Not Connected or Unavailable'}", size=32, grid=[0,2], align='left')

    disconnect = PushButton(current, text="Disconnect", grid=[1,0,1,3], command=lambda: disconnect_wifi(), align='right')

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
