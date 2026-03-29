from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from typing import Optional
import io
import os
import shutil
from dotenv import load_dotenv

load_dotenv()

import models, schemas, crud, camera
from database import SessionLocal, engine
from openpyxl import Workbook

models.Base.metadata.create_all(bind=engine)

app = FastAPI()

# Create directory if it doesn't exist
if not os.path.exists("known_faces"):
    os.makedirs("known_faces")

# Serve static files for employee images
app.mount("/known_faces", StaticFiles(directory="known_faces"), name="known_faces")

# CORS settings to allow React frontend to connect
cors_origins = os.getenv("CORS_ORIGINS", "*")
allow_origins = ["*"] if cors_origins.strip() == "*" else [o.strip() for o in cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.on_event("startup")
def _startup():
    camera.get_camera()

@app.post("/register", response_model=schemas.Employee)
def register_employee(
    name: str = Form(...), 
    file: UploadFile = File(...), 
    db: Session = Depends(get_db)
):
    # Check if employee already exists
    db_employee = crud.get_employee_by_name(db, name)
    if db_employee:
        raise HTTPException(status_code=400, detail="Employee already registered")
    
    # Save image
    upload_dir = "known_faces"
    if not os.path.exists(upload_dir):
        os.makedirs(upload_dir)
    
    file_path = os.path.join(upload_dir, f"{name}_{file.filename}")
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    # Create employee in DB
    employee_create = schemas.EmployeeCreate(name=name)
    new_employee = crud.create_employee(db, employee_create, file_path)
    
    # Refresh camera known faces
    cam = camera.get_camera()
    cam.load_known_faces()
    
    return new_employee

@app.get("/employees", response_model=list[schemas.Employee])
def list_employees(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return crud.get_employees(db, skip=skip, limit=limit)

@app.get("/logs", response_model=list[schemas.PresenceLog])
def get_logs(limit: int = 50, db: Session = Depends(get_db)):
    return crud.get_recent_logs(db, limit=limit)

@app.get("/status", response_model=list[schemas.EmployeeStatus])
def get_status():
    cam = camera.get_camera()
    return cam.get_status_snapshot()

def _parse_iso_datetime(value: Optional[str], default: datetime) -> datetime:
    if not value:
        return default
    v = value.strip()
    if v.endswith("Z"):
        v = v[:-1] + "+00:00"
    dt = datetime.fromisoformat(v)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt

def _normalize_status(status: str) -> str:
    if status == "present":
        return "in_room"
    if status == "absent":
        return "out_room"
    return status

@app.get("/report/summary")
def report_summary(start: Optional[str] = None, end: Optional[str] = None, db: Session = Depends(get_db)):
    end_dt = _parse_iso_datetime(end, datetime.now(timezone.utc))
    start_dt = _parse_iso_datetime(start, end_dt.replace(hour=0, minute=0, second=0, microsecond=0))
    if end_dt <= start_dt:
        raise HTTPException(status_code=400, detail="Invalid time range")

    employees = crud.get_employees(db)
    total_seconds = (end_dt - start_dt).total_seconds()
    rows = []

    for emp in employees:
        prev = crud.get_last_log_before(db, emp.id, start_dt)
        current_status = _normalize_status(prev.status) if prev else "out_room"
        cursor = start_dt
        in_room_seconds = 0.0

        logs = crud.get_logs_for_employee_in_range(db, emp.id, start_dt, end_dt)
        for log in logs:
            ts = log.timestamp
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=timezone.utc)
            if ts < start_dt:
                continue
            if current_status == "in_room":
                in_room_seconds += (ts - cursor).total_seconds()
            cursor = ts
            current_status = _normalize_status(log.status)

        if current_status == "in_room":
            in_room_seconds += (end_dt - cursor).total_seconds()

        in_room_seconds = max(0.0, min(total_seconds, in_room_seconds))
        out_room_seconds = max(0.0, total_seconds - in_room_seconds)

        rows.append(
            {
                "employee_id": emp.id,
                "name": emp.name,
                "in_room_seconds": int(in_room_seconds),
                "out_room_seconds": int(out_room_seconds),
            }
        )

    return {
        "start": start_dt.isoformat(),
        "end": end_dt.isoformat(),
        "rows": rows,
    }

@app.get("/report/excel")
def report_excel(start: Optional[str] = None, end: Optional[str] = None, db: Session = Depends(get_db)):
    summary = report_summary(start=start, end=end, db=db)
    wb = Workbook()
    ws = wb.active
    ws.title = "Ringkasan"
    ws.append(["ID", "Nama", "Jam di Ruangan", "Jam di Luar", "Menit di Ruangan", "Menit di Luar"])
    for row in summary["rows"]:
        in_sec = row["in_room_seconds"]
        out_sec = row["out_room_seconds"]
        ws.append(
            [
                row["employee_id"],
                row["name"],
                round(in_sec / 3600, 2),
                round(out_sec / 3600, 2),
                round(in_sec / 60, 2),
                round(out_sec / 60, 2),
            ]
        )

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    filename = f"monitoring_{summary['start']}_{summary['end']}.xlsx".replace(":", "-")
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )

def gen(camera_obj):
    while True:
        frame = camera_obj.get_frame()
        if frame is not None:
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n\r\n')

@app.get("/video_feed")
def video_feed():
    return StreamingResponse(gen(camera.get_camera()),
                    media_type='multipart/x-mixed-replace; boundary=frame')

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
