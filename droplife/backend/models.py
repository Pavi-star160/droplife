from sqlalchemy import Column, Integer, String, ForeignKey, Float
from sqlalchemy.orm import relationship
from .database import Base

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    phone = Column(String, unique=True, nullable=False)
    phone_number = Column(String, unique=True, nullable=True)
    password_hash = Column(String, nullable=False)
    role = Column(String, nullable=False, default="Donor")  # Donor | HospitalAdmin | CentreAdmin
    blood_group = Column(String, nullable=True)  # required for donors
    availability_status = Column(Integer, default=0)  # 0 not available, 1 available
    location = Column(String, nullable=True)
    age = Column(Integer, nullable=True)
    health_issues = Column(String, nullable=True)
    weight = Column(Float, nullable=True)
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
    # optional numeric priority (higher means more urgent/closer to hospital)
    priority = Column(Integer, nullable=True, default=0)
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
    expiry_date = Column(String, nullable=True)  # ISO date
    location = Column(String, nullable=True)  # specific shelf/location
    centre_id = Column(Integer, ForeignKey("users.id"))

class HospitalRequest(Base):
    __tablename__ = "hospital_requests"
    id = Column(Integer, primary_key=True, index=True)
    blood_group = Column(String, nullable=False)
    units_needed = Column(Integer, nullable=False)
    hospital_id = Column(Integer, ForeignKey("users.id"))
    status = Column(String, nullable=False, default="PENDING")  # PENDING | ACCEPTED | COMPLETED
    created_at = Column(String, default="")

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

class SMSLog(Base):
    __tablename__ = "sms_logs"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    phone_number = Column(String, nullable=False)
    message = Column(String, nullable=False)
    request_id = Column(Integer, ForeignKey("blood_requests.id"), nullable=True)
    status = Column(String, nullable=False, default="PENDING")  # PENDING | SENT | FAILED
    sent_at = Column(String, nullable=True)
    error_message = Column(String, nullable=True)


class NotificationLog(Base):
    __tablename__ = "notification_logs"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    type = Column(String, nullable=False)  # e.g. 'whatsapp'
    message = Column(String, nullable=False)
    request_id = Column(Integer, ForeignKey("blood_requests.id"), nullable=True)
    status = Column(String, nullable=False, default="PENDING")  # PENDING | SENT | FAILED
    sent_at = Column(String, nullable=True)
    error_message = Column(String, nullable=True)
