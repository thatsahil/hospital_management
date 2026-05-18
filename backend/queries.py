from database import (
    users_coll, doctors_coll, patients_coll,
    appointments_coll, appointment_requests_coll,
    prescriptions_coll, medicines_coll, reports_coll
)
from bson.objectid import ObjectId
from datetime import datetime
import bcrypt


# ─── Helpers ────────────────────────────────────────────────────────────────

def serialize(doc):
    """Convert MongoDB document to JSON-serialisable dict."""
    if doc is None:
        return None
    doc["_id"] = str(doc["_id"])
    doc["id"]  = doc["_id"]
    return doc

def serialize_list(cursor):
    return [serialize(d) for d in cursor]


# ─── Users / Auth ────────────────────────────────────────────────────────────

async def create_user(data: dict):
    res = await users_coll.insert_one(data)
    return serialize(await users_coll.find_one({"_id": res.inserted_id}))

async def get_user_by_email(email: str):
    return serialize(await users_coll.find_one({"email": email}))

async def get_user_by_id(uid: str):
    return serialize(await users_coll.find_one({"_id": ObjectId(uid)}))

async def update_user(uid: str, data: dict):
    await users_coll.update_one({"_id": ObjectId(uid)}, {"$set": data})
    return serialize(await users_coll.find_one({"_id": ObjectId(uid)}))


# ─── Doctors ─────────────────────────────────────────────────────────────────

async def create_doctor(data: dict):
    data["created_at"] = datetime.utcnow().isoformat()
    res = await doctors_coll.insert_one(data)
    return serialize(await doctors_coll.find_one({"_id": res.inserted_id}))

async def get_all_doctors(search: str = ""):
    query = {}
    if search:
        query = {"$or": [
            {"name": {"$regex": search, "$options": "i"}},
            {"specialization": {"$regex": search, "$options": "i"}},
            {"department": {"$regex": search, "$options": "i"}}
        ]}
    docs = await doctors_coll.find(query).to_list(length=500)
    return serialize_list(docs)

async def get_doctor_by_id(did: str):
    return serialize(await doctors_coll.find_one({"_id": ObjectId(did)}))

async def get_doctor_by_user_id(uid: str):
    return serialize(await doctors_coll.find_one({"user_id": uid}))

async def update_doctor(did: str, data: dict):
    data["updated_at"] = datetime.utcnow().isoformat()
    await doctors_coll.update_one({"_id": ObjectId(did)}, {"$set": data})
    return serialize(await doctors_coll.find_one({"_id": ObjectId(did)}))

async def delete_doctor(did: str):
    res = await doctors_coll.delete_one({"_id": ObjectId(did)})
    return res.deleted_count > 0


# ─── Patients ─────────────────────────────────────────────────────────────────

async def create_patient(data: dict):
    data["created_at"] = datetime.utcnow().isoformat()
    res = await patients_coll.insert_one(data)
    return serialize(await patients_coll.find_one({"_id": res.inserted_id}))

async def get_all_patients(search: str = ""):
    query = {}
    if search:
        query = {"$or": [
            {"name": {"$regex": search, "$options": "i"}},
            {"blood_group": {"$regex": search, "$options": "i"}},
            {"contact": {"$regex": search, "$options": "i"}}
        ]}
    docs = await patients_coll.find(query).to_list(length=1000)
    return serialize_list(docs)

async def get_patient_by_id(pid: str):
    return serialize(await patients_coll.find_one({"_id": ObjectId(pid)}))

async def get_patient_by_user_id(uid: str):
    return serialize(await patients_coll.find_one({"user_id": uid}))

async def update_patient(pid: str, data: dict):
    data["updated_at"] = datetime.utcnow().isoformat()
    await patients_coll.update_one({"_id": ObjectId(pid)}, {"$set": data})
    return serialize(await patients_coll.find_one({"_id": ObjectId(pid)}))

async def delete_patient(pid: str):
    res = await patients_coll.delete_one({"_id": ObjectId(pid)})
    return res.deleted_count > 0


# ─── Appointment Requests ─────────────────────────────────────────────────────

async def create_appointment_request(data: dict):
    data["status"]     = "pending"
    data["created_at"] = datetime.utcnow().isoformat()
    res = await appointment_requests_coll.insert_one(data)
    return serialize(await appointment_requests_coll.find_one({"_id": res.inserted_id}))

async def get_all_appointment_requests(status: str = ""):
    query = {"status": status} if status else {}
    docs  = await appointment_requests_coll.find(query).sort("created_at", -1).to_list(length=500)
    return serialize_list(docs)

async def get_requests_by_patient(patient_id: str):
    docs = await appointment_requests_coll.find({"patient_id": patient_id}).sort("created_at", -1).to_list(length=200)
    return serialize_list(docs)

