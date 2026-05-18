from fastapi import FastAPI, Depends, HTTPException, status, UploadFile, File, Form
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from typing import Optional, List
import bcrypt
import jwt
from datetime import datetime, timedelta
import os, shutil, uuid
import queries
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="MediSphere AI", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

SECRET_KEY = os.getenv("JWT_SECRET", "medisphere_super_secret_jwt_key_2026")
ALGORITHM  = os.getenv("JWT_ALGORITHM", "HS256")
EXPIRE_H   = int(os.getenv("JWT_EXPIRE_HOURS", 12))

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

security = HTTPBearer(auto_error=False)

# ── Serve static frontend ─────────────────────────────────────────────────────
FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend")

@app.on_event("startup")
async def startup_event():
    await queries.init_admin()

# ── JWT Helpers ───────────────────────────────────────────────────────────────

def create_token(payload: dict) -> str:
    payload["exp"] = datetime.utcnow() + timedelta(hours=EXPIRE_H)
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def decode_token(token: str) -> dict:
    return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])

async def get_current_user(creds: HTTPAuthorizationCredentials = Depends(security)):
    if not creds:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        payload = decode_token(creds.credentials)
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")

def require_role(*roles):
    async def checker(user=Depends(get_current_user)):
        if user.get("role") not in roles:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return user
    return checker


# ── Pydantic Models ───────────────────────────────────────────────────────────

class UserLogin(BaseModel):
    email: str
    password: str
    role: str

class PatientRegister(BaseModel):
    email: str
    password: str
    name: str

class DoctorCreate(BaseModel):
    name: str
    email: str
    specialization: str
    qualification: str
    department: str
    experience: int
    available_timings: str
    contact: str
    password: Optional[str] = "doctor@123"

class DoctorUpdate(BaseModel):
    name: Optional[str] = None
    specialization: Optional[str] = None
    qualification: Optional[str] = None
    department: Optional[str] = None
    experience: Optional[int] = None
    available_timings: Optional[str] = None
    contact: Optional[str] = None

class PatientCreate(BaseModel):
    name: str
    email: Optional[str] = None
    dob: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    blood_group: Optional[str] = None
    contact: Optional[str] = None
    address: Optional[str] = None
    emergency_contact: Optional[str] = None
    medical_history: Optional[str] = None

class PatientUpdate(BaseModel):
    name: Optional[str] = None
    dob: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    blood_group: Optional[str] = None
    contact: Optional[str] = None
    address: Optional[str] = None
    emergency_contact: Optional[str] = None
    medical_history: Optional[str] = None

class AppointmentRequestCreate(BaseModel):
    department: str
    symptoms: str
    preferred_date: str
    notes: Optional[str] = ""

class AppointmentApprove(BaseModel):
    doctor_id: str
    date: str
    time: str

class AppointmentUpdate(BaseModel):
    status: Optional[str] = None
    notes: Optional[str] = None

class MedicineCreate(BaseModel):
    name: str
    category: str
    quantity: int
    expiry_date: str
    supplier: str
    price: float
    min_threshold: Optional[int] = 10

class MedicineUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    quantity: Optional[int] = None
    expiry_date: Optional[str] = None
    supplier: Optional[str] = None
    price: Optional[float] = None
    min_threshold: Optional[int] = None

class PrescriptionCreate(BaseModel):
    patient_id: str
    appointment_id: Optional[str] = None
    symptoms: str
    diagnosis: str
    medicines: List[dict]
    notes: Optional[str] = ""

class PrescriptionMedicine(BaseModel):
    name: str
    dosage: str
    duration: str
    frequency: str


# ── AUTH ──────────────────────────────────────────────────────────────────────

@app.post("/api/auth/register")
async def register_patient(user: PatientRegister):
    existing = await queries.get_user_by_email(user.email)
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    pw_hash = bcrypt.hashpw(user.password.encode(), bcrypt.gensalt()).decode()
    new_user = await queries.create_user({
        "email": user.email, "password_hash": pw_hash,
        "role": "patient", "name": user.name
    })
    # Create patient profile
    await queries.create_patient({
        "user_id": new_user["id"], "name": user.name, "email": user.email
    })
    return {"message": "Registration successful"}

