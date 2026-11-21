from app.core.database import Base
from sqlalchemy import Column, String, Integer, Uuid, DateTime
import uuid
from datetime import datetime

class Customer(Base):
    __tablename__ = "customers"
    
    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    email = Column(String, nullable=True)
    phone_number = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.utcnow)
