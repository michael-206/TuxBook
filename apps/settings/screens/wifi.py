from guizero import Text
import devicectl as dc

def build_wifi(parent, kwargs):
    enabled = Text(parent, text=f"{f"Conncted to {dc.wifi.current()}" if dc.wifi.is_enabled() else "Wifi Not Connected or Unavailable"}")