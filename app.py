"""
IP-Based Cloud Attendance System
Main Flask Application
IoT and Cloud Computing Coursework
"""

import os
import csv
import sqlite3
from datetime import datetime, date
from functools import wraps
from io import StringIO

from flask import (
    Flask, render_template, request, redirect, url_for,
    session, flash, g, Response
)
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

from network_utils import get_client_ip, is_ip_allowed
from db import get_db, close_db, init_db

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key-in-production")
app.teardown_appcontext(close_db)

# ─────────────────────────────────────────────────────────────────────────────
# Auth decorator
# ─────────────────────────────────────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "admin_id" not in session:
            flash("Please log in to access this page.", "error")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


# ─────────────────────────────────────────────────────────────────────────────
# Validation helpers
# ─────────────────────────────────────────────────────────────────────────────

def validate_registration(form):
    errors = []
    full_name = form.get("full_name", "").strip()
    matric    = form.get("matric_number", "").strip().upper()
    dept      = form.get("department", "").strip()
    course    = form.get("course_code", "").strip().upper()
    email     = form.get("email", "").strip()

    if not full_name or len(full_name) < 2:
        errors.append("Full name must be at least 2 characters.")
    if not matric or len(matric) < 4:
        errors.append("Matric number must be at least 4 characters.")
    if not dept:
        errors.append("Department is required.")
    if not course:
        errors.append("Course code is required.")
    if email and "@" not in email:
        errors.append("Email address is not valid.")
    return errors, full_name, matric, dept, course, email


# ─────────────────────────────────────────────────────────────────────────────
# Route: Home
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    client_ip = get_client_ip(request)
    return render_template("index.html", client_ip=client_ip)


# ─────────────────────────────────────────────────────────────────────────────
# Route: Register
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/register", methods=["GET", "POST"])
def register():
    db = get_db()

    # Load available courses for the dropdown
    courses = db.execute("SELECT course_code, course_title FROM courses ORDER BY course_code").fetchall()

    if request.method == "POST":
        errors, full_name, matric, dept, course, email = validate_registration(request.form)

        # Check course exists
        valid_course = db.execute(
            "SELECT id FROM courses WHERE course_code = ?", (course,)
        ).fetchone()
        if not valid_course:
            errors.append(f"Course code '{course}' is not recognised.")

        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("register.html", courses=courses, form=request.form)

        # Check duplicate matric
        existing = db.execute(
            "SELECT id FROM students WHERE matric_number = ?", (matric,)
        ).fetchone()
        if existing:
            flash("A student with this matric number is already registered.", "error")
            return render_template("register.html", courses=courses, form=request.form)

        client_ip = get_client_ip(request)
        import uuid
        device_token = str(uuid.uuid4())

        try:
            db.execute(
                """INSERT INTO students (full_name, matric_number, department, course_code, email)
                   VALUES (?, ?, ?, ?, ?)""",
                (full_name, matric, dept, course, email)
            )
            student_id = db.execute(
                "SELECT id FROM students WHERE matric_number = ?", (matric,)
            ).fetchone()["id"]

            db.execute(
                """INSERT INTO devices (student_id, device_token, registered_ip, last_seen_ip)
                   VALUES (?, ?, ?, ?)""",
                (student_id, device_token, client_ip, client_ip)
            )
            db.commit()
            flash("Registration successful! Keep your device token safe.", "success")
            return render_template(
                "register_success.html",
                full_name=full_name,
                matric=matric,
                device_token=device_token
            )
        except Exception as e:
            db.rollback()
            flash(f"Registration failed: {str(e)}", "error")

    return render_template("register.html", courses=courses, form={})


