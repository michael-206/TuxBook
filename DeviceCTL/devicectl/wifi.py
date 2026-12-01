"""WiFi: get/set power, current network, scan, connect, disconnect.

Backends: nmcli (Linux), networksetup (macOS), netsh (Windows).
"""
import json
import re
import socket
from typing import Optional

import psutil

from ._utils import SYSTEM, Result, run, unsupported


def _mac_device() -> str:
    r = run(["networksetup", "-listallhardwareports"])
    if not r:
        return "en0"
    m = re.search(r"Hardware Port: (?:Wi-Fi|AirPort)\s*\nDevice: (\w+)", r.message)
    return m.group(1) if m else "en0"


def _win_iface() -> str:
    r = run(["netsh", "wlan", "show", "interfaces"])
    m = re.search(r"^\s*Name\s*:\s*(.+)$", r.message, re.M) if r else None
    return m.group(1).strip() if m else "Wi-Fi"


# ------------------------------------------------------------------ GET ---
def is_enabled() -> Optional[bool]:
    """True / False, or None if it can't be determined."""
    if SYSTEM == "Linux":
        r = run(["nmcli", "radio", "wifi"])
        return r.message.strip() == "enabled" if r else None
    if SYSTEM == "Darwin":
        r = run(["networksetup", "-getairportpower", _mac_device()])
        return r.message.strip().endswith(": On") if r else None
    if SYSTEM == "Windows":
        r = run(["netsh", "interface", "show", "interface", _win_iface()])
        return "Enabled" in r.message if r else None
    return None


def current() -> dict:
    """Info about the network you're connected to right now."""
    info = {"enabled": is_enabled(), "ssid": None, "signal": None, "security": None, "ip": None}
    if SYSTEM == "Linux":
        r = run(["nmcli", "-t", "-f", "ACTIVE,SSID,SIGNAL,SECURITY", "dev", "wifi"])
        if r:
            for line in r.message.splitlines():
                p = re.split(r"(?<!\\):", line)
                if len(p) >= 4 and p[0] == "yes":
                    info.update(ssid=p[1].replace("\\:", ":"), signal=f"{p[2]}%", security=p[3] or "open")
                    break
    elif SYSTEM == "Darwin":
        r = run(["networksetup", "-getairportnetwork", _mac_device()])
        if r and ":" in r.message and "not associated" not in r.message.lower():
            info["ssid"] = r.message.split(":", 1)[1].strip()
    elif SYSTEM == "Windows":
        r = run(["netsh", "wlan", "show", "interfaces"])
        if r:
            for key, field in (("SSID", "ssid"), ("Signal", "signal"), ("Authentication", "security")):
                m = re.search(rf"^\s*{key}\s*:\s*(.+)$", r.message, re.M)
                if m:
                    info[field] = m.group(1).strip()
    for name, addrs in psutil.net_if_addrs().items():
        if re.match(r"(wl|wlan|wi-?fi|en0)", name, re.I):
            for a in addrs:
                if a.family == socket.AF_INET:
                    info["ip"] = a.address
    return info


def scan() -> list:
    """Nearby networks, strongest first: [{'ssid', 'signal', 'security', ...}]."""
    nets = []
    if SYSTEM == "Linux":
        run(["nmcli", "dev", "wifi", "rescan"])
        r = run(["nmcli", "-t", "-f", "SSID,SIGNAL,SECURITY,CHAN", "dev", "wifi", "list"])
        if r:
            for line in r.message.splitlines():
                p = re.split(r"(?<!\\):", line)
                if len(p) >= 4 and p[0]:
                    nets.append({"ssid": p[0].replace("\\:", ":"), "signal": int(p[1] or 0),
                                 "security": p[2] or "open", "channel": p[3]})
    elif SYSTEM == "Darwin":
        r = run(["system_profiler", "SPAirPortDataType", "-json"], timeout=60)
        if r:
            try:
                data = json.loads(r.message)
                for card in data["SPAirPortDataType"][0].get("spairport_airport_interfaces", []):
                    for n in card.get("spairport_airport_other_local_wireless_networks", []):
                        nets.append({"ssid": n.get("_name"), "signal": None,
                                     "channel": n.get("spairport_network_channel"),
                                     "security": n.get("spairport_security_mode")})
            except (KeyError, ValueError, IndexError):
                pass
    elif SYSTEM == "Windows":
        r = run(["netsh", "wlan", "show", "networks", "mode=bssid"])
        if r:
            for block in re.split(r"\n(?=SSID \d+ :)", r.message):
                ssid = re.search(r"SSID \d+ : (.*)", block)
                sig = re.search(r"Signal\s*:\s*(\d+)%", block)
                auth = re.search(r"Authentication\s*:\s*(.*)", block)
                if ssid:
                    nets.append({"ssid": ssid.group(1).strip(),
                                 "signal": int(sig.group(1)) if sig else None,
                                 "security": auth.group(1).strip() if auth else None})
    return sorted(nets, key=lambda n: n.get("signal") or 0, reverse=True)


# ------------------------------------------------------------------ SET ---
def set_enabled(on: bool) -> Result:
    state = "on" if on else "off"
    if SYSTEM == "Linux":
        return run(["nmcli", "radio", "wifi", state])
    if SYSTEM == "Darwin":
        return run(["networksetup", "-setairportpower", _mac_device(), state])
    if SYSTEM == "Windows":  # needs admin
        return run(["netsh", "interface", "set", "interface", _win_iface(),
                    "admin=" + ("enabled" if on else "disabled")])
    return unsupported()


def enable() -> Result:
    return set_enabled(True)


def disable() -> Result:
    return set_enabled(False)


def connect(ssid: str, password: Optional[str] = None) -> Result:
    """Join a network. On Windows the SSID needs an existing saved profile."""
    if SYSTEM == "Linux":
        cmd = ["nmcli", "dev", "wifi", "connect", ssid]
        if password:
            cmd += ["password", password]
        return run(cmd, timeout=60)
    if SYSTEM == "Darwin":
        cmd = ["networksetup", "-setairportnetwork", _mac_device(), ssid]
        if password:
            cmd.append(password)
        return run(cmd, timeout=60)
    if SYSTEM == "Windows":
        return run(["netsh", "wlan", "connect", f"name={ssid}", f"ssid={ssid}"], timeout=60)
    return unsupported()


def disconnect() -> Result:
    if SYSTEM == "Linux":
        r = run(["nmcli", "-t", "-f", "DEVICE,TYPE", "dev"])
        if not r:
            return r
        dev = next((l.split(":")[0] for l in r.message.splitlines() if l.endswith(":wifi")), None)
        return run(["nmcli", "dev", "disconnect", dev]) if dev else Result(False, "no wifi device found")
    if SYSTEM == "Windows":
        return run(["netsh", "wlan", "disconnect"])
    if SYSTEM == "Darwin":  # no clean disconnect command; cycle power off
        r = set_enabled(False)
        return Result(r.ok, r.message or "wifi powered off (macOS has no disconnect-only cmd)")
    return unsupported()
