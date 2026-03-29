from sqlalchemy.orm import Session
import models, schemas
from datetime import datetime

def get_employee_by_name(db: Session, name: str):
    return db.query(models.Employee).filter(models.Employee.name == name).first()

def create_employee(db: Session, employee: schemas.EmployeeCreate, image_path: str):
    db_employee = models.Employee(name=employee.name, image_path=image_path)
    db.add(db_employee)
    db.commit()
    db.refresh(db_employee)
    return db_employee

def get_employees(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.Employee).offset(skip).limit(limit).all()

def create_presence_log(db: Session, log: schemas.PresenceLogCreate):
    db_log = models.PresenceLog(**log.model_dump())
    db.add(db_log)
    db.commit()
    db.refresh(db_log)
    return db_log

def get_recent_logs(db: Session, limit: int = 50):
    return db.query(models.PresenceLog).order_by(models.PresenceLog.timestamp.desc()).limit(limit).all()

def get_logs_for_employee_in_range(db: Session, employee_id: int, start: datetime, end: datetime):
    return (
        db.query(models.PresenceLog)
        .filter(models.PresenceLog.employee_id == employee_id)
        .filter(models.PresenceLog.timestamp >= start)
        .filter(models.PresenceLog.timestamp <= end)
        .order_by(models.PresenceLog.timestamp.asc())
        .all()
    )

def get_last_log_before(db: Session, employee_id: int, ts: datetime):
    return (
        db.query(models.PresenceLog)
        .filter(models.PresenceLog.employee_id == employee_id)
        .filter(models.PresenceLog.timestamp < ts)
        .order_by(models.PresenceLog.timestamp.desc())
        .first()
    )
