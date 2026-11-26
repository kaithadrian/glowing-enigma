import os
import shutil
import subprocess
import time
from datetime import datetime
from pathlib import Path
from prettytable import PrettyTable

MAX_RETRIES = 2        # retries after the first attempt (3 attempts total)
RETRY_DELAY = 3        # seconds to wait between attempts
LOG_DIR = Path(__file__).resolve().parent / "logs"

SERVERS = [
    # (location, ISP, server, server ID)
    ("Office",    "Globe", "Cebu",  "3735"),
    ("Office",    "PLDT",  "Cebu",  "7293"),
    ("BCS",       "Globe", "Davao", "34918"),
    ("Mall Wifi", "PLDT",  "Davao", "1785"),
]


def find_speedtest():
    # 1. SPEEDTEST_BIN override, 2. binary next to this script, 3. PATH
    here = Path(__file__).resolve().parent
    candidates = [
        os.environ.get("SPEEDTEST_BIN"),
        str(here / "speedtest"),
        str(here / "speedtest.exe"),
        shutil.which("speedtest"),
    ]
    for c in candidates:
        if c and os.path.isfile(c) and os.access(c, os.X_OK):
            return c
    return None


SPEEDTEST_BIN = find_speedtest()


def run_speedtest(server_id, timeout=120):
    if not SPEEDTEST_BIN:
        raise FileNotFoundError("Ookla speedtest binary not found")
    out = subprocess.check_output(
        [SPEEDTEST_BIN, f"--server-id={server_id}",
         "--accept-license", "--accept-gdpr"],
        timeout=timeout,
    )
    return out.decode("utf-8")


def parse_speedtest(text):
    # Reset on every call so values never leak from a previous ISP
    result = {"download": "", "upload": ""}

    for line in text.splitlines():
        line = line.strip()
        if ":" not in line:
            continue
        key, val = line.split(":", 1)
        key = key.strip().lower()
        val = val.split("(")[0].strip()

        if key == "download":
            result["download"] = val
        elif key == "upload":
            result["upload"] = val

    return result


def test_with_retry(label, server_id):
    """Run the speedtest up to 1 + MAX_RETRIES times until both
    download and upload have a value. Returns the last result."""
    result = {"download": "", "upload": ""}

    for attempt in range(1, MAX_RETRIES + 2):
        try:
            result = parse_speedtest(run_speedtest(server_id))
        except (OSError, subprocess.SubprocessError) as e:
            print(f"[speedtest] {label} attempt {attempt} failed: {e}", flush=True)
            result = {"download": "", "upload": ""}

        if result["download"] and result["upload"]:
            return result

        if attempt <= MAX_RETRIES:
            print(f"  No data, retrying ({attempt}/{MAX_RETRIES})...", flush=True)
            time.sleep(RETRY_DELAY)

    return result


def collect_results():
    """Run all tests and return a list of dicts."""
    results = []
    for location, provider, server, server_id in SERVERS:
        label = f"{location} {provider}-{server}"
        print(f"Testing {label} (server {server_id})...", flush=True)

        r = test_with_retry(label, server_id)
        ok = bool(r["download"] and r["upload"])
        results.append({
            "label": label,
            "location": location,
            "isp": provider,
            "server": server,
            "server_id": server_id,
            "download": r["download"],
            "upload": r["upload"],
            "remarks": "" if ok else "no data",
        })
    return results


def build_table(results):
    table = PrettyTable(["ISP-Server", "Download", "Upload", "Remarks"])
    for r in results:
        table.add_row([r["label"], r["download"], r["upload"], r["remarks"]])
    return table


def internet_speed_and_latency():
    return build_table(collect_results())


def write_log(table):
    """Append one entry to logs/YYYY-MM-DD.log:
         <now>
         <result>
    """
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    now = datetime.now()
    log_file = LOG_DIR / f"{now:%Y-%m-%d}.log"

    entry = f"{now:%Y-%m-%d %H:%M:%S}\n{table}\n\n"
    with open(log_file, "a", encoding="utf-8") as f:   # "a" = append
        f.write(entry)

    return log_file


if __name__ == "__main__":
    if not SPEEDTEST_BIN:
        raise SystemExit(
            "speedtest binary not found. Set SPEEDTEST_BIN or put it beside this script."
        )
    print(f"Using: {SPEEDTEST_BIN}", flush=True)
    result = internet_speed_and_latency()
    print()
    print(result)

    log_file = write_log(result)
    print(f"\nLogged to {log_file}")
