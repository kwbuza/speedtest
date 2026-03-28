# speedtest

A zero-dependency CLI tool that measures your internet latency, download speed, and upload speed — no accounts, no third-party packages required.

## Requirements

- Python 3.6+

## Install as a global command

### macOS / Linux

```bash
# 1. Clone the repo (or download speedtest.py directly)
git clone https://github.com/kwbuza/speedtest.git
cd speedtest

# 2. Make the script executable
chmod +x speedtest.py

# 3. Copy it to a directory on your PATH
sudo cp speedtest.py /usr/local/bin/speedtest
```

You can now run it from anywhere:

```bash
speedtest
speedtest --no-upload
speedtest --json
```

To uninstall, simply remove the file:

```bash
sudo rm /usr/local/bin/speedtest
```

> **Note:** If `/usr/local/bin` is not on your `PATH`, add the following to your `~/.zshrc` (macOS) or `~/.bashrc` (Linux) and restart your shell:
> ```bash
> export PATH="/usr/local/bin:$PATH"
> ```

## Usage

```
python speedtest.py [options]
```

### Options

| Flag | Description |
|---|---|
| `--no-download` | Skip the download test |
| `--no-upload` | Skip the upload test |
| `--duration SECS` | Seconds to run each test window (default: `8`) |
| `--json` | Print results as JSON after the table |

### Examples

```bash
# Full test (latency + download + upload)
python speedtest.py

# Skip upload test
python speedtest.py --no-upload

# Use 5-second windows instead of 8
python speedtest.py --duration 5

# Print results as JSON
python speedtest.py --json
```

### Sample output

```
  Internet Speed Test
  ─────────────────────────────
  Latency    12.4 ms
  Download   94.3 Mbps
  Upload     41.7 Mbps
  ─────────────────────────────
```

With `--json`, results are also printed as:

```json
{"latency_ms": 12.4, "download_mbps": 94.3, "upload_mbps": 41.7}
```

## How it works

| Metric | Method |
|---|---|
| **Latency** | Median of 5 HTTP round-trips to Cloudflare's speed endpoint |
| **Download** | Streams data from Cloudflare (25 MB), Tele2 (10 MB), or OVH (10 MB) for the configured duration and calculates throughput |
| **Upload** | POSTs 1 MB chunks of random data to Cloudflare's echo endpoint repeatedly until the duration expires |

Color coding in the terminal output:

- **Green** — latency ≤ 20 ms, speed ≥ 100 Mbps
- **Yellow** — latency ≤ 80 ms, speed ≥ 10 Mbps
- **Red** — latency > 80 ms, speed < 10 Mbps
