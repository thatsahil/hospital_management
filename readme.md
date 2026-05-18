# PharmaCare - Hospital Management System

## Overview
PharmaCare is a comprehensive, modern, and beautifully designed Hospital & Pharmacy Management System built to streamline daily healthcare operations. This project was initially a course project for database management and has now been extended and refactored for an advanced database management course.

The system handles both hospital administration (patients, doctors, appointments, prescriptions) and pharmacy inventory, effectively combining clinical operations with supply chain logistics.

## Key Features
* **Patient Management:** Create, read, update, and delete patient records with ease.
* **Appointment Scheduling:** Quickly schedule and track appointments between patients and doctors.
* **Pharmacy Inventory:** Keep track of medicines, categories, stock limits, and prices.
* **Prescription Issuing:** Doctors can issue prescriptions securely to patients.
* **Gemini AI Integration:** Built-in capability to securely supply a Gemini API key for future AI-powered medical insights, intelligent querying, and frontend automation.
* **Modern UI/UX:** A clean "glassmorphism" inspired design utilizing Bootstrap 5.3 and Outfit typography to give a highly premium healthcare app feel.
* **Role-Based Access:** Secure login and registration tailored to Doctors, Pharmacists, Receptionists, and Admins.

## Technology Stack

### Frontend
* **HTML5, CSS3, JavaScript (Vanilla)**
* **Bootstrap 5.3** (Responsive grid, modals, inputs)
* **FontAwesome 6** (Iconography)
* **Google Fonts (Outfit)** (Modern Typography)

### Backend
* **Python 3.11+**
* **FastAPI** (High-performance ASGI framework)
* **Uvicorn** (Lightning-fast ASGI server)
* **PyJWT & Bcrypt** (Secure token-based authentication and password hashing)
* **Motor & PyMongo** (Asynchronous MongoDB drivers)

### Database
* **MongoDB** (NoSQL Database)
* All queries are abstracted cleanly into a `queries.py` file, satisfying advanced database management criteria.

## Project Structure
```
Hospital Management System/
│
├── backend/
│   ├── database.py       # MongoDB Connection configuration
│   ├── main.py           # FastAPI Application & Endpoints
│   ├── queries.py        # All abstracted MongoDB operations
│   ├── requirements.txt  # Python dependencies
│   └── uploads/          # Directory for uploaded files (if any)
│
├── frontend/
│   ├── index.html            # Landing Page
│   ├── login.html            # Authentication Login
│   ├── register.html         # User Registration
│   ├── dashboard.html        # Main Dashboard & Gemini Integration
│   ├── patients.html         # Patients Directory & Add Modal
│   ├── appointments.html     # Appointments Tracking & Scheduling
│   ├── pharmaceuticals.html  # Pharmacy Inventory & Management
│   ├── prescriptions.html    # Prescriptions Viewer & Issuance
│   └── images/               # Static image assets
│
└── readme.md             # Project documentation (This File)
```

## Setup & Installation

1. **Install Python Dependencies:**
   Navigate to the `backend` folder and run:
   ```bash
   pip install -r requirements.txt
   ```

2. **Database Setup:**
   Ensure you have a MongoDB instance running locally on `mongodb://localhost:27017` or supply a `.env` file inside the `backend` folder containing `MONGO_URI`.

3. **Start the Server:**
   Navigate to the `backend` folder and run:
   ```bash
   python main.py
   ```
   *The server will start on `http://127.0.0.1:8000` and automatically serve the frontend files.*

4. **Access the Application:**
   Open a web browser and go to `http://127.0.0.1:8000` to view the landing page.

## Default Dummy Credentials
To test the full flow of the system, you can use the following pre-seeded dummy accounts:

* **Admin:** `admin@medisphere.com` / `admin123`
* **Doctor:** `dr.smith@medisphere.com` / `doctor123`
* **Patient:** `john.doe@example.com` / `patient123`

## Recent Architectural Changes
- **Admin Appointment Controls:** The admin dashboard now has complete visibility over all appointment requests (pending, approved, rejected) and can cancel approved requests (provided the doctor hasn't already completed the appointment).
- **Doctor Dashboard Upgrades:** Doctors can now see their entire schedule, including future appointments, directly on their dashboard with full dates and times.
- **Patient Insight:** Patients can view the exact date and time assigned to them by the admin upon request approval.
- **Migration to Python & NoSQL:** Fully transitioned the backend from Node.js/PostgreSQL to FastAPI/MongoDB to suit advanced curriculum requirements.
- **Frontend Consolidation:** Reduced the footprint of the frontend heavily by combining singular actions (like `addDoctor.html` or `addAppointment.html`) into dynamically driven modals within their parent view components (`appointments.html`, etc.), massively reducing redundancy.
- **Dependency Upgrades:** Replaced legacy/bugged packages like `passlib` with raw `bcrypt` for secure and flawless hashing implementations.