class PasswordResetReq(BaseModel):
    new_password: str


@app.post("/api/auth/login")
async def login(user: UserLogin):
    db_user = await queries.get_user_by_email(user.email)
    if not db_user:
        raise HTTPException(status_code=400, detail="Invalid credentials")
    if not bcrypt.checkpw(user.password.encode(), db_user["password_hash"].encode()):
        raise HTTPException(status_code=400, detail="Invalid credentials")
    if db_user["role"] != user.role:
        raise HTTPException(status_code=403, detail="Role mismatch. Check selected role.")
    
    if db_user.get("is_active", True) is False:
        raise HTTPException(status_code=403, detail="Your account has been disabled. Please contact the administrator.")

    token = create_token({"sub": db_user["id"], "role": db_user["role"], "name": db_user.get("name","")})
    
    if db_user.get("requires_password_reset", False):
        return {
            "requires_password_reset": True,
            "token": token,
            "email": db_user["email"]
        }

    return {
        "token": token,
        "role":  db_user["role"],
        "userId": db_user["id"],
        "name":   db_user.get("name", "User")
    }

@app.post("/api/auth/reset-password")
async def first_login_reset(data: PasswordResetReq, user=Depends(get_current_user)):
    db_user = await queries.get_user_by_id(user["sub"])
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    pw_hash = bcrypt.hashpw(data.new_password.encode(), bcrypt.gensalt()).decode()
    await queries.update_user(user["sub"], {
        "password_hash": pw_hash,
        "requires_password_reset": False
    })
    
    new_token = create_token({"sub": db_user["id"], "role": db_user["role"], "name": db_user.get("name","")})
    return {
        "message": "Password updated successfully",
        "token": new_token,
        "role": db_user["role"],
        "userId": db_user["id"],
        "name": db_user.get("name", "User")
    }

@app.get("/api/auth/me")
async def me(user=Depends(get_current_user)):
    db_user = await queries.get_user_by_id(user["sub"])
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    db_user.pop("password_hash", None)
    return db_user


# ── ADMIN: Stats ──────────────────────────────────────────────────────────────

@app.get("/api/admin/stats")
async def admin_stats(user=Depends(require_role("admin"))):
    return await queries.get_dashboard_stats()

@app.get("/api/admin/analytics/workload")
async def doctor_workload(user=Depends(require_role("admin"))):
    return await queries.get_doctor_workload()

@app.get("/api/admin/analytics/medicines")
async def top_medicines(user=Depends(require_role("admin"))):
    return await queries.get_most_prescribed_medicines()


# ── ADMIN: Doctors ────────────────────────────────────────────────────────────

@app.get("/api/doctors")
async def list_doctors(search: str = "", user=Depends(get_current_user)):
    return await queries.get_all_doctors(search)

@app.get("/api/doctors/{did}")
async def get_doctor(did: str, user=Depends(get_current_user)):
    doc = await queries.get_doctor_by_id(did)
    if not doc:
        raise HTTPException(status_code=404, detail="Doctor not found")
    return doc

@app.post("/api/doctors")
async def add_doctor(data: DoctorCreate, user=Depends(require_role("admin"))):
    existing = await queries.get_user_by_email(data.email)
    if existing:
        raise HTTPException(status_code=400, detail="Email already exists")
    
    import random
    temp_pwd = f"Doc@{random.randint(10000, 99999)}"
    pw_hash = bcrypt.hashpw(temp_pwd.encode(), bcrypt.gensalt()).decode()
    
    new_user = await queries.create_user({
        "email": data.email, "password_hash": pw_hash,
        "role": "doctor", "name": data.name,
        "requires_password_reset": True,
        "is_active": True
    })
    doctor = await queries.create_doctor({
        "user_id": new_user["id"],
        "name": data.name, "email": data.email,
        "specialization": data.specialization,
        "qualification": data.qualification,
        "department": data.department,
        "experience": data.experience,
        "available_timings": data.available_timings,
        "contact": data.contact,
    })
    doctor["temp_password"] = temp_pwd
    return doctor

