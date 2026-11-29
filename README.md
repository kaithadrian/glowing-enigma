# Internet Speed Check

Runs Ookla Speedtest against a fixed list of servers, retries empty results, logs each run to a daily file, and exposes an HTTP API to trigger runs and fetch results.

## Files

| File | Purpose |
|---|---|
| `internet_check.py` | Speedtest logic, retries, table building, daily logging. Can be run directly. |
| `api.py` | FastAPI app to trigger runs and return results. |
| `requirements.txt` | Python dependencies (`prettytable`, `fastapi`, `uvicorn`). |
| `setup.sh` | Creates the virtual environment and installs dependencies. |
| `logs/` | Created automatically. One file per day: `YYYY-MM-DD.log`. |

## Requirements

- Linux or Windows with Python 3.8+ (`python3-venv` installed on Linux)
- The official **Ookla Speedtest CLI** from speedtest.net (not the Python `speedtest-cli` package)

## Setup

**Linux:**

```bash
cd speedtest_net
bash setup.sh
```

**Windows (PowerShell):**

```powershell
cd speedtest_net
python -m venv venv
.\venv\Scripts\python -m pip install --upgrade pip
.\venv\Scripts\pip install -r requirements.txt
```

**Windows (CMD):**

```cmd
cd speedtest_net
python -m venv venv
venv\Scripts\python -m pip install --upgrade pip
venv\Scripts\pip install -r requirements.txt
```

### Install the Ookla CLI

**Option A: apt (Linux, system-wide)**

```bash
curl -s https://packagecloud.io/install/repositories/ookla/speedtest-cli/script.deb.sh | sudo bash
sudo apt install -y speedtest
```

**Option B: tarball (Linux, kept next to the script)**

Download the build for your CPU (`uname -m`) from https://www.speedtest.net/apps/cli, then:

```bash
tar -xzf ookla-speedtest-*-linux-*.tgz speedtest
chmod +x speedtest
./speedtest --version        # should say "Speedtest by Ookla"
```

**Option C: Windows**

Download the Windows zip from https://www.speedtest.net/apps/cli, extract `speedtest.exe` into the project folder (or add it to your `PATH`), then verify:

```powershell
.\speedtest.exe --version    # should say "Speedtest by Ookla"
```

The script looks for the binary in this order:

1. `SPEEDTEST_BIN` environment variable
2. `speedtest` (or `speedtest.exe` on Windows) in the same folder as `internet_check.py`
3. `speedtest` on `PATH`

## Configuration

Edit the top of `internet_check.py`:

```python
MAX_RETRIES = 2        # retries after the first attempt (3 attempts total)
RETRY_DELAY = 3        # seconds between attempts

SERVERS = [
    # (location, ISP, server, server ID)
    ("Office",    "Globe", "Cebu",  "3735"),
    ("Office",    "PLDT",  "Cebu",  "7293"),
    ("BCS",       "Globe", "Davao", "34918"),
    ("Mall Wifi", "PLDT",  "Davao", "1785"),
]
```

To verify server IDs are still valid: `./speedtest --servers`

A test counts as failed if the command errors or if Download or Upload is empty. After the last attempt, the row's Remarks column shows `no data`.

## Run from the command line

**Linux:**

```bash
source venv/bin/activate
python internet_check.py
```

**Windows (PowerShell):**

```powershell
.\venv\Scripts\Activate.ps1
python internet_check.py
```

**Windows (CMD):**

```cmd
venv\Scripts\activate.bat
python internet_check.py
```

Output:

```
+----------------------+-------------+-------------+---------+
|      ISP-Server      |   Download  |    Upload   | Remarks |
+----------------------+-------------+-------------+---------+
|  Office Globe-Cebu   | 95.12 Mbps  | 48.20 Mbps  |         |
|  Office PLDT-Cebu    | 210.44 Mbps | 190.10 Mbps |         |
|  BCS Globe-Davao     |             |             | no data |
| Mall Wifi PLDT-Davao | 150.30 Mbps | 80.55 Mbps  |         |
+----------------------+-------------+-------------+---------+
```

## Logs

Each run appends to `logs/YYYY-MM-DD.log` (next to the script, regardless of where it is launched from). Multiple runs on the same day go into the same file:

```
2026-10-27 09:15:42
<table>

2026-10-27 14:02:10
<table>
```

## API

*(Optional)* To require an API key, create `credentials.json` in the project folder (see `credentials.example.json`; `credentials.json` is gitignored):

```json
{
  "api_key": "change-me"
}
```

If `credentials.json` is present and `api_key` is non-empty, requests (except `/health`) must include the `X-API-Key` header.

Start the server:

**Linux:**

```bash
./venv/bin/uvicorn api:app --host 0.0.0.0 --port 8000
```

**Windows (PowerShell):**

```powershell
.\venv\Scripts\uvicorn api:app --host 0.0.0.0 --port 8000
```

**Windows (CMD):**

```cmd
venv\Scripts\uvicorn api:app --host 0.0.0.0 --port 8000
```

Interactive docs: `http://localhost:8000/docs`

### Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Status and detected speedtest binary path. No API key needed. |
| `POST` | `/run` | Start a run. Returns `202` with a job ID. |
| `POST` | `/run?wait=true` | Start a run and block until it finishes. |
| `GET` | `/jobs/{job_id}` | Status and results of a job. |
| `GET` | `/latest` | Most recent completed run. |

