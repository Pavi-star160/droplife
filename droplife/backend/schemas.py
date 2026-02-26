from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from typing import Literal

class SignupRequest(BaseModel):
    name: str
    email: EmailStr
    phone: str
    password: str
    role: Literal["Donor","HospitalAdmin","CentreAdmin"] = "Donor"
    blood_group: Optional[str] = None

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class UserOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    phone: str
    role: Literal["Donor","HospitalAdmin","CentreAdmin"]
    points: int
    badge: str
    blood_group: Optional[str] = None
    availability_status: int
    class Config:
        from_attributes = True

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut

class BloodRequestCreate(BaseModel):
    blood_group: str
    units_required: int
    hospital: str
    location: str
    emergency_level: str

class BloodRequestOut(BaseModel):
    id: int
    blood_group: str
    units: int
    hospital: str
    location: str
    emergency_level: str
    status: str
    hospital_id: Optional[int] = None
    donor_id: Optional[int] = None
    donor_response: Optional[str] = None
    class Config:
        from_attributes = True

class AIResult(BaseModel):
    priority_score: int
    level: str

class CreateRequestResponse(BaseModel):
    request: BloodRequestOut
    ai: AIResult
    matched_count: Optional[int] = None

class RewardUpdate(BaseModel):
    delta: int

class NearbyDonor(BaseModel):
    name: str
    blood_group: str
    distance_km: float

class NearbyDonorsResponse(BaseModel):
    donors: List[NearbyDonor]

class DisasterModeRequest(BaseModel):
    region: str
    message: str

class DisasterModeResponse(BaseModel):
    acknowledged: bool
    donors: List[NearbyDonor]

class DisasterToggleRequest(BaseModel):
    active: bool

class DisasterStatusResponse(BaseModel):
    active: bool

class RequestStatusUpdate(BaseModel):
    request_id: int
    status: str  # PENDING | APPROVED | COMPLETED

class BloodRequestsResponse(BaseModel):
    requests: List[BloodRequestOut]

class AvailabilityToggle(BaseModel):
    available: bool

class DonorRespond(BaseModel):
    request_id: int
    response: Literal["AVAILABLE","NOT_AVAILABLE"]

class ProfileUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    blood_group: Optional[str] = None
    location: Optional[str] = None

class DonationHistoryItem(BaseModel):
    id: int
    hospital_name: str
    blood_group: Optional[str] = None
    units: int
    created_at: Optional[str] = None

class DonationHistoryResponse(BaseModel):
    items: List[DonationHistoryItem]

class NotificationOut(BaseModel):
    id: int
    message: str
    is_read: int
    created_at: Optional[str] = None
    class Config:
        from_attributes = True

class NotificationsResponse(BaseModel):
    notifications: List[NotificationOut]
    unread_count: int

class MarkReadRequest(BaseModel):
    notification_id: Optional[int] = None  # if missing, mark all as read
