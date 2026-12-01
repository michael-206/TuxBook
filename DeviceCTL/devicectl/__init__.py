"""devicectl - get/set WiFi & Bluetooth, plus storage, device info and live stats.

    >>> import devicectl as dc
    >>> dc.wifi.is_enabled()
    True
    >>> dc.wifi.disable()          # -> Result(ok=True, message='')
    >>> dc.bluetooth.paired_devices()
    >>> dc.storage.partitions()
    >>> dc.info.get()["hostname"]
    >>> dc.stats.get()["cpu_percent"]
"""
from . import bluetooth, info, stats, storage, wifi
from ._utils import Result, human

__version__ = "0.1.0"
__all__ = ["wifi", "bluetooth", "storage", "info", "stats", "Result", "human"]
