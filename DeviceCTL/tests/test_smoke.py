"""Smoke tests - run with `python tests/test_smoke.py` or pytest."""
import json
import devicectl as dc
from devicectl._utils import Result, human


def test_result_truthiness():
    assert Result(True) and not Result(False, "nope")
    ok, msg = Result(False, "x")
    assert (ok, msg) == (False, "x")


def test_human():
    assert human(1024) == "1.0 KB"


def test_info_json_serialisable():
    d = dc.info.get()
    assert d["hostname"] and d["ram_total"] > 0
    json.dumps(d)


def test_storage():
    assert dc.storage.partitions()
    assert 0 <= dc.storage.usage("/")["percent"] <= 100


def test_stats():
    s = dc.stats.get(top_n=3)
    assert 0 <= s["cpu_percent"] <= 100 and len(s["top_processes"]) <= 3
    json.dumps(s, default=str)


def test_radios_never_crash():
    assert dc.wifi.is_enabled() in (True, False, None)
    assert dc.bluetooth.is_enabled() in (True, False, None)
    assert isinstance(dc.wifi.scan(), list)
    assert isinstance(dc.bluetooth.paired_devices(), list)
    assert isinstance(dc.wifi.enable(), Result)
    assert isinstance(dc.bluetooth.disable(), Result)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("PASS", name)
