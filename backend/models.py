from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base

class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    image_path = Column(String)  # Path to the image used for encoding
    
    logs = relationship("PresenceLog", back_populates="employee")

class PresenceLog(Base):
    __tablename__ = "presence_logs"

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"))
    timestamp = Column(DateTime, default=datetime.utcnow)
    status = Column(String)  # "present", "absent"

    employee = relationship("Employee", back_populates="logs")
