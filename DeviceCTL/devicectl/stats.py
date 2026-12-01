"""Live stats: CPU, memory, swap, network, disk I/O, battery, temps, top processes."""
from datetime import timedelta

import psutil

from . import storage


def battery():
    """{'percent', 'plugged_in', 'time_left'} or None if no battery."""
    b = psutil.sensors_battery() if hasattr(psutil, "sensors_battery") else None
    if not b:
        return None
    unknown = (psutil.POWER_TIME_UNLIMITED, psutil.POWER_TIME_UNKNOWN)
    return {"percent": round(b.percent, 1), "plugged_in": b.power_plugged,
            "time_left": None if b.secsleft in unknown else str(timedelta(seconds=b.secsleft))}


def temperatures() -> dict:
    """{'sensor': [celsius, ...]} - empty on platforms without sensor support."""
    if not hasattr(psutil, "sensors_temperatures"):
        return {}
    try:
        return {n: [round(e.current, 1) for e in es] for n, es in psutil.sensors_temperatures().items()}
    except Exception:
        return {}


def top_processes(n: int = 5, by: str = "cpu_percent") -> list:
    """Top N processes by 'cpu_percent' or 'memory_percent'."""
    procs = [p.info for p in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent"])]
    procs.sort(key=lambda x: (x.get(by) or 0), reverse=True)
    return procs[:n]


def get(top_n: int = 5, cpu_interval: float = 0.5) -> dict:
    """Snapshot of everything. `cpu_interval` is how long CPU % is sampled over."""
    vm, sw, net = psutil.virtual_memory(), psutil.swap_memory(), psutil.net_io_counters()
    freq = psutil.cpu_freq()
    return {
        "cpu_percent": psutil.cpu_percent(interval=cpu_interval),
        "cpu_per_core": psutil.cpu_percent(interval=None, percpu=True),
        "cpu_freq_mhz": round(freq.current) if freq else None,
        "load_avg": [round(x, 2) for x in psutil.getloadavg()],
        "memory": {"total": vm.total, "used": vm.used, "available": vm.available, "percent": vm.percent},
        "swap": {"total": sw.total, "used": sw.used, "percent": sw.percent},
        "network": {"sent": net.bytes_sent, "recv": net.bytes_recv},
        "disk_io": storage.io(),
        "battery": battery(),
        "temperatures": temperatures(),
        "top_processes": top_processes(top_n),
        "process_count": len(psutil.pids()),
    }
