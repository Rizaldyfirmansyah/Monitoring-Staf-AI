from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional

class PresenceLogBase(BaseModel):
    employee_id: int
    status: str

class PresenceLogCreate(PresenceLogBase):
    pass

class PresenceLog(PresenceLogBase):
    id: int
    timestamp: datetime

    class Config:
        from_attributes = True

class EmployeeBase(BaseModel):
    name: str

class EmployeeCreate(EmployeeBase):
    pass

class Employee(EmployeeBase):
    id: int
    image_path: Optional[str]
    logs: List[PresenceLog] = []

    class Config:
        from_attributes = True

class EmployeeStatus(BaseModel):
    employee_id: int
    name: str
    status: str
    last_seen_ts: Optional[float]
