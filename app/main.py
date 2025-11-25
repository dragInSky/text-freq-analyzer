import io
import re
from pathlib import Path
from urllib.parse import quote
import uuid

import pandas as pd
from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import (
    FileResponse,
    HTMLResponse,
    JSONResponse,
    Response,
)
from fastapi.templating import Jinja2Templates

from app import storage, tasks

storage.ensure_folders()

app = FastAPI(title="Text Frequency Analyzer", version="1.0.0")
BASE_DIR = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=BASE_DIR)


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(request, "index.html")


@app.post("/upload")
async def upload_excel(file: UploadFile = File(...)):
    if not file.filename.lower().endswith((".xlsx", ".xls")):
        raise HTTPException(
            status_code=400,
            detail="Поддерживаются только файлы Excel (.xlsx, .xls)",
        )

    job_id = uuid.uuid4().hex
    dest_path = storage.uploaded_file_path(job_id, file.filename)
    with dest_path.open("wb") as file_object:
        file_object.write(await file.read())

    storage.write_status(job_id, "queued")
    queue_state = tasks.enqueue_job(job_id, dest_path)
    return {"job_id": job_id, "state": queue_state}


@app.get("/status/{job_id}")
async def job_status(job_id: str):
    status = storage.read_status(job_id)
    if not status:
        raise HTTPException(status_code=404, detail="Задача не найдена")

    if status.get("status") == "completed":
        status["links"] = {
            "wordcloud": f"/results/{job_id}/wordcloud.png",
            "csv": f"/results/{job_id}/phrases.csv",
        }
    return JSONResponse(status)


def _result_response(path: Path, media_type: str):
    if not path.exists():
        raise HTTPException(status_code=404, detail="Файл не найден")
    return FileResponse(path, media_type=media_type, filename=path.name)


@app.get("/results/{job_id}/wordcloud.png")
async def download_wordcloud(job_id: str):
    return _result_response(
        storage.job_dir(job_id) / "wordcloud.png",
        "image/png",
    )


@app.get("/results/{job_id}/phrases.csv")
async def download_csv(job_id: str):
    return _result_response(
        storage.job_dir(job_id) / "phrases.csv",
        "text/csv",
    )


@app.get("/results/{job_id}/clusters/{cluster_id}/phrases.csv")
async def download_cluster_csv(job_id: str, cluster_id: int):
    status = storage.read_status(job_id)
    terms = (status or {}).get("result", {}).get("terms", [])
    label = next(
        (
            term.get("кластер") or f"Кластер_{cluster_id}"
            for term in terms
            if term.get("cluster_id") == cluster_id
        ),
        None,
    )
    if not label:
        raise HTTPException(status_code=404, detail="Кластер не найден")

    csv_path = storage.job_dir(job_id) / "phrases.csv"
    if not csv_path.exists():
        raise HTTPException(status_code=404, detail="Файл не найден")

    dataframe = pd.read_csv(csv_path)
    if "кластер" not in dataframe.columns:
        raise HTTPException(
            status_code=400,
            detail="кластер отсутствует в данных",
        )

    filtered = dataframe[dataframe["кластер"] == label]
    if filtered.empty:
        raise HTTPException(status_code=404, detail="Кластер не найден")

    filtered = filtered.drop(columns=["кластер"], errors="ignore")
    buffer = io.StringIO()
    buffer.write(f"{label}\n")
    filtered.to_csv(buffer, index=False)
    safe_label = re.sub(r"[^\w.-]+", "_", label)
    ascii_safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", safe_label).strip("_")
    ascii_fallback = ascii_safe or f"cluster_{cluster_id}"
    quoted_label = quote(label, safe="")
    disposition = (
        f'attachment; filename="{ascii_fallback}.csv"; '
        f"filename*=UTF-8''{quoted_label}.csv"
    )
    return Response(
        content=buffer.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": disposition},
    )


@app.get("/health")
async def healthcheck():
    return {"status": "ok"}
