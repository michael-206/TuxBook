from guizero import Text, Box, PushButton
import devicectl as dc

def connect(network):
    pass

def build_wifi(parent, kwargs):
    
    title = Text(parent, text="Current Wifi", size=48, align='left')
    wifi = dc.wifi.current()    
    enabled = Text(parent, text=f"{f'Conncted to {wifi['ssid']}' if wifi['enabled'] else 'Wifi Not Connected or Unavailable'}", size=32)
    channel = Text(parent, text=f"{f'Channel: {wifi['channel']}' if wifi['enabled'] else 'Wifi Not Connected or Unavailable'}", size=32)
    security = Text(parent, text=f"{f'Security: {wifi['security']}' if wifi['enabled'] else 'Wifi Not Connected or Unavailable'}", size=32)
    strength = Text(parent, text=f"{f'Signal: -{wifi['signal']} dBm' if wifi['enabled'] else 'Wifi Not Connected or Unavailable'}", size=32)

    networks = []
    
    for i, network in enumerate(dc.wifi.scan()[:5]):
        entry = {}
        entry['parent'] = Box(parent, width='fill')
        entry['name'] = Text(entry['parent'], text=network['ssid'], size=32, align='left')
        entry['btn'] = PushButton(entry['parent'], text="Connect", align='right', command=lambda network=network: connect(network))

        networks.append(entry)