@app.put("/api/doctors/{did}/reset-password")
async def admin_reset_doc_password(did: str, user=Depends(require_role("admin"))):
    doc = await queries.get_doctor_by_id(did)
    if not doc:
        raise HTTPException(status_code=404, detail="Doctor not found")
    
    import random
    temp_pwd = f"Doc@{random.randint(10000, 99999)}"
    pw_hash = bcrypt.hashpw(temp_pwd.encode(), bcrypt.gensalt()).decode()
    
    await queries.update_user(doc["user_id"], {
        "password_hash": pw_hash,
        "requires_password_reset": True
    })
    return {"message": "Password reset successfully", "temp_password": temp_pwd}

@app.put("/api/doctors/{did}/toggle-status")
async def admin_toggle_doc_status(did: str, user=Depends(require_role("admin"))):
    doc = await queries.get_doctor_by_id(did)
    if not doc:
        raise HTTPException(status_code=404, detail="Doctor not found")
    
    db_user = await queries.get_user_by_id(doc["user_id"])
    if not db_user:
        raise HTTPException(status_code=404, detail="Linked user account not found")
        
    new_status = not db_user.get("is_active", True)
    await queries.update_user(doc["user_id"], {"is_active": new_status})
    return {"message": "Status updated", "is_active": new_status}

@app.put("/api/doctors/{did}")
async def edit_doctor(did: str, data: DoctorUpdate, user=Depends(require_role("admin"))):
    payload = {k: v for k, v in data.dict().items() if v is not None}
    return await queries.update_doctor(did, payload)

@app.delete("/api/doctors/{did}")
async def remove_doctor(did: str, user=Depends(require_role("admin"))):
    ok = await queries.delete_doctor(did)
    if not ok:
        raise HTTPException(status_code=404, detail="Doctor not found")
    return {"message": "Doctor deleted"}


# ── ADMIN: Patients ───────────────────────────────────────────────────────────

@app.get("/api/patients")
async def list_patients(search: str = "", user=Depends(require_role("admin", "doctor"))):
    return await queries.get_all_patients(search)

@app.get("/api/patients/me")
async def my_patient_profile(user=Depends(require_role("patient"))):
    p = await queries.get_patient_by_user_id(user["sub"])
    if not p:
        raise HTTPException(status_code=404, detail="Profile not found")
    return p

@app.get("/api/patients/{pid}")
async def get_patient(pid: str, user=Depends(get_current_user)):
    p = await queries.get_patient_by_id(pid)
    if not p:
        raise HTTPException(status_code=404, detail="Patient not found")
    return p

@app.post("/api/patients")
async def add_patient(data: PatientCreate, user=Depends(require_role("admin"))):
    return await queries.create_patient(data.dict())

@app.put("/api/patients/{pid}")
async def edit_patient(pid: str, data: PatientUpdate, user=Depends(require_role("admin", "patient"))):
    payload = {k: v for k, v in data.dict().items() if v is not None}
    return await queries.update_patient(pid, payload)

@app.delete("/api/patients/{pid}")
async def remove_patient(pid: str, user=Depends(require_role("admin"))):
    ok = await queries.delete_patient(pid)
    if not ok:
        raise HTTPException(status_code=404, detail="Patient not found")
    return {"message": "Patient deleted"}


# ── Appointment Requests ──────────────────────────────────────────────────────

@app.post("/api/appointment-requests")
async def request_appointment(data: AppointmentRequestCreate, user=Depends(require_role("patient"))):
    patient = await queries.get_patient_by_user_id(user["sub"])
    if not patient:
        raise HTTPException(status_code=404, detail="Patient profile not found")
    return await queries.create_appointment_request({
        "patient_id":     patient["id"],
        "patient_name":   patient.get("name", user["name"]),
        "department":     data.department,
        "symptoms":       data.symptoms,
        "preferred_date": data.preferred_date,
        "notes":          data.notes,
    })

@app.get("/api/appointment-requests")
async def list_requests(status: str = "", user=Depends(require_role("admin"))):
    return await queries.get_all_appointment_requests(status)

