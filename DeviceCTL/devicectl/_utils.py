"""Shared helpers: OS detection, safe subprocess wrapper, formatting."""
import platform
import subprocess
from typing import NamedTuple

SYSTEM = platform.system()  # 'Linux', 'Darwin', 'Windows'


class Result(NamedTuple):
    """Outcome of a setter / command. Truthy when it worked.

    >>> r = Result(True, "done")
    >>> bool(r), r.message
    (True, 'done')
    >>> ok, msg = r          # still unpackable like a tuple
    """
    ok: bool
    message: str = ""

    def __bool__(self):
        return self.ok


def run(cmd, timeout=30, shell=False) -> Result:
    """Run a command. Never raises; returns Result(ok, stdout-or-error)."""
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, shell=shell)
        out = (p.stdout or "").strip()
        err = (p.stderr or "").strip()
        return Result(p.returncode == 0, out if p.returncode == 0 else (err or out))
    except FileNotFoundError:
        name = cmd[0] if isinstance(cmd, (list, tuple)) else cmd
        return Result(False, f"'{name}' not found - install it or check your PATH")
    except subprocess.TimeoutExpired:
        return Result(False, "command timed out")


def powershell(script: str, timeout=60) -> Result:
    return run(
        ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
         "-Command", script],
        timeout=timeout,
    )


def human(n) -> str:
    """Bytes -> '1.5 GB'."""
    n = float(n)
    for unit in ("B", "KB", "MB", "GB", "TB", "PB"):
        if abs(n) < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} EB"


def unsupported() -> Result:
    return Result(False, f"unsupported OS: {SYSTEM}")
