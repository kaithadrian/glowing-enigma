import hmac
import json
import threading
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Response

import internet_check as ic

app = FastAPI(title="Internet Speed Check API")

CREDENTIALS_FILE = Path(__file__).resolve().parent / "credentials.json"
MAX_JOBS = 1

jobs = {}                                # job_id -> job dict (in memory)
run_lock = threading.Lock()              # only one speedtest at a time
latest_done = {"id": None}


def load_api_key() -> Optional[str]:
    """Load optional api_key from credentials.json next to this file."""
    if not CREDENTIALS_FILE.is_file():
        return None
    data = json.loads(CREDENTIALS_FILE.read_text(encoding="utf-8"))
    key = data.get("api_key")
    return str(key) if key else None


API_KEY = load_api_key()


def require_key(x_api_key: Optional[str] = Header(default=None)):
    if API_KEY and not hmac.compare_digest(x_api_key or "", API_KEY):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


def now():
    return datetime.now().isoformat(timespec="seconds")


def run_job(job_id):
    job = jobs[job_id]
    with run_lock:                       # queued jobs wait here, never overlap
        job["status"] = "running"
        job["started_at"] = now()
        try:
            results = ic.collect_results()
            table = ic.build_table(results)
            log_file = ic.write_log(table)
            job.update(status="done", results=results,
                       table=str(table), log_file=str(log_file))
            latest_done["id"] = job_id
        except Exception as e:
            job.update(status="error", error=str(e))
        finally:
            job["finished_at"] = now()


@app.get("/health")
def health():
    return {"status": "ok", "speedtest_bin": ic.SPEEDTEST_BIN}


@app.post("/run", dependencies=[Depends(require_key)])
def trigger(response: Response, wait: bool = False):
    """Start a speedtest run. wait=true blocks until it finishes."""
    if not ic.SPEEDTEST_BIN:
        raise HTTPException(status_code=500, detail="speedtest binary not found")

    job_id = uuid.uuid4().hex[:12]
    jobs[job_id] = {"id": job_id, "status": "queued", "created_at": now()}

    # keep memory bounded
    while len(jobs) > MAX_JOBS:
        jobs.pop(next(iter(jobs)))

    t = threading.Thread(target=run_job, args=(job_id,), daemon=True)
    t.start()

    if wait:
        t.join()
        return jobs[job_id]

    response.status_code = 202
    return jobs[job_id]


@app.get("/jobs/{job_id}", dependencies=[Depends(require_key)])
def get_job(job_id: str):
    job = jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@app.get("/latest", dependencies=[Depends(require_key)])
def get_latest():
    job_id = latest_done["id"]
    if not job_id or job_id not in jobs:
        raise HTTPException(status_code=404, detail="No completed run yet")
    return jobs[job_id]
