"""Bluetooth: get/set power, list paired devices, connect/disconnect.

Backends: bluetoothctl + rfkill (Linux), blueutil (macOS, `brew install blueutil`),
WinRT radios via PowerShell (Windows).
"""
import json
import re
from typing import Optional

from ._utils import SYSTEM, Result, powershell, run, unsupported

_WIN_BT = r"""
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | ? { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
Function Await($WinRtTask, $ResultType) {
  $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
  $netTask = $asTask.Invoke($null, @($WinRtTask)); $netTask.Wait(-1) | Out-Null; $netTask.Result }
[Windows.Devices.Radios.Radio,Windows.System.Devices,ContentType=WindowsRuntime] | Out-Null
[Windows.Devices.Radios.RadioAccessStatus,Windows.System.Devices,ContentType=WindowsRuntime] | Out-Null
[Windows.Devices.Radios.RadioState,Windows.System.Devices,ContentType=WindowsRuntime] | Out-Null
Await ([Windows.Devices.Radios.Radio]::RequestAccessAsync()) ([Windows.Devices.Radios.RadioAccessStatus]) | Out-Null
$radios = Await ([Windows.Devices.Radios.Radio]::GetRadiosAsync()) ([System.Collections.Generic.IReadOnlyList[Windows.Devices.Radios.Radio]])
$bt = $radios | ? { $_.Kind -eq 'Bluetooth' }
"""


def is_enabled() -> Optional[bool]:
    """True / False, or None if it can't be determined."""
    if SYSTEM == "Linux":
        r = run(["bluetoothctl", "show"])
        if r:
            m = re.search(r"Powered:\s*(yes|no)", r.message)
            return m.group(1) == "yes" if m else None
        return None
    if SYSTEM == "Darwin":
        r = run(["blueutil", "--power"])
        return r.message.strip() == "1" if r else None
    if SYSTEM == "Windows":
        r = powershell(_WIN_BT + "$bt.State")
        return r.message.strip() == "On" if r else None
    return None


def set_enabled(on: bool) -> Result:
    if SYSTEM == "Linux":
        if on:
            run(["rfkill", "unblock", "bluetooth"])
        return run(["bluetoothctl", "power", "on" if on else "off"])
    if SYSTEM == "Darwin":
        return run(["blueutil", "--power", "1" if on else "0"])
    if SYSTEM == "Windows":
        state = "On" if on else "Off"
        return powershell(_WIN_BT + f"Await ($bt.SetStateAsync('{state}')) "
                          "([Windows.Devices.Radios.RadioAccessStatus]) | Out-Null")
    return unsupported()


def enable() -> Result:
    return set_enabled(True)


def disable() -> Result:
    return set_enabled(False)


def paired_devices() -> list:
    """Paired devices: [{'name', 'address', 'connected'}] (Windows: name/status only)."""
    devs = []
    if SYSTEM == "Linux":
        r = run(["bluetoothctl", "devices"])
        if r:
            for line in r.message.splitlines():
                m = re.match(r"Device\s+([0-9A-F:]{17})\s+(.*)", line, re.I)
                if m:
                    addr = m.group(1)
                    info = run(["bluetoothctl", "info", addr]).message
                    devs.append({"name": m.group(2), "address": addr,
                                 "connected": "Connected: yes" in info})
    elif SYSTEM == "Darwin":
        r = run(["blueutil", "--paired", "--format", "json"])
        if r:
            try:
                devs = [{"name": d.get("name"), "address": d.get("address"),
                         "connected": d.get("connected")} for d in json.loads(r.message)]
            except ValueError:
                pass
    elif SYSTEM == "Windows":
        r = powershell("Get-PnpDevice -Class Bluetooth | Select FriendlyName,Status | ConvertTo-Json")
        if r and r.message:
            try:
                data = json.loads(r.message)
                data = data if isinstance(data, list) else [data]
                devs = [{"name": d["FriendlyName"], "status": d["Status"]} for d in data]
            except ValueError:
                pass
    return devs


def connect(address: str) -> Result:
    """Connect to a paired device by address (Linux/macOS)."""
    if SYSTEM == "Linux":
        return run(["bluetoothctl", "connect", address], timeout=20)
    if SYSTEM == "Darwin":
        return run(["blueutil", "--connect", address], timeout=20)
    return Result(False, "connecting by address is only supported on Linux/macOS")


def disconnect(address: str) -> Result:
    if SYSTEM == "Linux":
        return run(["bluetoothctl", "disconnect", address])
    if SYSTEM == "Darwin":
        return run(["blueutil", "--disconnect", address])
    return Result(False, "disconnecting by address is only supported on Linux/macOS")
