from fastapi import FastAPI, Depends, HTTPException, status
from fastapi import WebSocket, WebSocketDisconnect, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
import os
from sqlalchemy.orm import Session
from typing import List
from sqlalchemy.exc import IntegrityError
from sqlalchemy import text, or_
from .database import Base, engine, get_db
from . import models, schemas, auth
from .ai_logic import compute_priority
from .sms_service import sms_service
from sqlalchemy import text
from datetime import datetime
from jose import jwt, JWTError
import asyncio

Base.metadata.create_all(bind=engine)

# SQLite lightweight migration to ensure new columns exist
with engine.connect() as conn:
    try:
        ucols = [r[1] for r in conn.execute(text("PRAGMA table_info(users)")).fetchall()]
        if "location" not in ucols:
            conn.execute(text("ALTER TABLE users ADD COLUMN location TEXT"))
        if "blood_group" not in ucols:
            conn.execute(text("ALTER TABLE users ADD COLUMN blood_group TEXT"))
        if "availability_status" not in ucols:
            conn.execute(text("ALTER TABLE users ADD COLUMN availability_status INTEGER DEFAULT 0"))
        if "phone_number" not in ucols:
            conn.execute(text("ALTER TABLE users ADD COLUMN phone_number TEXT"))
        if "age" not in ucols:
            conn.execute(text("ALTER TABLE users ADD COLUMN age INTEGER"))
        if "health_issues" not in ucols:
            conn.execute(text("ALTER TABLE users ADD COLUMN health_issues TEXT"))
        if "weight" not in ucols:
            conn.execute(text("ALTER TABLE users ADD COLUMN weight REAL"))
    except Exception:
        pass
    # ensure role values are standardized
    try:
        for row in conn.execute(text("SELECT id, role FROM users")).fetchall():
            uid, role = row
            if role not in ("Donor","HospitalAdmin","CentreAdmin"):
                newrole = "Donor"
                if role:
                    rl = role.strip().lower()
                    if "hospital" in rl:
                        newrole = "HospitalAdmin"
                    elif "centre" in rl:
                        newrole = "CentreAdmin"
                conn.execute(text("UPDATE users SET role = :r WHERE id = :u"), {"r": newrole, "u": uid})
    except Exception:
        pass
    try:
        rcols = [r[1] for r in conn.execute(text("PRAGMA table_info(blood_requests)")).fetchall()]
        if "hospital_id" not in rcols:
            conn.execute(text("ALTER TABLE blood_requests ADD COLUMN hospital_id INTEGER"))
        if "donor_id" not in rcols:
            conn.execute(text("ALTER TABLE blood_requests ADD COLUMN donor_id INTEGER"))
        if "donor_response" not in rcols:
            conn.execute(text("ALTER TABLE blood_requests ADD COLUMN donor_response TEXT"))
        if "priority" not in rcols:
            conn.execute(text("ALTER TABLE blood_requests ADD COLUMN priority INTEGER DEFAULT 0"))
    except Exception:
        pass
    # ensure notification_logs table exists
    try:
        ncols = [r[1] for r in conn.execute(text("PRAGMA table_info(notification_logs)")).fetchall()]
    except Exception:
        # create table if missing
        conn.execute(text(
            "CREATE TABLE IF NOT EXISTS notification_logs ("
            "id INTEGER PRIMARY KEY, user_id INTEGER, type TEXT NOT NULL, message TEXT NOT NULL, "
            "request_id INTEGER, status TEXT NOT NULL DEFAULT 'PENDING', sent_at TEXT, error_message TEXT)"
        ))

    # migrations for centre-related tables/columns
    try:
        scols = [r[1] for r in conn.execute(text("PRAGMA table_info(blood_stock)")).fetchall()]
        if "expiry_date" not in scols:
            conn.execute(text("ALTER TABLE blood_stock ADD COLUMN expiry_date TEXT"))
        if "location" not in scols:
            conn.execute(text("ALTER TABLE blood_stock ADD COLUMN location TEXT"))
    except Exception:
        pass
    try:
        conn.execute(text(
            "CREATE TABLE IF NOT EXISTS hospital_requests ("
            "id INTEGER PRIMARY KEY, blood_group TEXT NOT NULL, units_needed INTEGER NOT NULL, "
            "hospital_id INTEGER, status TEXT NOT NULL DEFAULT 'PENDING', created_at TEXT)"
        ))
    except Exception:
        pass

app = FastAPI(title="DropLife API", version="1.0.0")

# create some basic users for manual testing if database is empty
@app.on_event("startup")
def ensure_test_users():
    # seeding sample users is disabled by default. To enable it set
    # environment variable `CREATE_SAMPLE_USERS=1` AND run in development
    # mode (FASTAPI_ENV=development). This prevents accidental population
    # of test accounts in non-development environments.
    env = os.getenv("FASTAPI_ENV", os.getenv("ENV", "development"))
    allow_seed = os.getenv("CREATE_SAMPLE_USERS", "0") in ("1", "true")
    if env != "development" or not allow_seed:
        return

    db = next(get_db())
    try:
        # donor
        if not db.query(models.User).filter(models.User.email == "donor@example.com").first():
            db.add(models.User(
                name="Sample Donor",
                email="donor@example.com",
                phone="0000000000",
                password_hash=auth.get_password_hash("password"),
                role="Donor",
                blood_group="O+",
                availability_status=1,
                points=0,
                badge=""
            ))
        # hospital admin
        if not db.query(models.User).filter(models.User.email == "hospital@example.com").first():
            db.add(models.User(
                name="Sample Hospital",
                email="hospital@example.com",
                phone="0000000001",
                password_hash=auth.get_password_hash("password"),
                role="HospitalAdmin",
                location="City Hospital"
            ))
        # centre admin
        if not db.query(models.User).filter(models.User.email == "centre@example.com").first():
            db.add(models.User(
                name="Sample Centre",
                email="centre@example.com",
                phone="0000000002",
                password_hash=auth.get_password_hash("password"),
                role="CentreAdmin",
                location="Central Blood Bank"
            ))
        db.commit()
    except Exception:
        db.rollback()

