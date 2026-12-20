import asyncio
import os
import uuid
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path

import cv2
import face_recognition
import httpx
import numpy as np
from fastapi import FastAPI, File, HTTPException, UploadFile

KNOWN_FACES_DIR = Path(os.getenv("KNOWN_FACES_DIR", "/app/known_faces"))
UDAAN_WEBHOOK_URL = os.getenv("UDAAN_WEBHOOK_URL", "http://api:8000/api/v1/attendance/webhook")
ATTENDANCE_API_KEY = os.getenv("ATTENDANCE_API_KEY", "")
RTSP_STREAM_URL = os.getenv("RTSP_STREAM_URL", "")

known_encodings: list[np.ndarray] = []
known_names: list[str] = []


def load_known_faces() -> None:
    known_encodings.clear()
    known_names.clear()
    if not KNOWN_FACES_DIR.exists():
        return
    for img_path in sorted(KNOWN_FACES_DIR.glob("*.*")):
        if img_path.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
            continue
        image = face_recognition.load_image_file(str(img_path))
        encodings = face_recognition.face_encodings(image)
        if encodings:
            known_encodings.append(encodings[0])
            known_names.append(img_path.stem)


def _identity_fields(label: str) -> dict:
    """Name a face file <student_uuid>.jpg so the API matches by ID, not by (non-unique) name."""
    try:
        return {"student_id": str(uuid.UUID(label))}
    except ValueError:
        return {"student_name": label}


async def push_attendance_webhook(student_name: str, attendance_date: str) -> None:
    if not ATTENDANCE_API_KEY:
        return
    async with httpx.AsyncClient(timeout=10.0) as client:
        await client.post(
            UDAAN_WEBHOOK_URL,
            json={
                **_identity_fields(student_name),
                "attendance_date": attendance_date,
                "status": "PRESENT",
                "source": "cloud-face-attendance",
            },
            headers={"X-Attendance-Key": ATTENDANCE_API_KEY},
        )


async def rtsp_worker_loop() -> None:
    if not RTSP_STREAM_URL:
        return
    cap = cv2.VideoCapture(RTSP_STREAM_URL)
    seen_today: set[tuple[str, str]] = set()
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                await asyncio.sleep(2)
                continue
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            encs = face_recognition.face_encodings(rgb)
            today_str = date.today().isoformat()
            for enc in encs:
                if not known_encodings:
                    continue
                distances = face_recognition.face_distance(known_encodings, enc)
                best_idx = int(np.argmin(distances))
                if distances[best_idx] < 0.52:
                    name = known_names[best_idx]
                    if (name, today_str) not in seen_today:
                        await push_attendance_webhook(name, today_str)
                        seen_today.add((name, today_str))
            await asyncio.sleep(1.0)
    finally:
        cap.release()


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_known_faces()
    worker_task = asyncio.create_task(rtsp_worker_loop()) if RTSP_STREAM_URL else None
    yield
    if worker_task:
        worker_task.cancel()


app = FastAPI(title="Udaan Flow Cloud Face Attendance", lifespan=lifespan)


@app.get("/healthz")
async def healthz():
    return {
        "status": "ok",
        "known_faces": len(known_names),
        "rtsp_active": bool(RTSP_STREAM_URL),
    }


@app.post("/recognize-frame")
async def recognize_frame(file: UploadFile = File(...)):
    raw = await file.read(5 * 1024 * 1024)
    arr = np.frombuffer(raw, dtype=np.uint8)
    frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if frame is None:
        raise HTTPException(status_code=400, detail="Invalid image frame")
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    encs = face_recognition.face_encodings(rgb)
    matched: list[str] = []
    today_str = date.today().isoformat()
    for enc in encs:
        if not known_encodings:
            continue
        distances = face_recognition.face_distance(known_encodings, enc)
        best_idx = int(np.argmin(distances))
        if distances[best_idx] < 0.52:
            name = known_names[best_idx]
            matched.append(name)
            await push_attendance_webhook(name, today_str)
    return {"recognized": matched, "date": today_str}
