from __future__ import annotations
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from typing import Literal

class SignupRequest(BaseModel):
    name: str
    email: EmailStr
    phone: Optional[str] = None
    phone_number: Optional[str] = None
    age: Optional[int] = None
    health_issues: Optional[str] = None
    weight: Optional[float] = None
    location: Optional[str] = None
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
    phone: Optional[str] = None
    phone_number: Optional[str] = None
    role: Literal["Donor","HospitalAdmin","CentreAdmin"]
    points: int
    badge: str
    blood_group: Optional[str] = None
    availability_status: int
    age: Optional[int] = None
    health_issues: Optional[str] = None
    weight: Optional[float] = None
    location: Optional[str] = None
    class Config:
        from_attributes = True

class TokenResponse(BaseModel):
    success: bool = True  # explicit success marker for clients
    access_token: str
    token_type: str = "bearer"
    user: UserOut
    redirect_url: Optional[str] = None

class BloodRequestCreate(BaseModel):
    blood_group: str
    units_required: int
    hospital: str
    location: str
    emergency_level: str
    # optional priority (numeric) override; if not provided will be derived from emergency_level/units
    priority: Optional[int] = None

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
    # numeric priority stored in database
    priority: Optional[int] = None
    # computed priority score/level in case AI logic is applied
    priority_level: Optional[str] = None
    priority_score: Optional[int] = None
    class Config:
        from_attributes = True

class AIResult(BaseModel):
    priority_score: int
    level: str

class CreateRequestResponse(BaseModel):
    request: BloodRequestOut
    ai: AIResult
    matched_count: Optional[int] = None
    # when called by admin, full donor list sorted by distance may be returned
    matched_donors: Optional[List[NearbyDonor]] = None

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

class AcceptDonor(BaseModel):
    request_id: int
    donor_id: Optional[int] = None
    # if donor_id is omitted or null the offer is considered rejected

class CandidateDonor(BaseModel):
    id: int
    name: str
    blood_group: str
    location: Optional[str] = None
    distance_km: Optional[float] = None

class BloodRequestsResponse(BaseModel):
    requests: List[BloodRequestOut]

class AvailabilityToggle(BaseModel):
    available: bool

class DonorRespond(BaseModel):
    request_id: int
    # Accept flexible text here; endpoint will validate allowed values (e.g. "Accepted", "AVAILABLE")
    response: str

class ProfileUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    phone_number: Optional[str] = None
    blood_group: Optional[str] = None
    location: Optional[str] = None
    age: Optional[int] = None
    health_issues: Optional[str] = None
    weight: Optional[float] = None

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

# logs for external channels like WhatsApp
class NotificationLogOut(BaseModel):
    id: int
    user_id: int
    type: str
    message: str
    request_id: Optional[int] = None
    status: str
    sent_at: Optional[str] = None
    error_message: Optional[str] = None
    class Config:
        from_attributes = True

class NotificationLogsResponse(BaseModel):
    logs: List[NotificationLogOut]

class MarkReadRequest(BaseModel):
    notification_id: Optional[int] = None  # if missing, mark all as read

# centre/blood stock models
class CentreStockItem(BaseModel):
    id: int
    blood_group: str
    units_available: int
    expiry_date: Optional[str] = None
    location: Optional[str] = None
    class Config:
        from_attributes = True

class CentreStockResponse(BaseModel):
    stock: List[CentreStockItem]

class CentreStockUpdate(BaseModel):
    blood_group: str
    units: int
    expiry_date: Optional[str] = None
    location: Optional[str] = None

# hospital request creation by hospitals
class HospitalRequestCreate(BaseModel):
    blood_group: str
    units_needed: int
    # hospital_id is inferred from auth user

class HospitalRequestOut(BaseModel):
    id: int
    blood_group: str
    units_needed: int
    hospital_id: int
    status: str
    created_at: Optional[str] = None
    class Config:
        from_attributes = True

class HospitalRequestsResponse(BaseModel):
    requests: List[HospitalRequestOut]

# suggestions for redistribution
class RedistributionSuggestion(BaseModel):
    blood_group: str
    units_available: int
    expiry_date: Optional[str] = None
    location: Optional[str] = None

class RedistributionResponse(BaseModel):
    suggestions: List[RedistributionSuggestion]