# ─────────────────────────────────────────────────────────────────────────────
# Route: Mark Attendance
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/mark-attendance", methods=["GET", "POST"])
def mark_attendance():
    db = get_db()
    courses = db.execute("SELECT course_code, course_title FROM courses ORDER BY course_code").fetchall()
    client_ip = get_client_ip(request)

    if request.method == "POST":
        matric       = request.form.get("matric_number", "").strip().upper()
        device_token = request.form.get("device_token", "").strip()
        course_code  = request.form.get("course_code", "").strip().upper()
        now          = datetime.now()
        today        = date.today().isoformat()

        def log_attempt(status, reason):
            db.execute(
                """INSERT INTO attendance_attempts (matric_number, ip_address, status, reason)
                   VALUES (?, ?, ?, ?)""",
                (matric, client_ip, status, reason)
            )
            db.commit()

        # Step 1: Student exists?
        student = db.execute(
            "SELECT * FROM students WHERE matric_number = ?", (matric,)
        ).fetchone()
        if not student:
            log_attempt("failed", "Matric number not found")
            flash("Matric number not found. Please register first.", "error")
            return render_template("mark_attendance.html", courses=courses, client_ip=client_ip)

        # Step 2: Device token valid?
        device = db.execute(
            "SELECT * FROM devices WHERE student_id = ? AND device_token = ?",
            (student["id"], device_token)
        ).fetchone()
        if not device:
            log_attempt("failed", "Device token mismatch")
            flash("Device token not recognised. Please check your token or re-register.", "error")
            return render_template("mark_attendance.html", courses=courses, client_ip=client_ip)

        # Step 3: Course exists and get network/time config
        course = db.execute(
            "SELECT * FROM courses WHERE course_code = ?", (course_code,)
        ).fetchone()
        if not course:
            log_attempt("failed", f"Course '{course_code}' not found")
            flash("Course code not recognised.", "error")
            return render_template("mark_attendance.html", courses=courses, client_ip=client_ip)

        # Step 4: IP in allowed network?
        allowed_network = course["allowed_network"]
        if allowed_network and not is_ip_allowed(client_ip, allowed_network):
            log_attempt("failed", f"IP {client_ip} not in allowed network {allowed_network}")
            flash(
                f"Your IP address ({client_ip}) is not on the approved classroom network. "
                "Please connect to the classroom Wi-Fi.", "error"
            )
            return render_template("mark_attendance.html", courses=courses, client_ip=client_ip)

        # Step 5: Within time window?
        start_str = course["start_time"]
        end_str   = course["end_time"]
        if start_str and end_str:
            fmt = "%H:%M"
            try:
                start_t = datetime.strptime(start_str, fmt).time()
                end_t   = datetime.strptime(end_str, fmt).time()
                if not (start_t <= now.time() <= end_t):
                    log_attempt("failed", f"Outside time window {start_str}–{end_str}")
                    flash(
                        f"Attendance for {course_code} can only be marked between "
                        f"{start_str} and {end_str}.", "error"
                    )
                    return render_template("mark_attendance.html", courses=courses, client_ip=client_ip)
            except ValueError:
                pass  # malformed time config — allow attendance

        # Step 6: Already marked today?
        duplicate = db.execute(
            """SELECT id FROM attendance
               WHERE student_id = ? AND course_code = ? AND attendance_date = ?""",
            (student["id"], course_code, today)
        ).fetchone()
        if duplicate:
            log_attempt("failed", "Duplicate attendance for today")
            flash("Your attendance for today has already been recorded.", "error")
            return render_template("mark_attendance.html", courses=courses, client_ip=client_ip)

        # All checks passed — record attendance
        try:
            db.execute(
                """INSERT INTO attendance (student_id, course_code, attendance_date, time_in, ip_address, status)
                   VALUES (?, ?, ?, ?, ?, 'present')""",
                (student["id"], course_code, today, now.strftime("%H:%M:%S"), client_ip)
            )
            db.execute(
                "UPDATE devices SET last_seen_ip = ?, last_seen_at = CURRENT_TIMESTAMP WHERE id = ?",
                (client_ip, device["id"])
            )
            log_attempt("success", "Attendance marked successfully")
            flash(
                f"Attendance marked successfully for {student['full_name']} — "
                f"{course_code} on {today} at {now.strftime('%H:%M')}.", "success"
            )
        except Exception as e:
            db.rollback()
            flash(f"Could not record attendance: {str(e)}", "error")

    return render_template("mark_attendance.html", courses=courses, client_ip=client_ip)


# ─────────────────────────────────────────────────────────────────────────────
# Route: Detect IP
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/detect-ip")
def detect_ip():
    client_ip = get_client_ip(request)
    return render_template("detect_ip.html", client_ip=client_ip)


# ─────────────────────────────────────────────────────────────────────────────
# Route: Admin Login / Logout
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/login", methods=["GET", "POST"])
def login():
    if "admin_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        db = get_db()
        admin = db.execute(
            "SELECT * FROM admins WHERE username = ?", (username,)
        ).fetchone()

        if admin and check_password_hash(admin["password_hash"], password):
            session.clear()
            session["admin_id"] = admin["id"]
            session["admin_username"] = admin["username"]
            flash(f"Welcome back, {admin['username']}!", "success")
            return redirect(url_for("dashboard"))
        else:
            flash("Invalid username or password.", "error")

    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))


