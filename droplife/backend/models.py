from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship
from .database import Base

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    phone = Column(String, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(String, nullable=False, default="Donor")  # Donor | HospitalAdmin | CentreAdmin
    blood_group = Column(String, nullable=True)  # required for donors
    availability_status = Column(Integer, default=0)  # 0 not available, 1 available
    location = Column(String, nullable=True)
    points = Column(Integer, default=0)
    badge = Column(String, default="")
    requests = relationship("BloodRequest", back_populates="requester", foreign_keys="BloodRequest.user_id")

class BloodRequest(Base):
    __tablename__ = "blood_requests"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    blood_group = Column(String, nullable=False)
    units = Column(Integer, nullable=False)  # units_required
    hospital = Column(String, nullable=False)
    location = Column(String, nullable=False)
    emergency_level = Column(String, nullable=False)
    status = Column(String, nullable=False, default="PENDING")  # PENDING | DONOR_CONFIRMED | COMPLETED | APPROVED | REJECTED
    hospital_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    donor_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    donor_response = Column(String, nullable=True)  # AVAILABLE | NOT_AVAILABLE
    requester = relationship("User", foreign_keys=[user_id], back_populates="requests")
    hospital_user = relationship("User", foreign_keys=[hospital_id])
    donor_user = relationship("User", foreign_keys=[donor_id])

class DisasterState(Base):
    __tablename__ = "disaster_state"
    id = Column(Integer, primary_key=True, index=True)
    active = Column(Integer, default=0)  # 0 or 1

class BloodStock(Base):
    __tablename__ = "blood_stock"
    id = Column(Integer, primary_key=True, index=True)
    blood_group = Column(String, nullable=False)
    units_available = Column(Integer, nullable=False, default=0)
    centre_id = Column(Integer, ForeignKey("users.id"))

class DonationHistory(Base):
    __tablename__ = "donation_history"
    id = Column(Integer, primary_key=True, index=True)
    donor_id = Column(Integer, ForeignKey("users.id"))
    hospital_id = Column(Integer, ForeignKey("users.id"))
    request_id = Column(Integer, ForeignKey("blood_requests.id"))
    units = Column(Integer, nullable=False, default=1)
    note = Column(String, default="")
    created_at = Column(String, default="")

class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    message = Column(String, nullable=False)
    is_read = Column(Integer, default=0)  # 0 unread, 1 read
    created_at = Column(String, default="")
