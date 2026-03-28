#!/usr/bin/env python3
"""Internet speed test CLI — measures latency, download, and upload speed."""

import os
import sys
import time
import threading
import argparse
import urllib.request
import urllib.error
from io import BytesIO

# ── Test servers ─────────────────────────────────────────────────────────────
# Public files used only for measuring throughput; no account required.
DOWNLOAD_URLS = [
    "https://speed.cloudflare.com/__down?bytes=25000000",   # 25 MB (Cloudflare)
    "http://speedtest.tele2.net/10MB.zip",                  # 10 MB (Tele2)
    "http://proof.ovh.net/files/10Mb.dat",                  # 10 MB (OVH)
]

UPLOAD_URL = "https://speed.cloudflare.com/__up"            # Cloudflare echo endpoint

LATENCY_URL = "https://speed.cloudflare.com/__down?bytes=1"  # 1-byte ping

# ── ANSI colours ──────────────────────────────────────────────────────────────
def _color(code: str, text: str) -> str:
    if not sys.stdout.isatty():
        return text
    return f"\033[{code}m{text}\033[0m"

green  = lambda t: _color("32", t)
yellow = lambda t: _color("33", t)
cyan   = lambda t: _color("36", t)
bold   = lambda t: _color("1",  t)
dim    = lambda t: _color("2",  t)


# ── Spinner ───────────────────────────────────────────────────────────────────
class Spinner:
    _frames = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"

    def __init__(self, label: str):
        self._label = label
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._spin, daemon=True)

    def _spin(self):
        i = 0
        while not self._stop.is_set():
            if sys.stdout.isatty():
                frame = self._frames[i % len(self._frames)]
                sys.stdout.write(f"\r  {cyan(frame)} {self._label} ")
                sys.stdout.flush()
            time.sleep(0.08)
            i += 1

    def __enter__(self):
        self._thread.start()
        return self

    def __exit__(self, *_):
        self._stop.set()
        self._thread.join()
        if sys.stdout.isatty():
            sys.stdout.write("\r")
            sys.stdout.flush()


# ── Measurements ──────────────────────────────────────────────────────────────
def measure_latency(samples: int = 5) -> float:
    """Return median latency in milliseconds."""
    times = []
    req = urllib.request.Request(LATENCY_URL, headers={"User-Agent": "speedtest-cli"})
    for _ in range(samples):
        try:
            t0 = time.perf_counter()
            with urllib.request.urlopen(req, timeout=5) as resp:
                resp.read()
            times.append((time.perf_counter() - t0) * 1000)
        except Exception:
            pass
    if not times:
        return float("nan")
    times.sort()
    return times[len(times) // 2]


def measure_download(duration: float = 8.0) -> float:
    """Return download speed in Mbps."""
    for url in DOWNLOAD_URLS:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "speedtest-cli"})
            t0 = time.perf_counter()
            total = 0
            deadline = t0 + duration
            with urllib.request.urlopen(req, timeout=10) as resp:
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    total += len(chunk)
                    if time.perf_counter() >= deadline:
                        break
            elapsed = time.perf_counter() - t0
            if total > 0 and elapsed > 0:
                return (total * 8) / elapsed / 1_000_000  # bits → Mbps
        except Exception:
            continue
    return float("nan")


def measure_upload(duration: float = 8.0) -> float:
    """Return upload speed in Mbps."""
    # Send in repeated bursts until duration is exhausted.
    CHUNK = 1 * 1024 * 1024  # 1 MB payload per request
    total_sent = 0
    t0 = time.perf_counter()
    deadline = t0 + duration
    headers = {
        "User-Agent": "speedtest-cli",
        "Content-Type": "application/octet-stream",
    }
    payload = os.urandom(CHUNK)

    while time.perf_counter() < deadline:
        try:
            req = urllib.request.Request(
                UPLOAD_URL, data=payload, headers=headers, method="POST"
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                resp.read()
            total_sent += CHUNK
        except Exception:
            break

    elapsed = time.perf_counter() - t0
    if total_sent > 0 and elapsed > 0:
        return (total_sent * 8) / elapsed / 1_000_000
    return float("nan")


# ── Formatting ────────────────────────────────────────────────────────────────
def _speed_color(mbps: float) -> str:
    if mbps >= 100:
        return green(f"{mbps:.1f} Mbps")
    if mbps >= 10:
        return yellow(f"{mbps:.1f} Mbps")
    return _color("31", f"{mbps:.1f} Mbps")  # red


def _latency_color(ms: float) -> str:
    if ms <= 20:
        return green(f"{ms:.1f} ms")
    if ms <= 80:
        return yellow(f"{ms:.1f} ms")
    return _color("31", f"{ms:.1f} ms")


# ── Main ──────────────────────────────────────────────────────────────────────
def run(args):
    print()
    print(bold("  Internet Speed Test"))
    print(dim("  ─────────────────────────────"))

    # Latency
    with Spinner("Measuring latency …"):
        latency = measure_latency()
    label = "  Latency   "
    val = _latency_color(latency) if latency == latency else _color("31", "error")
    print(f"{label}{val}")

    # Download
    if not args.no_download:
        with Spinner("Testing download …"):
            dl = measure_download(args.duration)
        label = "  Download  "
        val = _speed_color(dl) if dl == dl else _color("31", "error")
        print(f"{label}{val}")
    else:
        dl = float("nan")

    # Upload
    if not args.no_upload:
        with Spinner("Testing upload …"):
            ul = measure_upload(args.duration)
        label = "  Upload    "
        val = _speed_color(ul) if ul == ul else _color("31", "error")
        print(f"{label}{val}")
    else:
        ul = float("nan")

    print(dim("  ─────────────────────────────"))
    print()

    if args.json:
        import json
        result = {
            "latency_ms":    None if latency != latency else round(latency, 2),
            "download_mbps": None if dl != dl else round(dl, 2),
            "upload_mbps":   None if ul != ul else round(ul, 2),
        }
        print(json.dumps(result))


def main():
    parser = argparse.ArgumentParser(
        description="Test your internet download and upload speed.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
examples:
  speedtest.py                   # full test (latency + download + upload)
  speedtest.py --no-upload       # skip upload test
  speedtest.py --duration 5      # use 5-second windows instead of 8
  speedtest.py --json            # also print results as JSON
""",
    )
    parser.add_argument(
        "--no-download", action="store_true", help="skip the download test"
    )
    parser.add_argument(
        "--no-upload", action="store_true", help="skip the upload test"
    )
    parser.add_argument(
        "--duration",
        type=float,
        default=8.0,
        metavar="SECS",
        help="seconds to run each test window (default: 8)",
    )
    parser.add_argument(
        "--json", action="store_true", help="print results as JSON after the table"
    )
    run(parser.parse_args())


if __name__ == "__main__":
    main()