# simple health check – the frontend may ping this when starting to make sure
# the backend is running and reachable.
@app.get("/health")
def health_check():
    return {"status": "ok"}

# determine which origins may talk to the API. in development the
# frontend is served from http://127.0.0.1:5173 (or 5175 for preview), so
# include that address explicitly or use '*' for convenience. setting the
# environment variable `DROPLIFE_ALLOWED_ORIGINS` lets you override this.
ALLOWED_ORIGINS = os.environ.get("DROPLIFE_ALLOWED_ORIGINS", "*").split(",")
print(f"CORS origins allowed: {ALLOWED_ORIGINS}")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,  # tokens are sent via headers but keep this permissive
    allow_methods=["*"],
    allow_headers=["*"],
)

def determine_badge(points: int) -> str:
    if points >= 2000:
        return "Emergency Hero"
    if points >= 1000:
        return "Lifesaver"
    if points >= 500:
        return "5 Donations"
    if points >= 100:
        return "First Donation"
    return ""

def role_required(allowed: list[str]):
    def dep(user: models.User = Depends(auth.get_current_user)):
        if user.role not in allowed:
            raise HTTPException(status_code=403, detail="Forbidden")
        return user
    return dep

class WSManager:
    def __init__(self):
        self.active = {}
    async def connect(self, user_id: int, ws: WebSocket):
        await ws.accept()
        self.active.setdefault(user_id, set()).add(ws)
    def disconnect(self, user_id: int, ws: WebSocket):
        try:
            self.active.get(user_id, set()).discard(ws)
            if not self.active.get(user_id):
                self.active.pop(user_id, None)
        except Exception:
            pass
    async def send_to_user(self, user_id: int, data: dict):
        conns = list(self.active.get(user_id, []))
        for ws in conns:
            try:
                await ws.send_json(data)
            except Exception:
                self.disconnect(user_id, ws)
    async def send_to_users(self, user_ids: list[int], data: dict):
        for uid in set(user_ids):
            await self.send_to_user(uid, data)

manager = WSManager()

