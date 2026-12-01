"""Storage: partitions, usage, and disk I/O counters."""
import shutil

import psutil


def partitions() -> list:
    """Every real mounted partition with sizes in bytes."""
    out = []
    for p in psutil.disk_partitions(all=False):
        if "cdrom" in p.opts or p.fstype == "":
            continue
        try:
            u = psutil.disk_usage(p.mountpoint)
        except (PermissionError, OSError):
            continue
        out.append({"device": p.device, "mount": p.mountpoint, "fstype": p.fstype,
                    "total": u.total, "used": u.used, "free": u.free, "percent": u.percent})
    return out


def usage(path: str = "/") -> dict:
    """Usage for whichever disk holds `path` (bytes)."""
    u = shutil.disk_usage(path)
    return {"path": path, "total": u.total, "used": u.used, "free": u.free,
            "percent": round(u.used / u.total * 100, 1) if u.total else 0.0}


def io() -> dict:
    """Cumulative disk I/O since boot."""
    c = psutil.disk_io_counters()
    if not c:
        return {}
    return {"read": c.read_bytes, "write": c.write_bytes,
            "read_count": c.read_count, "write_count": c.write_count}
