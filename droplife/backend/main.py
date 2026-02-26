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
    except Exception:
        pass

app = FastAPI(title="DropLife API", version="1.0.0")

ALLOWED_ORIGINS = os.environ.get("DROPLIFE_ALLOWED_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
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
    try:
        existing = db.query(models.User).filter(models.User.email == payload.email).first()
        if existing:
            raise HTTPException(status_code=400, detail="Email already registered")
        if payload.role == "Donor" and not payload.blood_group:
            raise HTTPException(status_code=400, detail="Blood group required for donors")
        hashed = auth.get_password_hash(payload.password)
        user = models.User(
            name=payload.name,
            email=payload.email,
            phone=payload.phone,
            password_hash=hashed,
            role=payload.role,
            blood_group=payload.blood_group if payload.role=="Donor" else None,
            availability_status=0 if payload.role=="Donor" else 1,
            points=0,
            badge=""
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        token = auth.create_access_token({"sub": str(user.id)})
        return {"access_token": token, "token_type": "bearer", "user": user}
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Email already registered")
    except Exception as e:
        db.rollback()
        print("Signup error:", repr(e))
        raise HTTPException(status_code=500, detail="Signup failed")

@app.post("/login", response_model=schemas.TokenResponse)
def login(payload: schemas.LoginRequest, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == payload.email).first()
    if not user or not auth.verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    token = auth.create_access_token({"sub": str(user.id)})
    return {"access_token": token, "token_type": "bearer", "user": user}

@app.get("/user_profile", response_model=schemas.UserOut)
def user_profile(current_user: models.User = Depends(auth.get_current_user)):
    return current_user

@app.post("/create_request", response_model=schemas.CreateRequestResponse)
def create_request(payload: schemas.BloodRequestCreate, background_tasks: BackgroundTasks, db: Session = Depends(get_db), current_user: models.User = Depends(role_required(["HospitalAdmin"]))):
    # STRICT ROLE-BASED ACCESS: Only HospitalAdmin can create blood requests
    # Disaster mode boost
    d = db.query(models.DisasterState).filter(models.DisasterState.id == 1).first()
    eff_emergency = payload.emergency_level
    if d and d.active:
        eff_emergency = "Critical"
    req = models.BloodRequest(
        user_id=current_user.id,
        hospital_id=current_user.id,
        blood_group=payload.blood_group,
        units=payload.units_required,
        hospital=payload.hospital,
        location=payload.location,
        emergency_level=eff_emergency,
        status="PENDING",
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    
    # STRICT BLOOD GROUP MATCHING: Only exact match donors are notified
    # Example: If request is O+, only O+ donors receive it. A+, B+, AB+ will NOT receive it.
    donors = db.query(models.User).filter(
        models.User.role=="Donor",
        models.User.blood_group==payload.blood_group,  # EXACT EQUALITY MATCH (NOT universal donor logic)
        models.User.availability_status==1  # Only available donors
    ).all()
    ids = [u.id for u in donors]
    data = {"type":"new_request","request":{"id":req.id,"blood_group":req.blood_group,"units":req.units,"hospital":req.hospital,"location":req.location,"priority":eff_emergency,"status":req.status}}
    if ids:
        background_tasks.add_task(manager.send_to_users, ids, data)
        # persist notifications
        now = datetime.utcnow().isoformat()
        for uid in ids:
            n = models.Notification(user_id=uid, message=f"Emergency blood request: {req.blood_group} • {req.units}u at {req.hospital}", is_read=0, created_at=now)
            db.add(n)
        db.commit()
    else:
        # inform hospital: no donors
        pass
    ai = compute_priority(eff_emergency, payload.units_required)
    return {"request": req, "ai": ai, "matched_count": len(ids)}

@app.post("/emergency-request", response_model=schemas.CreateRequestResponse)
def emergency_request(payload: schemas.BloodRequestCreate, background_tasks: BackgroundTasks, db: Session = Depends(get_db), current_user: models.User = Depends(role_required(["HospitalAdmin"]))):
    # STRICT ROLE-BASED ACCESS: Only HospitalAdmin can create emergency requests
    d = db.query(models.DisasterState).filter(models.DisasterState.id == 1).first()
    eff_emergency = payload.emergency_level
    if d and d.active:
        eff_emergency = "Critical"
    req = models.BloodRequest(
        user_id=current_user.id,
        hospital_id=current_user.id,
        blood_group=payload.blood_group,
        units=payload.units_required,
        hospital=payload.hospital,
        location=payload.location,
        emergency_level=eff_emergency,
        status="PENDING",
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    
    # STRICT BLOOD GROUP MATCHING: Only exact match donors are notified
    # Example: If request is O+, only O+ donors receive it. A+, B+, AB+ will NOT receive it.
    donors = db.query(models.User).filter(
        models.User.role=="Donor",
        models.User.blood_group==payload.blood_group,  # EXACT EQUALITY MATCH (NOT universal donor logic)
        models.User.availability_status==1  # Only available donors
    ).all()
    ids = [u.id for u in donors]
    data = {"type":"new_request","request":{"id":req.id,"blood_group":req.blood_group,"units":req.units,"hospital":req.hospital,"location":req.location,"priority":eff_emergency,"status":req.status}}
    if ids:
        background_tasks.add_task(manager.send_to_users, ids, data)
        now = datetime.utcnow().isoformat()
        for uid in ids:
            db.add(models.Notification(user_id=uid, message=f"Emergency blood request: {req.blood_group} • {req.units}u at {req.hospital}", is_read=0, created_at=now))
        db.commit()
    ai = compute_priority(eff_emergency, payload.units_required)
    return {"request": req, "ai": ai, "matched_count": len(ids)}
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

@app.post("/donor/respond", response_model=schemas.BloodRequestOut)
def donor_respond(payload: schemas.DonorRespond, background_tasks: BackgroundTasks, db: Session = Depends(get_db), current_user: models.User = Depends(role_required(["Donor"]))):
    br = db.query(models.BloodRequest).filter(models.BloodRequest.id == payload.request_id).first()
    if not br:
        raise HTTPException(status_code=404, detail="Request not found")
    # prevent duplicate assignment
    if br.donor_id and br.donor_id != current_user.id:
        raise HTTPException(status_code=409, detail="Request already assigned")
    br.donor_response = payload.response
    if payload.response == "AVAILABLE":
        br.donor_id = current_user.id
        br.status = "DONOR_CONFIRMED"
    db.add(br); db.commit(); db.refresh(br)
    if br.hospital_id:
        background_tasks.add_task(manager.send_to_user, br.hospital_id, {"type":"donor_response","request_id":br.id,"donor_id":current_user.id,"response":payload.response})
        # persist hospital notification
        now = datetime.utcnow().isoformat()
        msg = f"Donor #{current_user.id} responded {payload.response} to request #{br.id}"
        db.add(models.Notification(user_id=br.hospital_id, message=msg, is_read=0, created_at=now))
        db.commit()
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
    bg = item.get("blood_group"); units = int(item.get("units", 0))
    if not bg: raise HTTPException(status_code=400, detail="blood_group required")
    stock = db.query(models.BloodStock).filter(models.BloodStock.blood_group==bg, models.BloodStock.centre_id==current_user.id).first()
    if not stock:
        stock = models.BloodStock(blood_group=bg, units_available=max(0, units), centre_id=current_user.id)
    else:
        stock.units_available = max(0, stock.units_available + units)
    db.add(stock); db.commit(); db.refresh(stock)
    return {"ok": True, "stock_id": stock.id, "units_available": stock.units_available}

# Donor profile
@app.post("/donor/profile_update", response_model=schemas.UserOut)
def donor_profile_update(payload: schemas.ProfileUpdate, db: Session = Depends(get_db), current_user: models.User = Depends(role_required(["Donor"]))):
    if payload.name is not None: current_user.name = payload.name
    if payload.phone is not None: current_user.phone = payload.phone
    if payload.blood_group is not None: current_user.blood_group = payload.blood_group
    if payload.location is not None: current_user.location = payload.location
    db.add(current_user); db.commit(); db.refresh(current_user)
    return current_user

@app.put("/donor/profile", response_model=schemas.UserOut)
def donor_profile_put(payload: schemas.ProfileUpdate, db: Session = Depends(get_db), current_user: models.User = Depends(role_required(["Donor"]))):
    try:
        if payload.name is not None:
            current_user.name = payload.name
        if payload.phone is not None:
            current_user.phone = payload.phone
        if payload.blood_group is not None:
            current_user.blood_group = payload.blood_group
        if payload.location is not None:
            current_user.location = payload.location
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
