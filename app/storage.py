import json
import os
from pathlib import Path
from typing import Dict, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
RESULTS_DIR = DATA_DIR / "results"


def ensure_folders() -> None:
    for folder in (DATA_DIR, UPLOAD_DIR, RESULTS_DIR):
        folder.mkdir(parents=True, exist_ok=True)


def job_dir(job_id: str) -> Path:
    return RESULTS_DIR / job_id


def status_path(job_id: str) -> Path:
    return job_dir(job_id) / "status.json"


def write_status(
    job_id: str,
    status: str,
    payload: Optional[Dict] = None,
    error: Optional[str] = None,
) -> None:
    job_dir(job_id).mkdir(parents=True, exist_ok=True)
    body = {"job_id": job_id, "status": status, **(payload or {})}
    if error:
        body["error"] = error
    status_path(job_id).write_text(
        json.dumps(body, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def read_status(job_id: str) -> Optional[Dict]:
    status_file = status_path(job_id)
    if not status_file.exists():
        return None
    return json.loads(status_file.read_text(encoding="utf-8"))


def uploaded_file_path(job_id: str, filename: str) -> Path:
    safe_name = os.path.basename(filename)
    return UPLOAD_DIR / f"{job_id}_{safe_name}"