@app.get("/api/appointment-requests/my")
async def my_requests(user=Depends(require_role("patient"))):
    patient = await queries.get_patient_by_user_id(user["sub"])
    if not patient:
        return []
    return await queries.get_requests_by_patient(patient["id"])

@app.put("/api/appointment-requests/{rid}/approve")
async def approve_request(rid: str, data: AppointmentApprove, user=Depends(require_role("admin"))):
    req = await queries.update_appointment_request(rid, {"status": "approved"})
    if not req:
        raise HTTPException(status_code=404, detail="Request not found")
    doctor = await queries.get_doctor_by_id(data.doctor_id)
    appt = await queries.create_appointment({
        "request_id":   rid,
        "patient_id":   req["patient_id"],
        "patient_name": req.get("patient_name", ""),
        "doctor_id":    data.doctor_id,
        "doctor_name":  doctor["name"] if doctor else "",
        "department":   req.get("department", ""),
        "symptoms":     req.get("symptoms", ""),
        "date":         data.date,
        "time":         data.time,
        "status":       "scheduled"
    })
    return appt

@app.put("/api/appointment-requests/{rid}/reject")
async def reject_request(rid: str, user=Depends(require_role("admin"))):
    appts = await queries.appointments_coll.find({"request_id": rid}).to_list(length=None)
    for a in appts:
        if a.get("status") == "completed":
            raise HTTPException(status_code=400, detail="Cannot cancel request for a completed appointment")
            
    req = await queries.update_appointment_request(rid, {"status": "rejected"})
    if not req:
        raise HTTPException(status_code=404, detail="Request not found")
    await queries.appointments_coll.update_many({"request_id": rid}, {"$set": {"status": "cancelled"}})
    return req


# ── Appointments ──────────────────────────────────────────────────────────────

@app.get("/api/appointments")
async def list_appointments(user=Depends(require_role("admin"))):
    return await queries.get_all_appointments()

@app.get("/api/appointments/today")
async def todays_appointments(user=Depends(get_current_user)):
    if user["role"] == "doctor":
        doc = await queries.get_doctor_by_user_id(user["sub"])
        did = doc["id"] if doc else None
        return await queries.get_todays_appointments(did)
    return await queries.get_todays_appointments()

@app.get("/api/appointments/my")
async def my_appointments(user=Depends(get_current_user)):
    if user["role"] == "patient":
        p = await queries.get_patient_by_user_id(user["sub"])
        return await queries.get_appointments_by_patient(p["id"]) if p else []
    if user["role"] == "doctor":
        d = await queries.get_doctor_by_user_id(user["sub"])
        return await queries.get_appointments_by_doctor(d["id"]) if d else []
    return []

@app.put("/api/appointments/{aid}")
async def update_appt(aid: str, data: AppointmentUpdate, user=Depends(get_current_user)):
    payload = {k: v for k, v in data.dict().items() if v is not None}
    return await queries.update_appointment(aid, payload)


# ── Prescriptions ─────────────────────────────────────────────────────────────

@app.post("/api/prescriptions")
async def create_prescription(data: PrescriptionCreate, user=Depends(require_role("doctor"))):
    doc = await queries.get_doctor_by_user_id(user["sub"])
    if not doc:
        raise HTTPException(status_code=404, detail="Doctor profile not found")
    patient = await queries.get_patient_by_id(data.patient_id)
    import random, string
    rx_id = "RX-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=8))
    return await queries.create_prescription({
        "prescription_id": rx_id,
        "patient_id":   data.patient_id,
        "patient_name": patient["name"] if patient else "",
        "doctor_id":    doc["id"],
        "doctor_name":  doc["name"],
        "appointment_id": data.appointment_id,
        "symptoms":     data.symptoms,
        "diagnosis":    data.diagnosis,
        "medicines":    data.medicines,
        "notes":        data.notes,
    })

@app.get("/api/prescriptions")
async def list_prescriptions(user=Depends(get_current_user)):
    if user["role"] == "admin":
        return await queries.get_all_prescriptions()
    if user["role"] == "doctor":
        doc = await queries.get_doctor_by_user_id(user["sub"])
        return await queries.get_prescriptions_by_doctor(doc["id"]) if doc else []
    if user["role"] == "patient":
        p = await queries.get_patient_by_user_id(user["sub"])
        return await queries.get_prescriptions_by_patient(p["id"]) if p else []
    return []

