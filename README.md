# IP-Based Cloud Attendance System

An IoT-inspired attendance tracking web application that verifies student presence by checking whether their device is on the approved classroom Wi-Fi network.

Built with **Python Flask**, **SQLite**, and deployed on **Ubuntu Server** (local VM or GCP Compute Engine).

---

## Quick Start

### 1. Prerequisites

- Python 3.10 or higher
- pip and venv
- (For deployment) Ubuntu Server 22.04 LTS

### 2. Clone and Set Up

```bash
git clone https://github.com/YOUR_USERNAME/attendance_system.git
cd attendance_system

python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt
```

### 3. Configure Environment

```bash
cp .env.example .env
# Edit .env and set a strong SECRET_KEY:
python3 -c "import secrets; print(secrets.token_hex(32))"
```

### 4. Initialise the Database

```bash
python3 init_db.py
```

This creates `attendance.db` with three sample courses and a default admin account.

**Default admin credentials: `admin` / `admin123`**
> ⚠️ Change these immediately before any real deployment.

### 5. Run the Application

```bash
# Development (local only):
flask run

# Network-accessible (classroom / GCP VM):
flask run --host=0.0.0.0 --port=5000
```

Access the app at `http://localhost:5000` (local) or `http://YOUR_VM_IP:5000` (network).

---

## Project Structure

```
attendance_system/
├── app.py                  # Main Flask application and all routes
├── db.py                   # Database connection helpers and init_db()
├── network_utils.py        # IP detection and CIDR validation
├── init_db.py              # Standalone database initialisation script
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variable template
├── README.md               # This file
├── attendance.db           # SQLite database (created by init_db.py)
│
├── templates/
│   ├── base.html           # Shared layout (navbar, flash messages, footer)
│   ├── index.html          # Home page
│   ├── register.html       # Student registration form
│   ├── register_success.html  # Post-registration page with device token
│   ├── mark_attendance.html   # Attendance marking form
│   ├── detect_ip.html      # IP diagnostic page
│   ├── login.html          # Admin login form
│   ├── dashboard.html      # Admin dashboard with stats
│   ├── students.html       # Student list (admin)
│   └── attendance.html     # Attendance records with filters (admin)
│
├── static/
│   └── style.css           # Full CSS stylesheet
│
└── tests/
    ├── conftest.py             # Pytest fixtures (app, client, admin_client)
    ├── test_registration.py    # TC-01 to TC-03: Registration tests
    ├── test_login.py           # TC-04 to TC-05: Auth tests
    ├── test_attendance.py      # TC-06 to TC-09: Attendance marking tests
    ├── test_export.py          # TC-10 to TC-12: Admin route and CSV tests
    └── test_network_utils.py   # Unit tests for IP/CIDR helpers
```

---

## Application Routes

| Route | Method | Access | Description |
|-------|--------|--------|-------------|
| `/` | GET | Public | Home page |
| `/register` | GET, POST | Public | Student registration |
| `/mark-attendance` | GET, POST | Public | Mark attendance |
| `/detect-ip` | GET | Public | Show detected IP |
| `/login` | GET, POST | Public | Admin login |
| `/logout` | GET | Admin | Logout |
| `/dashboard` | GET | Admin | Summary statistics |
| `/students` | GET | Admin | Student list |
| `/attendance` | GET | Admin | Attendance records |
| `/export-attendance` | GET | Admin | Download CSV |

---

## Attendance Validation Pipeline

When a student submits the mark-attendance form, six checks are applied in order:

1. **Student exists** — matric number is in the database
2. **Device token matches** — UUID matches the registered device
3. **Course exists** — course code is valid
4. **IP in allowed network** — device IP is within the classroom CIDR range
5. **Within time window** — current time is between `start_time` and `end_time`
6. **No duplicate today** — no attendance record exists for the same student/course/date

All failures are logged to the `attendance_attempts` table for auditing.

---

## Database Schema

| Table | Purpose |
|-------|---------|
| `students` | Registered student details |
| `devices` | Device tokens linked to students |
| `courses` | Course config (CIDR range, time window) |
| `attendance` | Confirmed attendance records |
| `admins` | Admin credentials (hashed passwords) |
| `attendance_attempts` | Full audit log of all attempts |

---

## Running Tests

```bash
# Run all tests with verbose output
pytest tests/ -v

# Run a specific test file
pytest tests/test_attendance.py -v

# Run with coverage report
pytest tests/ --cov=app --cov=db --cov=network_utils --cov-report=term-missing
```

---

## Configuring the Classroom Network

Update the `allowed_network` column in the `courses` table to your classroom's CIDR range:

```python
import sqlite3
conn = sqlite3.connect('attendance.db')
conn.execute("UPDATE courses SET allowed_network = '192.168.10.0/24' WHERE course_code = 'CSC301'")
conn.commit()
```

Use `0.0.0.0/0` to allow all IPs during development and testing.

---

## Deployment (GCP / Ubuntu VM)

See the full **GCP Deployment Guide** document for step-by-step instructions including:
- VM creation and firewall configuration
- Nginx reverse proxy setup
- systemd service for auto-start
- HTTPS with self-signed certificate

Quick production run:

```bash
# Start as systemd service (after setup)
sudo systemctl start attendance
sudo systemctl enable attendance

# Tail logs
sudo journalctl -u attendance -f
```

---

## Security Notes

- Passwords are hashed with Werkzeug's PBKDF2-SHA256 (never stored in plain text)
- All SQL queries use parameterised statements (prevents SQL injection)
- Session tokens are signed with `SECRET_KEY` (set a strong value in `.env`)
- HTTPS is strongly recommended for any real deployment
- The default admin password **must** be changed before use

---

## Known Limitations

- IP-based presence detection can be bypassed if a student has valid credentials but accesses from outside the classroom
- SQLite does not support high-concurrency writes — use PostgreSQL for large cohorts
- No multi-factor verification (combine with class codes for stronger assurance)

---

## License

Coursework project — IoT and Cloud Computing module.
