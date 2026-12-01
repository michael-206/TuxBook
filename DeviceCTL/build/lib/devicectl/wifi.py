"""WiFi: get/set power, current network, scan, connect, disconnect.

Backends: nmcli (Linux), networksetup (macOS), netsh (Windows).
"""
import json
import re
import socket
import time
import warnings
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


# ---- Linux scan internals ------------------------------------------------
_NM_FIELDS = "IN-USE,SSID,BSSID,SIGNAL,CHAN,FREQ,SECURITY"


def _split_terse(line: str) -> list:
    """Split an `nmcli -t` line on unescaped ':' and unescape '\\:' / '\\\\'."""
    parts, cur, esc = [], [], False
    for ch in line:
        if esc:
            cur.append(ch)
            esc = False
        elif ch == "\\":
            esc = True
        elif ch == ":":
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    parts.append("".join(cur))
    return parts


def _nm_list():
    """One read of NetworkManager's cached AP list (no rescan). None = nmcli failed."""
    cmd = ["nmcli", "-t", "-f", _NM_FIELDS, "dev", "wifi", "list"]
    r = run(cmd + ["--rescan", "no"])
    if not r and "rescan" in r.message.lower():  # ancient nmcli without --rescan
        r = run(cmd)
    if not r:
        return None
    aps = []
    for line in r.message.splitlines():
        p = _split_terse(line)
        if len(p) < 7:
            continue
        in_use, ssid, bssid, signal, chan, freq, sec = (x.strip() for x in p[:7])
        try:
            sig = int(signal)
        except ValueError:
            sig = 0
        aps.append({"ssid": ssid, "bssid": bssid, "signal": sig, "channel": chan,
                    "frequency": freq, "security": sec or "open", "in_use": in_use == "*"})
    return aps


def _scan_linux(rescan: bool, wait: float) -> list:
    """Ask NM for a fresh scan, then poll until the AP list stops growing."""
    if rescan:
        r = run(["nmcli", "dev", "wifi", "rescan"])
        if not r:
            msg = r.message.lower()
            if any(w in msg for w in ("authorized", "permission", "denied")):
                warnings.warn(f"WiFi rescan blocked, results may be stale: {r.message}", RuntimeWarning)
            rescan = False  # rate-limited / failed: the cache is as fresh as it gets, don't wait
    start = time.monotonic()
    min_wait = min(3.0, wait)  # a real scan takes a few secs; don't trust the first reads
    prev, stable, aps = None, 0, []
    while True:
        got = _nm_list()
        if got is None:
            return []
        aps = got
        stable = stable + 1 if len(aps) == prev else 0
        prev = len(aps)
        elapsed = time.monotonic() - start
        if not rescan or elapsed >= wait or (elapsed >= min_wait and stable >= 2):
            return aps
        time.sleep(1.0)


def _collapse_by_ssid(aps: list) -> list:
    """One row per SSID (strongest AP wins); mesh/dual-band APs are counted, not repeated."""
    best = {}
    for ap in aps:
        cur = best.get(ap["ssid"])
        if cur is None:
            best[ap["ssid"]] = dict(ap, ap_count=1)
            continue
        cur["ap_count"] += 1
        cur["in_use"] = cur["in_use"] or ap["in_use"]
        if ap["signal"] > cur["signal"]:
            count, used = cur["ap_count"], cur["in_use"]
            best[ap["ssid"]] = dict(ap, ap_count=count, in_use=used)
    return list(best.values())


def scan(rescan: bool = True, wait: float = 8.0,
         unique: bool = True, include_hidden: bool = False) -> list:
    """Nearby networks, strongest first.

    Linux entries: {'ssid', 'bssid', 'signal', 'channel', 'frequency', 'security',
    'in_use', 'ap_count'}.

    rescan         ask NetworkManager for a fresh scan first (Linux)
    wait           max seconds to wait for that scan to finish (Linux)
    unique         one row per SSID (strongest AP); False = every access point (Linux)
    include_hidden include networks with no broadcast SSID (Linux)
    """
    nets = []
    if SYSTEM == "Linux":
        aps = _scan_linux(rescan, wait)
        if not include_hidden:
            aps = [a for a in aps if a["ssid"]]
        nets = _collapse_by_ssid(aps) if unique else aps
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