async def update_appointment_request(rid: str, data: dict):
    data["updated_at"] = datetime.utcnow().isoformat()
    await appointment_requests_coll.update_one({"_id": ObjectId(rid)}, {"$set": data})
    return serialize(await appointment_requests_coll.find_one({"_id": ObjectId(rid)}))


# ─── Appointments ─────────────────────────────────────────────────────────────

async def create_appointment(data: dict):
    data["status"]     = data.get("status", "scheduled")
    data["created_at"] = datetime.utcnow().isoformat()
    res = await appointments_coll.insert_one(data)
    return serialize(await appointments_coll.find_one({"_id": res.inserted_id}))

async def get_all_appointments():
    docs = await appointments_coll.find().sort("date", -1).to_list(length=1000)
    return serialize_list(docs)

async def get_appointments_by_doctor(doctor_id: str):
    docs = await appointments_coll.find({"doctor_id": doctor_id}).sort("date", 1).to_list(length=500)
    return serialize_list(docs)

async def get_appointments_by_patient(patient_id: str):
    docs = await appointments_coll.find({"patient_id": patient_id}).sort("date", -1).to_list(length=500)
    return serialize_list(docs)

async def get_todays_appointments(doctor_id: str = None):
    today = datetime.utcnow().strftime("%Y-%m-%d")
    query = {"date": {"$regex": f"^{today}"}}
    if doctor_id:
        query["doctor_id"] = doctor_id
    docs = await appointments_coll.find(query).to_list(length=200)
    return serialize_list(docs)

async def update_appointment(aid: str, data: dict):
    data["updated_at"] = datetime.utcnow().isoformat()
    await appointments_coll.update_one({"_id": ObjectId(aid)}, {"$set": data})
    return serialize(await appointments_coll.find_one({"_id": ObjectId(aid)}))

async def delete_appointment(aid: str):
    res = await appointments_coll.delete_one({"_id": ObjectId(aid)})
    return res.deleted_count > 0


# ─── Prescriptions ────────────────────────────────────────────────────────────

async def create_prescription(data: dict):
    data["created_at"] = datetime.utcnow().isoformat()
    res = await prescriptions_coll.insert_one(data)
    return serialize(await prescriptions_coll.find_one({"_id": res.inserted_id}))

async def get_all_prescriptions():
    docs = await prescriptions_coll.find().sort("created_at", -1).to_list(length=1000)
    return serialize_list(docs)

async def get_prescriptions_by_patient(patient_id: str):
    docs = await prescriptions_coll.find({"patient_id": patient_id}).sort("created_at", -1).to_list(length=300)
    return serialize_list(docs)

async def get_prescriptions_by_doctor(doctor_id: str):
    docs = await prescriptions_coll.find({"doctor_id": doctor_id}).sort("created_at", -1).to_list(length=300)
    return serialize_list(docs)

async def get_prescription_by_id(pid: str):
    return serialize(await prescriptions_coll.find_one({"_id": ObjectId(pid)}))


# ─── Medicines / Pharmacy ─────────────────────────────────────────────────────

async def create_medicine(data: dict):
    data["created_at"] = datetime.utcnow().isoformat()
    res = await medicines_coll.insert_one(data)
    return serialize(await medicines_coll.find_one({"_id": res.inserted_id}))

async def get_all_medicines(search: str = ""):
    query = {}
    if search:
        query = {"$or": [
            {"name": {"$regex": search, "$options": "i"}},
            {"category": {"$regex": search, "$options": "i"}},
            {"supplier": {"$regex": search, "$options": "i"}}
        ]}
    docs = await medicines_coll.find(query).to_list(length=1000)
    return serialize_list(docs)

async def get_medicine_by_id(mid: str):
    return serialize(await medicines_coll.find_one({"_id": ObjectId(mid)}))

async def update_medicine(mid: str, data: dict):
    data["updated_at"] = datetime.utcnow().isoformat()
    await medicines_coll.update_one({"_id": ObjectId(mid)}, {"$set": data})
    return serialize(await medicines_coll.find_one({"_id": ObjectId(mid)}))

async def delete_medicine(mid: str):
    res = await medicines_coll.delete_one({"_id": ObjectId(mid)})
    return res.deleted_count > 0

async def get_low_stock_medicines():
    """Return medicines where quantity <= min_threshold."""
    pipeline = [
        {"$addFields": {"threshold": {"$ifNull": ["$min_threshold", 10]}}},
        {"$match": {"$expr": {"$lte": ["$quantity", "$threshold"]}}}
    ]
    docs = await medicines_coll.aggregate(pipeline).to_list(length=200)
    return serialize_list(docs)

