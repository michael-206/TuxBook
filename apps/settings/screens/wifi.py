from guizero import Text
import devicectl as dc

def build_wifi(parent, kwargs):
    wifi = dc.wifi.current()
    enabled = Text(parent, text=f"{f'Conncted to {wifi['ssid']}' if wifi['enabled'] else 'Wifi Not Connected or Unavailable'}")