Job status values: `queued`, `running`, `done`, `error`.

### Examples

**Linux / Windows (CMD) (`curl`):**

```bash
# start a run
curl -X POST http://localhost:8000/run -H "X-API-Key: change-me"

# poll it
curl http://localhost:8000/jobs/<job_id> -H "X-API-Key: change-me"

# block until finished
curl -X POST "http://localhost:8000/run?wait=true" -H "X-API-Key: change-me"

# latest completed run
curl http://localhost:8000/latest -H "X-API-Key: change-me"
```

**Windows (PowerShell):**

```powershell
$headers = @{ "X-API-Key" = "change-me" }

# start a run
$job = Invoke-RestMethod -Method Post -Uri "http://localhost:8000/run" -Headers $headers

# poll it
Invoke-RestMethod -Uri "http://localhost:8000/jobs/$($job.id)" -Headers $headers

# block until finished
Invoke-RestMethod -Method Post -Uri "http://localhost:8000/run?wait=true" -Headers $headers

# latest completed run
Invoke-RestMethod -Uri "http://localhost:8000/latest" -Headers $headers
```

### Example response

```json
{
  "id": "a1b2c3d4e5f6",
  "status": "done",
  "created_at": "2026-10-27T09:15:00",
  "started_at": "2026-10-27T09:15:00",
  "finished_at": "2026-10-27T09:17:40",
  "results": [
    {
      "label": "Office Globe-Cebu",
      "location": "Office",
      "isp": "Globe",
      "server": "Cebu",
      "server_id": "3735",
      "download": "95.12 Mbps",
      "upload": "48.20 Mbps",
      "remarks": ""
    }
  ],
  "table": "+------...",
  "log_file": "/path/to/logs/2026-10-27.log"
}
```

## Run as a Service

### Linux (systemd)

1. Edit [speedtest-api.service](speedtest-api.service) and replace `YOUR_USER` and `/path/to/speedtest_net` with your username and project path.
2. Install and start the service:

```bash
sudo cp speedtest-api.service /etc/systemd/system/speedtest-api.service
sudo systemctl daemon-reload
sudo systemctl enable --now speedtest-api
```

Useful commands:

```bash
sudo systemctl status speedtest-api
sudo journalctl -u speedtest-api -f
sudo systemctl restart speedtest-api
```

### Windows (Task Scheduler — built-in)

Run in an **Administrator** Command Prompt or PowerShell (replace `C:\path\to\speedtest_net` with your project path):

```cmd
schtasks /Create /TN "SpeedtestAPI" /SC ONSTART /RU SYSTEM /RL HIGHEST ^
  /TR "cmd /c cd /d C:\path\to\speedtest_net && venv\Scripts\uvicorn.exe api:app --host 0.0.0.0 --port 8000"
```

Manage the task:

```cmd
schtasks /Run /TN "SpeedtestAPI"
schtasks /End /TN "SpeedtestAPI"
schtasks /Delete /TN "SpeedtestAPI" /F
```

### Windows (NSSM — Windows Service)

Using [NSSM](https://nssm.cc/) in an **Administrator** PowerShell/CMD (replace `C:\path\to\speedtest_net` with your project path):

```powershell
nssm install SpeedtestAPI "C:\path\to\speedtest_net\venv\Scripts\uvicorn.exe" "api:app --host 0.0.0.0 --port 8000"
nssm set SpeedtestAPI AppDirectory "C:\path\to\speedtest_net"
nssm set SpeedtestAPI AppStdout "C:\path\to\speedtest_net\logs\service.log"
nssm set SpeedtestAPI AppStderr "C:\path\to\speedtest_net\logs\service.log"
nssm start SpeedtestAPI
```

Manage the service:

```powershell
nssm status SpeedtestAPI
nssm restart SpeedtestAPI
nssm stop SpeedtestAPI
nssm remove SpeedtestAPI confirm
```

## Notes

- **One test at a time.** A lock queues overlapping triggers so concurrent speedtests do not skew each other's bandwidth numbers.
- **Use a single uvicorn worker.** Jobs and the lock live in memory and are not shared across workers.
- **Run time.** A full run can take several minutes. Worst case is about 3 x 120 seconds per unreachable server. Prefer polling over `wait=true`, since proxies and clients often time out sooner.
- **Jobs are lost on restart.** Results remain in `logs/`.
- **Security.** If the API is reachable beyond localhost, set `api_key` in `credentials.json` and put it behind a firewall or HTTPS reverse proxy. Anyone who can call `/run` can saturate your link.

## Troubleshooting

| Symptom | Check |
|---|---|
| `speedtest binary not found` | Install the Ookla CLI, put it beside the script, or set `SPEEDTEST_BIN`. |
| Row shows `no data` | Run `./speedtest --server-id=<id> --accept-license --accept-gdpr` by hand. Verify the ID with `./speedtest --servers`. |
| Values are blank but no error | The CLI output labels may differ from what the parser expects. Compare the manual output against `parse_speedtest()`. |
| `401 Invalid or missing API key` | Send the `X-API-Key` header matching `api_key` in `credentials.json`. |
| Client times out on `wait=true` | Use `POST /run` and poll `/jobs/{id}` instead. |
"# glowing-enigma" 
