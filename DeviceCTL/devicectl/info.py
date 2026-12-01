"""Static-ish device info: hostname, model, OS, CPU, RAM, uptime, addresses."""
import os
import platform
import socket
import time
from datetime import datetime, timedelta

import psutil

from ._utils import SYSTEM, powershell, run


def model() -> str:
    """Hardware model / vendor string, 'unknown' if not discoverable."""
    parts = []
    try:
        if SYSTEM == "Linux":
            for f in ("product_name", "sys_vendor"):
                p = f"/sys/class/dmi/id/{f}"
                if os.path.exists(p):
                    with open(p) as fh:
                        parts.append(fh.read().strip())
            if not parts and os.path.exists("/proc/device-tree/model"):  # Raspberry Pi etc.
                with open("/proc/device-tree/model") as fh:
                    parts.append(fh.read().strip("\x00 \n"))
        elif SYSTEM == "Darwin":
            r = run(["sysctl", "-n", "hw.model"])
            if r:
                parts.append(r.message)
        elif SYSTEM == "Windows":
            r = powershell("(Get-CimInstance Win32_ComputerSystem | % { $_.Manufacturer + ' ' + $_.Model })")
            if r:
                parts.append(r.message)
    except OSError:
        pass
    return " ".join(parts) or "unknown"


def cpu_name() -> str:
    try:
        if SYSTEM == "Linux":
            with open("/proc/cpuinfo") as f:
                for line in f:
                    if line.startswith(("model name", "Model", "Hardware")):
                        return line.split(":", 1)[1].strip()
        elif SYSTEM == "Darwin":
            r = run(["sysctl", "-n", "machdep.cpu.brand_string"])
            if r:
                return r.message
        elif SYSTEM == "Windows":
            r = powershell("(Get-CimInstance Win32_Processor).Name")
            if r:
                return r.message.strip()
    except OSError:
        pass
    return platform.processor() or "unknown"


def addresses() -> dict:
    """{'ipv4': {iface: ip}, 'mac': {iface: mac}}"""
    ips, macs = {}, {}
    for name, addrs in psutil.net_if_addrs().items():
        for a in addrs:
            if a.family == socket.AF_INET:
                ips[name] = a.address
            elif a.family == psutil.AF_LINK and a.address:
                macs[name] = a.address
    return {"ipv4": ips, "mac": macs}


def get() -> dict:
    """Everything above in one dict (JSON-serialisable)."""
    addr = addresses()
    return {
        "hostname": socket.gethostname(),
        "model": model(),
        "os": f"{platform.system()} {platform.release()}",
        "os_version": platform.version(),
        "architecture": platform.machine(),
        "python": platform.python_version(),
        "cpu": cpu_name(),
        "cores_physical": psutil.cpu_count(logical=False),
        "cores_logical": psutil.cpu_count(logical=True),
        "ram_total": psutil.virtual_memory().total,
        "boot_time": datetime.fromtimestamp(psutil.boot_time()).isoformat(timespec="seconds"),
        "uptime": str(timedelta(seconds=int(time.time() - psutil.boot_time()))),
        "ip_addresses": addr["ipv4"],
        "mac_addresses": addr["mac"],
        "user": os.environ.get("USER") or os.environ.get("USERNAME"),
    }
