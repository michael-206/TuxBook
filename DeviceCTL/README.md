# devicectl

Get/set WiFi & Bluetooth, plus storage, device info and live stats. Linux, macOS, Windows.

## Install
```bash
pip install .            # from this folder
pip install -e .         # editable / dev mode
```

## Use as a library
```python
import devicectl as dc

# WiFi
dc.wifi.is_enabled()                 # True / False / None (unknown)
dc.wifi.current()                    # {'enabled', 'ssid', 'signal', 'security', 'ip'}
dc.wifi.scan()                       # [{'ssid', 'signal', 'security', ...}, ...]
dc.wifi.disable(); dc.wifi.enable()  # or dc.wifi.set_enabled(bool)
dc.wifi.connect("MyNetwork", "hunter2")
dc.wifi.disconnect()

# Bluetooth
dc.bluetooth.is_enabled()
dc.bluetooth.enable(); dc.bluetooth.disable()
dc.bluetooth.paired_devices()
dc.bluetooth.connect("AA:BB:CC:DD:EE:FF")

# Storage / info / stats
dc.storage.partitions()              # every mount with total/used/free/percent
dc.storage.usage("/")                # one path
dc.storage.io()
dc.info.get()                        # hostname, model, OS, CPU, RAM, uptime, IPs, MACs
dc.stats.get()                       # CPU, RAM, swap, net, disk io, battery, temps, top procs
dc.stats.battery(); dc.stats.top_processes(10, by="memory_percent")

# Setters return a truthy Result
r = dc.wifi.disable()
if not r:
    print("nope:", r.message)
```

## Use as a CLI
```bash
devicectl info
devicectl storage --json
devicectl stats --watch 2
devicectl wifi scan
devicectl wifi connect "MyNetwork" -p "hunter2"
devicectl bt devices
python -m devicectl all        # works without installing too
```

## Platform requirements (for the *set* stuff)
| OS      | WiFi                         | Bluetooth                                  |
|---------|------------------------------|--------------------------------------------|
| Linux   | NetworkManager (`nmcli`)     | `bluez` (`bluetoothctl`) + `rfkill`        |
| macOS   | built-in `networksetup`      | `brew install blueutil`                    |
| Windows | `netsh` (run as Admin to toggle; connect needs a saved profile) | PowerShell WinRT radios |

Getters return `None` / empty results (never crash) when a backend is missing.
