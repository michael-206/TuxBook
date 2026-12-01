from guizero import Text, Box, PushButton, TitleBox
import devicectl as dc

def connect(network):
    pass

def disconnect_wifi():
    print("Disconnecting...", flush=True)

def build_wifi(parent, kwargs):
    current = TitleBox(parent, text="Current Wifi", width='fill', layout="grid")
    current.tk.config(font=(None, 48))

    wifi = dc.wifi.current()

    if wifi['enabled']:

        ssid = Text(current, text=wifi['ssid'], size=32, grid=[0,0], align='left')
        security = Text(current, text=str(wifi['security']) + " - " + str(wifi['signal']), size=24, grid=[0,1], align='left', color=(100,100,100))

        disconnect = PushButton(current, text="Disconnect", grid=[2,0,1,2], command=lambda: disconnect_wifi(), align='right', padx=20, pady=20)
        disconnect.text_color = "white"
        disconnect.bg = "black"
        disconnect.text_size = 32
    else:
        text = Text(current, text='Wifi not connected or unavailable', size=32)

    networks = []

    other_networks = TitleBox(parent, text="Available Networks", width='fill', height='fill')
    other_networks.tk.config(font=(None, 48))
    
    for i, network in enumerate(dc.wifi.scan()[:5]):
        entry = {}
        entry['parent'] = Box(other_networks, width='fill', layout='grid')
        entry['name'] = Text(entry['parent'], text=network['ssid'], size=32, grid=[0,0], align='left')
        entry['other'] = Text(entry['parent'], text=f"{network['security']} -{network['signal']} dBm", size=24, grid=[0,1], align='left', color=(100,100,100))
        #entry['btn'] = PushButton(entry['parent'], text="Connect", grid=[2,0,1,2], command=lambda net=network: connect(net), align='right', padx=20, pady=20)
        entry['btn'] = PushButton(entry['parent'], text="Connect", grid=[2,0,1,2], command=lambda: print("clicked", flush=True), align='right', padx=20, pady=20)
        entry['btn'].text_color = "white"
        entry['btn'].bg = "black"
        entry['btn'].text_size = 32
        entry['parent'].tk.columnconfigure(1, weight=1)
        networks.append(entry)
        
    current.tk.pack_configure(padx=10, pady=10)
    other_networks.tk.pack_configure(padx=10, pady=10)
    current.tk.columnconfigure(1, weight=1)
