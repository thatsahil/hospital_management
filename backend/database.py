from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv

load_dotenv()

MONGO_DETAILS = os.getenv("MONGO_URI", "mongodb://localhost:27017")
client = AsyncIOMotorClient(MONGO_DETAILS)
database = client.medisphere

def get_db():
    return database

# Collection references
db = database
users_coll      = db["users"]
doctors_coll    = db["doctors"]
patients_coll   = db["patients"]
appointments_coll         = db["appointments"]
appointment_requests_coll = db["appointment_requests"]
prescriptions_coll        = db["prescriptions"]
medicines_coll            = db["medicines"]
reports_coll              = db["reports"]
