<<<<<<< HEAD
# 🏥 ExploreX Care — Smart Hospital Triage, Queue & Bed Management System

Welcome to **ExploreX Care**, a smart platform for managing hospitals through web-based operations, registration process, emergency triage assessment, automatic hospital bed allocation, and live queue board.

Built by a student-developer, this project uses web technologies in tandem with machine learning models and workflow engines to streamline hospital operations.

---

## ✨ Key Features

### 📥 1. Patient Registration & Emergency Priority Levels
* **Patient Details Collection Form**: Basic personal information (name, age, national ID number (Aadhaar), blood group, phone numbers, email, address, and department) entered by either patient or receptionist.
* **Vital Signs Based Priority Assignment**: Checks vital signs including **Oxygen (SpO2 %)**, **Blood Pressure (Systolic)**, and **Temperature (°C)** and assigns priority level depending on results:
  * 🚨 **HIGH / Emergency**: Oxygen < 90% or Systolic BP > 180 or Emergency Department.
  * ⚠️ **MEDIUM**: Moderate deviations of vital signs.
  * ✅ **LOW**: Stable vital signs.

---

### 🛏️ 2. Smart Bed Requirements & Automatic Allocation
Patient picks one of four bed types during registration process:
1. **None – No Bed Needed**: Patient is considered an outpatient (processed but no bed allocation required).
2. **General Ward Bed**: Automatically finds and allocates the least numbered available General Ward bed (`B031`–`B110`).
3. **Emergency Bed**: Allocates the least numbered available Emergency bed (`B001`–`B030`).
4. **Cabin Room Bed**: Allocates Cabin Room bed (`B111`–`B150`).

* **Atomic Lock**: Prevents multiple booking in case of high traffic.
* **Overflow Handling**: In case when selected bed category is full, patient is notified ("No [selected bed category] is currently available") but not allocated another bed category.
* **Bed Discharge & Transfer**: Doctors and admins can easily discharge patient and assign other bed category from their dashboards.

---

### 🕒 3. Live Patient Queue Board (`/queue`)
* **Real-Time Waiting List**: Shows patients awaiting treatment, sorted by their priority and chronological order of registration.
* **Auto-Refreshing Web Page**: Uses lightweight polling (every 5 seconds) that allows patients and their families in waiting zone see live queue numbers.

---

### 🤖 4. Machine Learning & Predictive Modeling
* **Consultation Time Predictor Model** (`RandomForestRegressor`): Predicts consultation duration in minutes using patient age, vital signs, department, priority, and symptoms.
* **No-Show Risk Assessment** (`LogisticRegression`): Determines likelihood of no-shows.

---

### 📄 5. Token Generator & Email Dispatch
* **PDF Token Download**: Generates downloadable PDF token containing patient information, doctor allocated, bed assignment details, estimated waiting time, and QR code.
* **Email Delivery Service**: Sends PDF token via Gmail SMTP (SSL Port 465 / TLS Port 587 fallback) directly to patient email.
* **Emergency Doctor Notification**: Automatically sends email notification to doctors regarding emergencies.

---

### 👨‍⚕️ 6. Doctor & Admin Management Portals
* **Doctor Dashboard (`/doctor_dashboard`)**:
  * See list of patients assigned to waiting room.
  * Call patient into consultation room.
  * Mark emergencies.
  * Mark consultation as completed to release occupied bed.
* **Admin Dashboard (`/admin/dashboard` & `/admin/beds`)**:
  * High-level overview of key performance indicators (Total Beds, Occupied, Available, Occupancy Rate).
  * Breakdown of beds and patients across General Ward, Emergency, and Cabin Room bed categories and patients waiting without beds.
  * Grid and search table of all 150 hospital beds.
* **Operations & Audit Log (`/operations`)**:
  * Real-time audit log of all bed allocations, discharges, transfers, etc.

---

## 🛠️ Technologies Stack

| Layer | Technology |
| :--- | :--- |
| **Backend Framework** | Python 3.14, Flask |
| **Database** | MySQL (using `mysql-connector-python`) |
| **Machine Learning** | scikit-learn, joblib, numpy |
| **PDF Generation** | ReportLab |
| **Emailing** | Python `smtplib`, `email.message` (Gmail SMTP SSL / TLS) |
| **Frontend** | HTML5, Custom Responsive CSS3, JavaScript (Fetch API / Auto-polling) |

---

## 📁 Project Structure

```text
Hospita_ai/
├── app.py                         # Main Flask application entry point & routes
├── database.sql                   # MySQL database schema & example data
├── requirements.txt               # Required Python packages
├── Procfile                       # Deployment configuration
├── duration_model.pkl             # Trained ML model for consultation duration
├── no_show_model.pkl              # Trained ML model for no-show risk
├── dept_encoder.pkl               # Category encoders for ML pipeline
├── priority_encoder.pkl
├── disease_encoder.pkl
├── test_operations_suite.py       # Automated unit tests (100% pass)
├── test_beds.py                   # Bed allocation unit tests
│
├── services/                      # Decoupled core services
│   └── database.py                # Database connection helper
│
├── templates/                     # HTML Templates
│   ├── index.html                 # Main landing page
│   ├── register.html              # Patient registration form with bed selection
│   ├── token.html                 # Patient registration receipt & token view
│   ├── queue.html                 # Real-time live queue board
│   ├── doctor_login.html          # Doctor authentication login
│   ├── doctor_dashboard.html      # Medical staff portal
│   └── admin/                     # Admin management views
│       ├── dashboard.html         # System KPIs & hospital stats
│       ├── beds.html              # Bed grid & occupancy table
│       └── operations.html        # Operations audit log
=======
# Learnathon
>>>>>>> cf498ae6fa6afda5c22737262af14c3d6acc1c43