# ─────────────────────────────────────────────────────────────────────────────
# Route: Dashboard
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/dashboard")
@login_required
def dashboard():
    db = get_db()
    today = date.today().isoformat()

    total_students   = db.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    total_attendance = db.execute("SELECT COUNT(*) FROM attendance").fetchone()[0]
    today_attendance = db.execute(
        "SELECT COUNT(*) FROM attendance WHERE attendance_date = ?", (today,)
    ).fetchone()[0]
    total_courses    = db.execute("SELECT COUNT(*) FROM courses").fetchone()[0]

    recent = db.execute(
        """SELECT a.attendance_date, a.time_in, a.course_code, a.ip_address, a.status,
                  s.full_name, s.matric_number
           FROM attendance a
           JOIN students s ON a.student_id = s.id
           ORDER BY a.id DESC LIMIT 15"""
    ).fetchall()

    return render_template(
        "dashboard.html",
        total_students=total_students,
        total_attendance=total_attendance,
        today_attendance=today_attendance,
        total_courses=total_courses,
        recent=recent,
        today=today
    )


# ─────────────────────────────────────────────────────────────────────────────
# Route: Students
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/students")
@login_required
def students():
    db = get_db()
    search = request.args.get("q", "").strip()
    if search:
        rows = db.execute(
            """SELECT * FROM students
               WHERE full_name LIKE ? OR matric_number LIKE ?
               ORDER BY full_name""",
            (f"%{search}%", f"%{search}%")
        ).fetchall()
    else:
        rows = db.execute("SELECT * FROM students ORDER BY full_name").fetchall()

    return render_template("students.html", students=rows, search=search)


# ─────────────────────────────────────────────────────────────────────────────
# Route: Attendance Records
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/attendance")
@login_required
def attendance():
    db = get_db()
    course_filter = request.args.get("course", "").strip().upper()
    date_from     = request.args.get("date_from", "").strip()
    date_to       = request.args.get("date_to", "").strip()

    query  = """SELECT a.id, a.attendance_date, a.time_in, a.course_code, a.ip_address, a.status,
                       s.full_name, s.matric_number, s.department
                FROM attendance a
                JOIN students s ON a.student_id = s.id
                WHERE 1=1"""
    params = []

    if course_filter:
        query += " AND a.course_code = ?"
        params.append(course_filter)
    if date_from:
        query += " AND a.attendance_date >= ?"
        params.append(date_from)
    if date_to:
        query += " AND a.attendance_date <= ?"
        params.append(date_to)

    query += " ORDER BY a.attendance_date DESC, a.time_in DESC"
    rows = db.execute(query, params).fetchall()

    courses = db.execute("SELECT course_code FROM courses ORDER BY course_code").fetchall()
    return render_template(
        "attendance.html",
        records=rows,
        courses=courses,
        course_filter=course_filter,
        date_from=date_from,
        date_to=date_to
    )


# ─────────────────────────────────────────────────────────────────────────────
# Route: Export CSV
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/export-attendance")
@login_required
def export_attendance():
    db = get_db()
    course_filter = request.args.get("course", "").strip().upper()
    date_from     = request.args.get("date_from", "").strip()
    date_to       = request.args.get("date_to", "").strip()

    query  = """SELECT s.full_name, s.matric_number, s.department,
                       a.course_code, a.attendance_date, a.time_in, a.ip_address, a.status
                FROM attendance a
                JOIN students s ON a.student_id = s.id
                WHERE 1=1"""
    params = []
    if course_filter:
        query += " AND a.course_code = ?"
        params.append(course_filter)
    if date_from:
        query += " AND a.attendance_date >= ?"
        params.append(date_from)
    if date_to:
        query += " AND a.attendance_date <= ?"
        params.append(date_to)
    query += " ORDER BY a.attendance_date DESC, s.full_name"

    rows = db.execute(query, params).fetchall()

    si = StringIO()
    writer = csv.writer(si)
    writer.writerow(["Full Name", "Matric Number", "Department",
                     "Course Code", "Date", "Time In", "IP Address", "Status"])
    for row in rows:
        writer.writerow(list(row))

    filename = f"attendance_export_{date.today().isoformat()}.csv"
    return Response(
        si.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


# ─────────────────────────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    with app.app_context():
        init_db()
    app.run(host="0.0.0.0", port=5000, debug=False)