@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    token = ws.query_params.get("token")
    if not token:
        await ws.close()
        return
    try:
        payload = jwt.decode(token, auth.SECRET_KEY, algorithms=[auth.ALGORITHM])
        uid = int(payload.get("sub"))
    except Exception:
        await ws.close()
        return
    await manager.connect(uid, ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(uid, ws)

@app.post("/signup", response_model=schemas.TokenResponse)
def signup(payload: schemas.SignupRequest, db: Session = Depends(get_db)):
    # preliminary validations (raise HTTPException directly)
    phone_val = payload.phone or payload.phone_number
    existing = db.query(models.User).filter(
        (models.User.email == payload.email) |
        ((models.User.phone == phone_val) if phone_val else False) |
        ((models.User.phone_number == phone_val) if phone_val else False)
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email or phone already registered")
    if payload.role == "Donor" and not payload.blood_group:
        raise HTTPException(status_code=400, detail="Blood group required for donors")
    if payload.role in ("HospitalAdmin","CentreAdmin") and not payload.location:
        raise HTTPException(status_code=400, detail="Location required for admin accounts")

    # proceed with creation, handle DB errors separately
    try:
        hashed = auth.get_password_hash(payload.password)
        user = models.User(
            name=payload.name,
            email=payload.email,
            phone=payload.phone or payload.phone_number,
            phone_number=payload.phone_number or payload.phone,
            password_hash=hashed,
            role=payload.role,
            blood_group=payload.blood_group if payload.role=="Donor" else None,
            availability_status=0 if payload.role=="Donor" else 1,
            points=0,
            badge="",
            age=payload.age,
            health_issues=payload.health_issues,
            weight=payload.weight,
            location=payload.location
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        token = auth.create_access_token({"sub": str(user.id)})
        # determine redirect based on role
        redirect = None
        if user.role == "Donor":
            redirect = "/donor-dashboard"
        elif user.role == "HospitalAdmin":
            redirect = "/hospital-dashboard"
        elif user.role == "CentreAdmin":
            redirect = "/centre-dashboard"
        return {"success": True, "access_token": token, "token_type": "bearer", "user": user, "redirect_url": redirect}
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Email or phone already registered")
    except Exception as e:
        db.rollback()
        print("Signup error:", repr(e))
        raise HTTPException(status_code=500, detail="Signup failed")

@app.post("/login", response_model=schemas.TokenResponse)
def login(payload: schemas.LoginRequest, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == payload.email).first()
    if not user or not auth.verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    # normalize legacy role values (migrate on read)
    if user.role not in ("Donor", "HospitalAdmin", "CentreAdmin"):
        lowered = (user.role or "").strip().lower()
        if "hospital" in lowered:
            user.role = "HospitalAdmin"
        elif "centre" in lowered:
            user.role = "CentreAdmin"
        else:
            user.role = "Donor"
        db.add(user); db.commit(); db.refresh(user)
    token = auth.create_access_token({"sub": str(user.id)})
    # determine redirect path based on role
    redirect = None
    if user.role == "Donor":
        redirect = "/donor-dashboard"
    elif user.role == "HospitalAdmin":
        redirect = "/hospital-dashboard"
    elif user.role == "CentreAdmin":
        redirect = "/centre-dashboard"
    # return explicit success flag for clarity
    return {"success": True, "access_token": token, "token_type": "bearer", "user": user, "redirect_url": redirect}

@app.get("/user_profile", response_model=schemas.UserOut)
def user_profile(current_user: models.User = Depends(auth.get_current_user)):
    return current_user

@app.post("/create_request", response_model=schemas.CreateRequestResponse)
def create_request(payload: schemas.BloodRequestCreate, background_tasks: BackgroundTasks, db: Session = Depends(get_db), current_user: models.User = Depends(role_required(["HospitalAdmin"]))):
    # HospitalAdmin only - this is the non-emergency variant used by clients historically
    d = db.query(models.DisasterState).filter(models.DisasterState.id == 1).first()
    eff_emergency = payload.emergency_level
    if d and d.active:
        eff_emergency = "Critical"

    # determine numeric priority if provided
    priority_val = payload.priority if payload.priority is not None else None
    if priority_val is None:
        # derive from compute_priority (use score as integer)
        priority_val = compute_priority(eff_emergency, payload.units_required)["priority_score"]

    req = models.BloodRequest(
        user_id=current_user.id,
        hospital_id=current_user.id,
        blood_group=payload.blood_group,
        units=payload.units_required,
        hospital=payload.hospital,
        location=payload.location,
        emergency_level=eff_emergency,
        priority=priority_val,
        status="PENDING",
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    
    # rare-group override: activate all donors of this group automatically
    if payload.blood_group in ["O-","AB-","B-","A-"]:
        db.query(models.User).filter(models.User.blood_group==payload.blood_group).update({"availability_status":1})
        db.commit()

    # STRICT BLOOD GROUP MATCHING: exact-match donors only
    donors = db.query(models.User).filter(
        models.User.role=="Donor",
        models.User.blood_group==payload.blood_group,
        models.User.availability_status==1
    ).all()
    # sort donors by location (simple lexicographic distance proxy)
    donors_sorted = sorted(donors, key=lambda u: u.location or "")
    ids = [u.id for u in donors_sorted]
    data = {"type":"new_request","request":{"id":req.id,"blood_group":req.blood_group,"units":req.units,"hospital":req.hospital,"location":req.location,"priority":priority_val,"status":req.status}}
    if ids:
        background_tasks.add_task(manager.send_to_users, ids, data)
        now = datetime.utcnow().isoformat()
        for uid in ids:
            n = models.Notification(user_id=uid, message=f"Emergency blood request: {req.blood_group} • {req.units}u at {req.hospital}", is_read=0, created_at=now)
            db.add(n)
        db.commit()
    ai = compute_priority(eff_emergency, payload.units_required)
    # convert donors to NearbyDonor for convenience
    matched_list = [schemas.NearbyDonor(name=u.name, blood_group=u.blood_group, distance_km=0.0) for u in donors_sorted]
    return {"request": req, "ai": ai, "matched_count": len(ids), "matched_donors": matched_list}

@app.post("/emergency-request", response_model=schemas.CreateRequestResponse)
def emergency_request(payload: schemas.BloodRequestCreate, background_tasks: BackgroundTasks, db: Session = Depends(get_db), current_user: models.User = Depends(role_required(["HospitalAdmin"]))):
    # identical to /create_request but retains SMS/whatsapp behaviour
    d = db.query(models.DisasterState).filter(models.DisasterState.id == 1).first()
    eff_emergency = payload.emergency_level
    if d and d.active:
        eff_emergency = "Critical"
    priority_val = payload.priority if payload.priority is not None else None
    if priority_val is None:
        priority_val = compute_priority(eff_emergency, payload.units_required)["priority_score"]

    req = models.BloodRequest(
        user_id=current_user.id,
        hospital_id=current_user.id,
        blood_group=payload.blood_group,
        units=payload.units_required,
        hospital=payload.hospital,
        location=payload.location,
        emergency_level=eff_emergency,
        priority=priority_val,
        status="PENDING",
    )
    db.add(req)
    db.commit()
    db.refresh(req)

    # rare-group auto availability
    if payload.blood_group in ["O-","AB-","B-","A-"]:
        db.query(models.User).filter(models.User.blood_group==payload.blood_group).update({"availability_status":1})
        db.commit()
    
    # STRICT BLOOD GROUP MATCHING
    donors = db.query(models.User).filter(
        models.User.role=="Donor",
        models.User.blood_group==payload.blood_group,
        models.User.availability_status==1
    ).all()
    donors_sorted = sorted(donors, key=lambda u: u.location or "")
    ids = [u.id for u in donors_sorted]
    
    data = {"type":"new_request","request":{"id":req.id,"blood_group":req.blood_group,"units":req.units,"hospital":req.hospital,"location":req.location,"priority":priority_val,"status":req.status}}
    if ids:
        background_tasks.add_task(manager.send_to_users, ids, data)
        # persist in-app notifications
        now = datetime.utcnow().isoformat()
        for uid in ids:
            n = models.Notification(user_id=uid, message=f"Emergency blood request: {req.blood_group} • {req.units}u at {req.hospital}", is_read=0, created_at=now)
            db.add(n)
        # send SMS and whatsapp
        for donor in donors:
            if donor.phone:
                background_tasks.add_task(
                    send_sms_notification,
                    donor.id,
                    donor.phone,
                    payload.blood_group,
                    payload.hospital,
                    payload.units_required,
                    payload.location,
                    req.id,
                    db
                )
                try:
                    whatsapp_body = (
                        f"🚨 Emergency Blood Required\nBlood Group: {payload.blood_group}\nLocation: {payload.hospital}\nUnits: {payload.units_required}\nPlease respond immediately."
                    )
                    background_tasks.add_task(send_whatsapp_notification, donor.id, donor.phone, whatsapp_body, req.id, db)
                except Exception:
                    pass
        db.commit()
    ai = compute_priority(eff_emergency, payload.units_required)
    matched_list = [schemas.NearbyDonor(name=u.name, blood_group=u.blood_group, distance_km=0.0) for u in donors_sorted]
    return {"request": req, "ai": ai, "matched_count": len(ids), "matched_donors": matched_list}


def send_sms_notification(user_id: int, phone: str, blood_group: str, hospital: str, units: int, location: str, request_id: int, db: Session):
    """
    Background task to send SMS notification to donor.
    """
    try:
        # Send SMS via Twilio
        success, message_id = sms_service.send_emergency_notification(
            phone_number=phone,
            blood_group=blood_group,
            hospital=hospital,
            units=units,
            location=location
        )
        
        # Log SMS attempt
        sms_log = models.SMSLog(
            user_id=user_id,
            phone_number=phone,
            message=f"Emergency {blood_group} request: {units}u at {hospital}",
            request_id=request_id,
            status="SENT" if success else "FAILED",
            sent_at=datetime.utcnow().isoformat(),
            error_message=message_id if not success else None
        )
        db.add(sms_log)
        db.commit()
    except Exception as e:
        print(f"Error sending SMS: {str(e)}")


def send_whatsapp_notification(user_id: int, phone: str, message: str, request_id: int, db: Session):
    """
    Background task to send WhatsApp notification via Twilio and log attempt to NotificationLog.
    Guards against duplicate sends by checking for existing successful log for same user+request.
    """
    try:
        # Simple dedupe: if already SENT for this user and request, skip
        existing = db.query(models.NotificationLog).filter(models.NotificationLog.user_id == user_id, models.NotificationLog.request_id == request_id, models.NotificationLog.type == "whatsapp", models.NotificationLog.status == "SENT").first()
        if existing:
            return

        success, sid_or_err = sms_service.send_whatsapp_message(phone_number=phone, body=message)

        nlog = models.NotificationLog(
            user_id=user_id,
            type="whatsapp",
            message=message,
            request_id=request_id,
            status="SENT" if success else "FAILED",
            sent_at=datetime.utcnow().isoformat(),
            error_message=None if success else sid_or_err
        )
        db.add(nlog)
        db.commit()
    except Exception as e:
        try:
            db.rollback()
        except Exception:
            pass
        print(f"Error sending WhatsApp: {str(e)}")
@app.post("/reward_update", response_model=schemas.UserOut)
def reward_update(payload: schemas.RewardUpdate, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    current_user.points = max(0, current_user.points + payload.delta)
    current_user.badge = determine_badge(current_user.points)
    db.add(current_user)
    db.commit()
    db.refresh(current_user)
    return current_user

@app.get("/nearby_donors", response_model=schemas.NearbyDonorsResponse)
def nearby_donors(current_user: models.User = Depends(auth.get_current_user)):
    donors: List[schemas.NearbyDonor] = [
        {"name": "Alex Carter", "blood_group": "O+", "distance_km": 2.4},
        {"name": "Priya Singh", "blood_group": "A-", "distance_km": 3.1},
        {"name": "Diego Lopez", "blood_group": "B+", "distance_km": 4.7},
    ]
    return {"donors": donors}

@app.get("/")
def root():
    return {"status": "ok", "service": "DropLife API"}

@app.post("/disaster_mode", response_model=schemas.DisasterModeResponse)
def disaster_mode(payload: schemas.DisasterModeRequest, current_user: models.User = Depends(auth.get_current_user)):
    donors = [
        {"name": "Alex Carter", "blood_group": "O+", "distance_km": 2.4},
        {"name": "Priya Singh", "blood_group": "A-", "distance_km": 3.1},
        {"name": "Diego Lopez", "blood_group": "B+", "distance_km": 4.7},
    ]
    return {"acknowledged": True, "donors": donors}

@app.get("/disaster_status", response_model=schemas.DisasterStatusResponse)
def disaster_status(db: Session = Depends(get_db)):
    d = db.query(models.DisasterState).filter(models.DisasterState.id == 1).first()
    return {"active": bool(d.active) if d else False}

@app.post("/disaster_activate", response_model=schemas.DisasterStatusResponse)
def disaster_activate(payload: schemas.DisasterToggleRequest, db: Session = Depends(get_db), current_user: models.User = Depends(role_required(["HospitalAdmin","CentreAdmin"]))):
    d = db.query(models.DisasterState).filter(models.DisasterState.id == 1).first()
    if not d:
        d = models.DisasterState(id=1, active=1 if payload.active else 0)
    else:
        d.active = 1 if payload.active else 0
    db.add(d)
    db.commit()
    db.refresh(d)
    return {"active": bool(d.active)}

@app.get("/my_requests", response_model=schemas.BloodRequestsResponse)
def my_requests(db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    rows = db.query(models.BloodRequest).filter(models.BloodRequest.user_id == current_user.id).all()
    return {"requests": rows}

# --- new admin helpers ------------------------------------------------------
@app.post("/admin/create-request", response_model=schemas.CreateRequestResponse)
def admin_create_request(payload: schemas.BloodRequestCreate, background_tasks: BackgroundTasks, db: Session = Depends(get_db), current_user: models.User = Depends(role_required(["HospitalAdmin"]))):
    # simply delegate to the existing emergency_request logic so that vendor notifications remain intact
    return emergency_request(payload, background_tasks, db, current_user)

@app.get("/admin/request/{req_id}/candidates", response_model=List[schemas.CandidateDonor])
def request_candidates(req_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(role_required(["HospitalAdmin"]))):
    br = db.query(models.BloodRequest).filter(models.BloodRequest.id == req_id).first()
    if not br:
        raise HTTPException(status_code=404, detail="Request not found")
    # only hospital that created the request may inspect
    if br.hospital_id != current_user.id:
        raise HTTPException(status_code=403, detail="Forbidden")
    # get available donors matching group
    donors = db.query(models.User).filter(
        models.User.role == "Donor",
        models.User.blood_group == br.blood_group,
        models.User.availability_status == 1
    ).all()
    # simple distance sort by location string
    sorted_donors = sorted(donors, key=lambda u: u.location or "")
    result = []
    for u in sorted_donors:
        result.append(schemas.CandidateDonor(id=u.id, name=u.name, blood_group=u.blood_group, location=u.location))
    return result

@app.post("/admin/accept-donor", response_model=schemas.BloodRequestOut)
def admin_accept_donor(payload: schemas.AcceptDonor, background_tasks: BackgroundTasks, db: Session = Depends(get_db), current_user: models.User = Depends(role_required(["HospitalAdmin"]))):
    br = db.query(models.BloodRequest).filter(models.BloodRequest.id == payload.request_id).first()
    if not br:
        raise HTTPException(status_code=404, detail="Request not found")
    if br.hospital_id != current_user.id:
        raise HTTPException(status_code=403, detail="Forbidden")
    if payload.donor_id:
        br.donor_id = payload.donor_id
        br.status = "DONOR_CONFIRMED"
        # notify donor specifically
        data = {"type":"donor_accepted","request_id":br.id}
        background_tasks.add_task(manager.send_to_users, [payload.donor_id], data)
        now = datetime.utcnow().isoformat()
        n = models.Notification(user_id=payload.donor_id, message=f"Your offer for request {br.id} has been accepted", is_read=0, created_at=now)
        db.add(n)
    else:
        # rejection of current donor offer
        br.status = "REJECTED"
    db.add(br)
    db.commit()
    db.refresh(br)
    return br

@app.post("/request_status", response_model=schemas.BloodRequestOut)
def request_status(payload: schemas.RequestStatusUpdate, db: Session = Depends(get_db), current_user: models.User = Depends(role_required(["HospitalAdmin"]))):
    br = db.query(models.BloodRequest).filter(models.BloodRequest.id == payload.request_id).first()
    if not br:
        raise HTTPException(status_code=404, detail="Request not found")
    br.status = payload.status
    db.add(br)
    db.commit()
    db.refresh(br)
    return br

# Donor Endpoints
@app.post("/donor/availability", response_model=schemas.UserOut)
def donor_availability(payload: schemas.AvailabilityToggle, db: Session = Depends(get_db), current_user: models.User = Depends(role_required(["Donor"]))):
    current_user.availability_status = 1 if payload.available else 0
    db.add(current_user); db.commit(); db.refresh(current_user)
    return current_user

@app.get("/donor/requests", response_model=schemas.BloodRequestsResponse)
def donor_requests(db: Session = Depends(get_db), current_user: models.User = Depends(role_required(["Donor"]))):
    # STRICT ROLE-BASED ACCESS: Only Donors can fetch their matching requests
    if not current_user.availability_status:
        return {"requests": []}
    
    # STRICT BLOOD GROUP MATCHING: Fetch only requests that exactly match donor's blood group
    # A Donor with O+ blood group will ONLY see O+ requests, never A+, B+, or AB+ requests
    q = db.query(models.BloodRequest).filter(
        models.BloodRequest.blood_group == (current_user.blood_group or ""),  # EXACT MATCH
        models.BloodRequest.status.in_(["PENDING","APPROVED","DONOR_CONFIRMED"]),
        or_(models.BloodRequest.donor_id == None, models.BloodRequest.donor_id == current_user.id)  # FIXED: Use proper NULL comparison
    ).all()
    return {"requests": q}

@app.get("/donor/emergency-requests", response_model=schemas.BloodRequestsResponse)
def donor_emergency_requests(db: Session = Depends(get_db), current_user: models.User = Depends(role_required(["Donor"]))):
    """
    GET emergency blood requests matching donor's blood group.
    Only returns PENDING requests that match the donor's blood type and status.
    Used to display emergency alerts on the donor dashboard.
    """
    # STRICT ROLE-BASED ACCESS: Only Donors can fetch emergency requests
    if not current_user.availability_status:
        return {"requests": []}
    
    # STRICT BLOOD GROUP MATCHING: Only exact blood group matches
    q = db.query(models.BloodRequest).filter(
        models.BloodRequest.blood_group == (current_user.blood_group or ""),  # EXACT MATCH
        models.BloodRequest.status == "PENDING",  # Only PENDING emergency requests
        or_(models.BloodRequest.donor_id == None, models.BloodRequest.donor_id == current_user.id)
    ).order_by(models.BloodRequest.id.desc()).all()
    
    return {"requests": q}

@app.post("/donor/respond", response_model=schemas.BloodRequestOut)
def donor_respond(payload: schemas.DonorRespond, background_tasks: BackgroundTasks, db: Session = Depends(get_db), current_user: models.User = Depends(role_required(["Donor"]))):
    """
    Donor responds to a blood request. Validates role, availability, blood group and request status.
    Accepts flexible response text; values like "Accepted" or "AVAILABLE" will be treated as acceptance.
    """
    br = db.query(models.BloodRequest).filter(models.BloodRequest.id == payload.request_id).first()
    if not br:
        raise HTTPException(status_code=404, detail="Request not found")

    # Only pending requests may be accepted
    if (br.status or "").upper() != "PENDING":
        raise HTTPException(status_code=409, detail="Request is not pending")

    # Prevent multi-assignment
    if br.donor_id and br.donor_id != current_user.id:
        raise HTTPException(status_code=409, detail="Request already assigned to another donor")

    # Donor must be available and blood group must match
    if not current_user.availability_status:
        raise HTTPException(status_code=403, detail="Donor is not available")
    if not current_user.blood_group or (br.blood_group != current_user.blood_group):
        raise HTTPException(status_code=403, detail="Blood group mismatch")

    # Interpret response
    resp_norm = (payload.response or "").strip().upper()
    is_accept = resp_norm in ("AVAILABLE","ACCEPTED","ACCEPT")

    try:
        br.donor_response = payload.response
        if is_accept:
            br.donor_id = current_user.id
            br.status = "DONOR_CONFIRMED"
        else:
            # mark explicitly rejected (no assignment)
            br.donor_response = payload.response
        db.add(br)
        db.commit()
        db.refresh(br)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail="Failed to record response")

    # Notify hospital via websocket and persist notification
    if br.hospital_id:
        background_tasks.add_task(manager.send_to_user, br.hospital_id, {"type":"donor_response","request_id":br.id,"donor_id":current_user.id,"response":payload.response})
        now = datetime.utcnow().isoformat()
        msg = f"Donor {current_user.name or current_user.id} responded {payload.response} to request #{br.id}"
        try:
            db.add(models.Notification(user_id=br.hospital_id, message=msg, is_read=0, created_at=now))
            db.commit()
        except Exception:
            db.rollback()

        # send WhatsApp to hospital about donor confirmation when accepted
        if is_accept:
            # prepare message
            hospital = db.query(models.User).filter(models.User.id == br.hospital_id).first()
            if hospital and hospital.phone:
                whatsapp_msg = (
                    f"✅ Donor Confirmed\n"
                    f"Donor Name: {current_user.name or ''}\n"
                    f"Phone: {current_user.phone or ''}\n"
                    f"Blood Group: {br.blood_group}\n"
                    f"Request ID: {br.id}"
                )
                background_tasks.add_task(send_whatsapp_notification, hospital.id, hospital.phone, whatsapp_msg, br.id, db)

    return br

# Notifications APIs
@app.get("/notifications", response_model=schemas.NotificationsResponse)
def notifications(db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    rows = db.query(models.Notification).filter(models.Notification.user_id == current_user.id).order_by(models.Notification.id.desc()).all()
    unread = sum(1 for r in rows if not r.is_read)
    return {"notifications": rows, "unread_count": unread}

@app.post("/notifications/read", response_model=schemas.NotificationsResponse)
def notifications_read(payload: schemas.MarkReadRequest, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    if payload.notification_id:
        n = db.query(models.Notification).filter(models.Notification.id == payload.notification_id, models.Notification.user_id == current_user.id).first()
        if n:
            n.is_read = 1; db.add(n)
    else:
        db.query(models.Notification).filter(models.Notification.user_id == current_user.id, models.Notification.is_read == 0).update({"is_read":1})
    db.commit()
    rows = db.query(models.Notification).filter(models.Notification.user_id == current_user.id).order_by(models.Notification.id.desc()).all()
    unread = sum(1 for r in rows if not r.is_read)
    return {"notifications": rows, "unread_count": unread}

# External notification logs (SMS, WhatsApp, etc.)
@app.get("/notification-logs", response_model=schemas.NotificationLogsResponse)
def get_notification_logs(request_id: int = None, status: str = None, limit: int = 100, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    """
    List external notification logs (SMS, WhatsApp, etc.).
    Optional filters: request_id, status (PENDING|SENT|FAILED).
    Returns most recent logs first (limited to 100 by default).
    """
    q = db.query(models.NotificationLog).order_by(models.NotificationLog.id.desc())
    if request_id:
        q = q.filter(models.NotificationLog.request_id == request_id)
    if status:
        q = q.filter(models.NotificationLog.status == status)
    logs = q.limit(limit).all()
    return {"logs": logs}

@app.get("/notification-logs/user/{user_id}", response_model=schemas.NotificationLogsResponse)
def get_user_notification_logs(user_id: int, limit: int = 100, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    """
    List external notification logs for a specific user.
    """
    logs = db.query(models.NotificationLog).filter(models.NotificationLog.user_id == user_id).order_by(models.NotificationLog.id.desc()).limit(limit).all()
    return {"logs": logs}

@app.get("/notification-logs/request/{request_id}", response_model=schemas.NotificationLogsResponse)
def get_request_notification_logs(request_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    """
    List all external notifications for a specific blood request.
    """
    logs = db.query(models.NotificationLog).filter(models.NotificationLog.request_id == request_id).order_by(models.NotificationLog.sent_at.desc()).all()
    return {"logs": logs}

# Completion hook adds reward and donation history
@app.post("/hospital/complete", response_model=schemas.BloodRequestOut)
def hospital_complete(payload: schemas.RequestStatusUpdate, db: Session = Depends(get_db), current_user: models.User = Depends(role_required(["HospitalAdmin"]))):
    br = db.query(models.BloodRequest).filter(models.BloodRequest.id == payload.request_id).first()
    if not br:
        raise HTTPException(status_code=404, detail="Request not found")
    br.status = "COMPLETED"
    db.add(br)
    # reward donor
    if br.donor_id:
        donor = db.query(models.User).filter(models.User.id == br.donor_id).first()
        if donor:
            donor.points = donor.points + max(10, (br.units or 1) * 50)
            db.add(donor)
            hist = models.DonationHistory(donor_id=donor.id, hospital_id=current_user.id, request_id=br.id, units=br.units, note="Auto reward", created_at=datetime.utcnow().isoformat())
            db.add(hist)
    db.commit(); db.refresh(br)
    return br

# Centre Inventory
@app.post("/centre/stock", response_model=dict)
def centre_update_stock(item: dict, db: Session = Depends(get_db), current_user: models.User = Depends(role_required(["CentreAdmin"]))):
    # legacy helper still used by older frontends
    bg = item.get("blood_group"); units = int(item.get("units", 0))
    if not bg:
        raise HTTPException(status_code=400, detail="blood_group required")
    stock = db.query(models.BloodStock).filter(models.BloodStock.blood_group==bg, models.BloodStock.centre_id==current_user.id).first()
    if not stock:
        stock = models.BloodStock(blood_group=bg, units_available=max(0, units), centre_id=current_user.id)
    else:
        stock.units_available = max(0, stock.units_available + units)
    db.add(stock); db.commit(); db.refresh(stock)
    return {"ok": True, "stock_id": stock.id, "units_available": stock.units_available}

# new centre endpoints
@app.get("/centre/blood-stock", response_model=schemas.CentreStockResponse)
def centre_blood_stock(db: Session = Depends(get_db), current_user: models.User = Depends(role_required(["CentreAdmin"]))):
    rows = db.query(models.BloodStock).filter(models.BloodStock.centre_id == current_user.id).all()
    return {"stock": rows}

@app.post("/centre/donate-blood", response_model=schemas.CentreStockItem)
def centre_donate_blood(payload: schemas.CentreStockUpdate, db: Session = Depends(get_db), current_user: models.User = Depends(role_required(["CentreAdmin"]))):
    stock = db.query(models.BloodStock).filter(models.BloodStock.blood_group == payload.blood_group, models.BloodStock.centre_id == current_user.id).first()
    if not stock:
        stock = models.BloodStock(
            blood_group=payload.blood_group,
            units_available=max(0, payload.units),
            expiry_date=payload.expiry_date,
            location=payload.location,
            centre_id=current_user.id
        )
    else:
        stock.units_available = max(0, stock.units_available + payload.units)
        if payload.expiry_date:
            stock.expiry_date = payload.expiry_date
        if payload.location:
            stock.location = payload.location
    db.add(stock); db.commit(); db.refresh(stock)
    return stock

@app.post("/hospital/request-centre", response_model=schemas.HospitalRequestOut)
def hospital_request_centre(payload: schemas.HospitalRequestCreate, db: Session = Depends(get_db), current_user: models.User = Depends(role_required(["HospitalAdmin"]))):
    hr = models.HospitalRequest(
        blood_group=payload.blood_group,
        units_needed=payload.units_needed,
        hospital_id=current_user.id,
        status="PENDING",
        created_at=datetime.utcnow().isoformat()
    )
    db.add(hr); db.commit(); db.refresh(hr)
    return hr

@app.get("/hospital/centre-requests", response_model=schemas.HospitalRequestsResponse)
def hospital_view_centre_requests(db: Session = Depends(get_db), current_user: models.User = Depends(role_required(["HospitalAdmin"]))):
    reqs = db.query(models.HospitalRequest).filter(models.HospitalRequest.hospital_id == current_user.id).all()
    return {"requests": reqs}

@app.get("/centre/requests", response_model=schemas.HospitalRequestsResponse)
def centre_view_requests(db: Session = Depends(get_db), current_user: models.User = Depends(role_required(["CentreAdmin"]))):
    reqs = db.query(models.HospitalRequest).all()
    return {"requests": reqs}

@app.post("/centre/accept-request", response_model=schemas.HospitalRequestOut)
def centre_accept_request(payload: dict, db: Session = Depends(get_db), current_user: models.User = Depends(role_required(["CentreAdmin"]))):
    request_id = payload.get("request_id")
    if request_id is None:
        raise HTTPException(status_code=400, detail="request_id required")
    hr = db.query(models.HospitalRequest).filter(models.HospitalRequest.id == request_id).first()
    if not hr:
        raise HTTPException(status_code=404, detail="Hospital request not found")
    if hr.status != "PENDING":
        raise HTTPException(status_code=400, detail="Request already processed")
    stock = db.query(models.BloodStock).filter(models.BloodStock.blood_group == hr.blood_group, models.BloodStock.centre_id == current_user.id).first()
    if not stock or stock.units_available < hr.units_needed:
        raise HTTPException(status_code=400, detail="Insufficient stock to fulfill request")
    stock.units_available -= hr.units_needed
    hr.status = "ACCEPTED"
    db.add(stock); db.add(hr)
    db.commit(); db.refresh(hr)
    # websocket notification to hospital user
    try:
        asyncio.create_task(manager.send_to_user(hr.hospital_id, {"type": "centre_response", "request_id": hr.id, "status": hr.status}))
    except Exception:
        pass
    return hr

@app.get("/centre/redistribution-suggestions", response_model=schemas.RedistributionResponse)
def centre_redistribution_suggestions(db: Session = Depends(get_db), current_user: models.User = Depends(role_required(["CentreAdmin"]))):
    from datetime import timedelta
    now = datetime.utcnow()
    cutoff = now + timedelta(days=7)
    items = db.query(models.BloodStock).filter(models.BloodStock.centre_id == current_user.id).all()
    suggestions = []
    for item in items:
        if item.expiry_date:
            try:
                ed = datetime.fromisoformat(item.expiry_date)
                if ed <= cutoff:
                    suggestions.append(item)
            except Exception:
                pass
    # sort by expiry (earliest first)
    suggestions.sort(key=lambda x: x.expiry_date or "")
    out = []
    for it in suggestions:
        out.append({
            "blood_group": it.blood_group,
            "units_available": it.units_available,
            "expiry_date": it.expiry_date,
            "location": it.location
        })
    return {"suggestions": out}

# Donor profile
@app.post("/donor/profile_update", response_model=schemas.UserOut)
def donor_profile_update(payload: schemas.ProfileUpdate, db: Session = Depends(get_db), current_user: models.User = Depends(role_required(["Donor"]))):
    if payload.name is not None: current_user.name = payload.name
    if payload.phone is not None: current_user.phone = payload.phone
    if payload.blood_group is not None: current_user.blood_group = payload.blood_group
    if payload.location is not None: current_user.location = payload.location
    db.add(current_user); db.commit(); db.refresh(current_user)
    return current_user

@app.put("/profile", response_model=schemas.UserOut)
def profile_put(payload: schemas.ProfileUpdate, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    # this endpoint replaces /donor/profile and is open to all authenticated users

    try:
        if payload.name is not None:
            current_user.name = payload.name
        if getattr(payload, 'phone', None) is not None:
            current_user.phone = payload.phone
        if getattr(payload, 'phone_number', None) is not None:
            current_user.phone_number = payload.phone_number
        # only donors have blood_group field
        if current_user.role == "Donor" and payload.blood_group is not None:
            current_user.blood_group = payload.blood_group
        if payload.location is not None:
            current_user.location = payload.location
        if getattr(payload, 'age', None) is not None:
            current_user.age = payload.age
        if getattr(payload, 'health_issues', None) is not None:
            current_user.health_issues = payload.health_issues
        if getattr(payload, 'weight', None) is not None:
            current_user.weight = payload.weight
        db.add(current_user)
        db.commit()
        db.refresh(current_user)
        return current_user
    except Exception as e:
        db.rollback()
        print("Profile update error:", repr(e))
        raise HTTPException(status_code=500, detail="Profile update failed")

@app.get("/donor/history", response_model=schemas.DonationHistoryResponse)
def donor_history(db: Session = Depends(get_db), current_user: models.User = Depends(role_required(["Donor"]))):
    rows = db.query(models.DonationHistory).filter(models.DonationHistory.donor_id == current_user.id).all()
    items = []
    for r in rows:
        hosp = db.query(models.User).filter(models.User.id == r.hospital_id).first()
        items.append({
            "id": r.id,
            "hospital_name": hosp.name if hosp else "Hospital",
            "blood_group": current_user.blood_group,
            "units": r.units,
            "created_at": r.created_at
        })
    return {"items": items}

# Hospital view donors
@app.get("/hospital/donors", response_model=dict)
def hospital_donors(db: Session = Depends(get_db), current_user: models.User = Depends(role_required(["HospitalAdmin"]))):
    donors = db.query(models.User).filter(models.User.role == "Donor").all()
    data = [{"id": u.id, "name": u.name, "blood_group": u.blood_group, "available": bool(u.availability_status)} for u in donors]
    return {"donors": data}
