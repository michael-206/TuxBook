"""Command line interface:  python -m devicectl ...   (or `devicectl ...` once installed)"""
import argparse
import json
import os
import sys
import time

from . import bluetooth, info, stats, storage, wifi
from ._utils import SYSTEM, human


def _bar(pct, width=20):
    filled = int(width * pct / 100)
    return "[" + "#" * filled + "-" * (width - filled) + f"] {pct:.0f}%"


def _state(v):
    return "ON" if v is True else "OFF" if v is False else "??? (unknown)"


def _print_wifi():
    w = wifi.current()
    print(f"WiFi     : {_state(w['enabled'])}")
    for k in ("ssid", "signal", "security", "ip"):
        if w.get(k):
            print(f"  {k:9}: {w[k]}")


def _print_bt():
    print(f"Bluetooth: {_state(bluetooth.is_enabled())}")


def _print_storage():
    print("== STORAGE ==")
    for p in storage.partitions():
        print(f"{p['mount']}  ({p['device']}, {p['fstype']})")
        print(f"  {_bar(p['percent'])}  {human(p['used'])} / {human(p['total'])}  (free: {human(p['free'])})")


def _print_info():
    print("== DEVICE INFO ==")
    for k, v in info.get().items():
        if k == "ram_total":
            v = human(v)
        if isinstance(v, dict):
            print(f"{k}:")
            for kk, vv in v.items():
                print(f"  {kk}: {vv}")
        else:
            print(f"{k}: {v}")


def _print_stats():
    s = stats.get()
    print("== STATS ==")
    print(f"CPU    {_bar(s['cpu_percent'])}  @ {s['cpu_freq_mhz']} MHz   load {s['load_avg']}")
    m = s["memory"]
    print(f"RAM    {_bar(m['percent'])}  {human(m['used'])} / {human(m['total'])}")
    print(f"Swap   {_bar(s['swap']['percent'])}")
    print(f"Net    sent {human(s['network']['sent'])} | recv {human(s['network']['recv'])}")
    if s["disk_io"]:
        print(f"DiskIO read {human(s['disk_io']['read'])} | write {human(s['disk_io']['write'])}")
    if s["battery"]:
        b = s["battery"]
        print(f"Battery {b['percent']}% {'(charging)' if b['plugged_in'] else ''}  left: {b['time_left']}")
    for name, vals in s["temperatures"].items():
        print(f"Temp   {name}: {vals}")
    print(f"Procs  {s['process_count']} running. Top CPU hogs:")
    for p in s["top_processes"]:
        print(f"   {p['pid']:>7}  {(p['name'] or '?')[:25]:25} cpu {p['cpu_percent']}%  "
              f"mem {p['memory_percent'] or 0:.1f}%")


def _report(label, result):
    print(("OK  " if result.ok else "FAIL") + f" {label}" + (f": {result.message}" if result.message else ""))
    return 0 if result.ok else 1


def build_parser():
    ap = argparse.ArgumentParser(prog="devicectl", description="get/set wifi + bluetooth, storage, info, stats")
    sub = ap.add_subparsers(dest="cmd", required=True)

    w = sub.add_parser("wifi")
    w.add_argument("action", choices=["status", "on", "off", "scan", "connect", "disconnect"])
    w.add_argument("ssid", nargs="?")
    w.add_argument("-p", "--password")
    w.add_argument("--all", action="store_true", help="scan: every access point + hidden, not one row per SSID")
    w.add_argument("--no-rescan", action="store_true", help="scan: just read the cached list")

    b = sub.add_parser("bluetooth", aliases=["bt"])
    b.add_argument("action", choices=["status", "on", "off", "devices", "connect", "disconnect"])
    b.add_argument("target", nargs="?", help="device address")

    for name in ("storage", "info"):
        sub.add_parser(name).add_argument("--json", action="store_true", help="raw JSON output")
    s = sub.add_parser("stats")
    s.add_argument("--json", action="store_true", help="raw JSON output")
    s.add_argument("--watch", type=float, metavar="SECS", help="refresh every N seconds")
    sub.add_parser("all")
    return ap


def main(argv=None):
    ap = build_parser()
    a = ap.parse_args(argv)

    if a.cmd == "wifi":
        if a.action == "status":
            _print_wifi()
        elif a.action in ("on", "off"):
            return _report(f"wifi {a.action}", wifi.set_enabled(a.action == "on"))
        elif a.action == "scan":
            nets = wifi.scan(rescan=not a.no_rescan, unique=not a.all, include_hidden=a.all)
            if not nets:
                print("no networks found (is wifi on / is your OS backend installed?)")
            for n in nets:
                sig = n.get("signal")
                sig = "?" if sig is None else sig
                extra = f" x{n['ap_count']}" if n.get("ap_count", 1) > 1 else ""
                mark = "*" if n.get("in_use") else " "
                print(f"{mark} {sig:>4}  {(n['ssid'] or '<hidden>'):32} ch {str(n.get('channel', '?')):>4}  "
                      f"{n.get('security')}{extra}")
        elif a.action == "connect":
            if not a.ssid:
                ap.error("connect needs an SSID")
            return _report(f"connect {a.ssid}", wifi.connect(a.ssid, a.password))
        elif a.action == "disconnect":
            return _report("wifi disconnect", wifi.disconnect())

    elif a.cmd in ("bluetooth", "bt"):
        if a.action == "status":
            _print_bt()
        elif a.action in ("on", "off"):
            return _report(f"bluetooth {a.action}", bluetooth.set_enabled(a.action == "on"))
        elif a.action == "devices":
            for d in bluetooth.paired_devices():
                print(d)
        elif a.action in ("connect", "disconnect"):
            if not a.target:
                ap.error(f"{a.action} needs a device address")
            fn = bluetooth.connect if a.action == "connect" else bluetooth.disconnect
            return _report(f"bluetooth {a.action} {a.target}", fn(a.target))

    elif a.cmd == "storage":
        print(json.dumps(storage.partitions(), indent=2)) if a.json else _print_storage()

    elif a.cmd == "info":
        print(json.dumps(info.get(), indent=2)) if a.json else _print_info()

    elif a.cmd == "stats":
        if a.json:
            print(json.dumps(stats.get(), indent=2, default=str))
        elif a.watch:
            try:
                while True:
                    os.system("cls" if SYSTEM == "Windows" else "clear")
                    _print_stats()
                    time.sleep(a.watch)
            except KeyboardInterrupt:
                pass
        else:
            _print_stats()

    elif a.cmd == "all":
        _print_info(); print()
        _print_wifi(); _print_bt(); print()
        _print_storage(); print()
        _print_stats()
    return 0