async def get_expiring_medicines(days: int = 30):
    from datetime import timedelta
    cutoff = (datetime.utcnow() + timedelta(days=days)).strftime("%Y-%m-%d")
    docs = await medicines_coll.find({"expiry_date": {"$lte": cutoff}}).to_list(length=200)
    return serialize_list(docs)


# ─── Reports ──────────────────────────────────────────────────────────────────

async def create_report(data: dict):
    data["created_at"] = datetime.utcnow().isoformat()
    res = await reports_coll.insert_one(data)
    return serialize(await reports_coll.find_one({"_id": res.inserted_id}))

async def get_reports_by_patient(patient_id: str):
    docs = await reports_coll.find({"patient_id": patient_id}).sort("created_at", -1).to_list(length=300)
    return serialize_list(docs)

async def get_all_reports():
    docs = await reports_coll.find().sort("created_at", -1).to_list(length=1000)
    return serialize_list(docs)

async def delete_report(rid: str):
    res = await reports_coll.delete_one({"_id": ObjectId(rid)})
    return res.deleted_count > 0


# ─── Analytics / Aggregations ────────────────────────────────────────────────

async def get_dashboard_stats():
    today = datetime.utcnow().strftime("%Y-%m-%d")
    patients_count  = await patients_coll.count_documents({})
    doctors_count   = await doctors_coll.count_documents({})
    appts_today     = await appointments_coll.count_documents({"date": {"$regex": f"^{today}"}})
    pending_reqs    = await appointment_requests_coll.count_documents({"status": "pending"})
    low_stock       = await medicines_coll.count_documents({"$expr": {"$lte": ["$quantity", {"$ifNull": ["$min_threshold", 10]}]}})
    total_medicines = await medicines_coll.count_documents({})
    total_reports   = await reports_coll.count_documents({})

    # Monthly appointments aggregation
    monthly_pipeline = [
        {"$group": {
            "_id": {"$substr": ["$date", 0, 7]},
            "count": {"$sum": 1}
        }},
        {"$sort": {"_id": 1}},
        {"$limit": 6}
    ]
    monthly_data = await appointments_coll.aggregate(monthly_pipeline).to_list(length=12)

    return {
        "total_patients":    patients_count,
        "total_doctors":     doctors_count,
        "appointments_today": appts_today,
        "pending_requests":  pending_reqs,
        "low_stock_count":   low_stock,
        "total_medicines":   total_medicines,
        "total_reports":     total_reports,
        "monthly_appointments": [{"month": d["_id"], "count": d["count"]} for d in monthly_data]
    }

async def get_doctor_workload():
    pipeline = [
        {"$group": {"_id": "$doctor_id", "total": {"$sum": 1}}},
        {"$lookup": {
            "from": "doctors",
            "let": {"did": "$_id"},
            "pipeline": [{"$match": {"$expr": {"$eq": [{"$toString": "$_id"}, "$$did"]}}}],
            "as": "doctor"
        }},
        {"$unwind": {"path": "$doctor", "preserveNullAndEmptyArrays": True}},
        {"$project": {"doctor_name": "$doctor.name", "total": 1}},
        {"$sort": {"total": -1}}
    ]
    return await appointments_coll.aggregate(pipeline).to_list(length=20)

async def get_most_prescribed_medicines():
    pipeline = [
        {"$unwind": "$medicines"},
        {"$group": {"_id": "$medicines.name", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 10}
    ]
    return await prescriptions_coll.aggregate(pipeline).to_list(length=10)


# ─── Indexes ─────────────────────────────────────────────────────────────────

async def create_indexes():
    await users_coll.create_index("email", unique=True)
    await doctors_coll.create_index("specialization")
    await doctors_coll.create_index("department")
    await patients_coll.create_index("name")
    await patients_coll.create_index("user_id")
    await appointments_coll.create_index("date")
    await appointments_coll.create_index("doctor_id")
    await appointments_coll.create_index("patient_id")
    await appointment_requests_coll.create_index("status")
    await medicines_coll.create_index("name")
    await medicines_coll.create_index("expiry_date")
    await prescriptions_coll.create_index("patient_id")
    await prescriptions_coll.create_index("doctor_id")
    await reports_coll.create_index("patient_id")


# ─── Admin Seed ──────────────────────────────────────────────────────────────

async def init_admin():
    await create_indexes()
    admin = await get_user_by_email("admin@medisphere.com")
    if not admin:
        pw_hash = bcrypt.hashpw(b"admin123", bcrypt.gensalt()).decode("utf-8")
        await create_user({
            "email":         "admin@medisphere.com",
            "password_hash": pw_hash,
            "role":          "admin",
            "name":          "System Administrator",
            "created_at":    datetime.utcnow().isoformat()
        })
        print("[MediSphere] Admin account seeded.")