@app.get("/api/prescriptions/{pid}")
async def get_prescription(pid: str, user=Depends(get_current_user)):
    rx = await queries.get_prescription_by_id(pid)
    if not rx:
        raise HTTPException(status_code=404, detail="Prescription not found")
    return rx


# ── Medicines / Pharmacy ──────────────────────────────────────────────────────

@app.get("/api/medicines")
async def list_medicines(search: str = "", user=Depends(get_current_user)):
    return await queries.get_all_medicines(search)

@app.get("/api/medicines/low-stock")
async def low_stock(user=Depends(require_role("admin"))):
    return await queries.get_low_stock_medicines()

@app.get("/api/medicines/expiring")
async def expiring(days: int = 30, user=Depends(require_role("admin"))):
    return await queries.get_expiring_medicines(days)

@app.post("/api/medicines")
async def add_medicine(data: MedicineCreate, user=Depends(require_role("admin"))):
    return await queries.create_medicine(data.dict())

@app.put("/api/medicines/{mid}")
async def edit_medicine(mid: str, data: MedicineUpdate, user=Depends(require_role("admin"))):
    payload = {k: v for k, v in data.dict().items() if v is not None}
    return await queries.update_medicine(mid, payload)

@app.delete("/api/medicines/{mid}")
async def remove_medicine(mid: str, user=Depends(require_role("admin"))):
    ok = await queries.delete_medicine(mid)
    if not ok:
        raise HTTPException(status_code=404, detail="Medicine not found")
    return {"message": "Medicine deleted"}


# ── Reports / File Uploads ────────────────────────────────────────────────────

@app.post("/api/reports/upload")
async def upload_report(
    title: str = Form(...),
    report_type: str = Form(...),
    file: UploadFile = File(...),
    user=Depends(require_role("patient"))
):
    patient = await queries.get_patient_by_user_id(user["sub"])
    if not patient:
        raise HTTPException(status_code=404, detail="Patient profile not found")
    ext = os.path.splitext(file.filename)[1]
    filename = f"{uuid.uuid4()}{ext}"
    filepath = os.path.join(UPLOAD_DIR, filename)
    with open(filepath, "wb") as f:
        shutil.copyfileobj(file.file, f)
    report = await queries.create_report({
        "patient_id":   patient["id"],
        "patient_name": patient["name"],
        "title":        title,
        "report_type":  report_type,
        "filename":     filename,
        "original_name": file.filename,
        "file_size":    os.path.getsize(filepath),
    })
    return report

@app.get("/api/reports")
async def list_reports(user=Depends(get_current_user)):
    if user["role"] == "patient":
        p = await queries.get_patient_by_user_id(user["sub"])
        return await queries.get_reports_by_patient(p["id"]) if p else []
    if user["role"] in ("admin", "doctor"):
        return await queries.get_all_reports()
    return []

@app.get("/api/reports/download/{rid}")
async def download_report(rid: str, user=Depends(get_current_user)):
    report = await queries.reports_coll.find_one({"_id": __import__("bson").ObjectId(rid)})
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    filepath = os.path.join(UPLOAD_DIR, report["filename"])
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(filepath, filename=report.get("original_name", report["filename"]))

@app.delete("/api/reports/{rid}")
async def delete_report(rid: str, user=Depends(get_current_user)):
    ok = await queries.delete_report(rid)
    if not ok:
        raise HTTPException(status_code=404, detail="Report not found")
    return {"message": "Report deleted"}


# ── Serve Frontend HTML pages ─────────────────────────────────────────────────

@app.get("/")
async def serve_index():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))

@app.get("/{page_name}.html")
async def serve_html(page_name: str):
    path = os.path.join(FRONTEND_DIR, f"{page_name}.html")
    if os.path.exists(path):
        return FileResponse(path)
    raise HTTPException(status_code=404, detail="Page not found")

# Serve uploads
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
