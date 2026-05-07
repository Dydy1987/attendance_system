"""
db.py — Database connection helpers for the Attendance System.
Uses Flask's application context to manage a single SQLite connection per request.
"""

import sqlite3
import os
from flask import g, current_app
from werkzeug.security import generate_password_hash


DATABASE = os.path.join(os.path.dirname(__file__), "attendance.db")


def get_db():
    """Return the database connection for the current application context."""
    if "db" not in g:
        g.db = sqlite3.connect(
            DATABASE,
            detect_types=sqlite3.PARSE_DECLTYPES
        )
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(e=None):
    """Close the database connection at the end of the request."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """
    Create all tables if they don't exist and insert seed data.
    Safe to call multiple times — uses IF NOT EXISTS.
    """
    db = get_db()

    db.executescript("""
        CREATE TABLE IF NOT EXISTS students (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name    TEXT    NOT NULL,
            matric_number TEXT   UNIQUE NOT NULL,
            department   TEXT    NOT NULL,
            course_code  TEXT    NOT NULL,
            email        TEXT,
            created_at   DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS devices (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id     INTEGER NOT NULL,
            device_token   TEXT    UNIQUE NOT NULL,
            registered_ip  TEXT,
            last_seen_ip   TEXT,
            registered_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
            last_seen_at   DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS courses (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            course_code     TEXT    UNIQUE NOT NULL,
            course_title    TEXT    NOT NULL,
            lecturer_name   TEXT,
            start_time      TEXT,
            end_time        TEXT,
            allowed_network TEXT
        );

        CREATE TABLE IF NOT EXISTS attendance (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id      INTEGER NOT NULL,
            course_code     TEXT    NOT NULL,
            attendance_date DATE    NOT NULL,
            time_in         TIME    NOT NULL,
            ip_address      TEXT,
            status          TEXT    DEFAULT 'present',
            FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
            UNIQUE (student_id, course_code, attendance_date)
        );

        CREATE TABLE IF NOT EXISTS admins (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            username      TEXT    UNIQUE NOT NULL,
            password_hash TEXT    NOT NULL,
            created_at    DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS attendance_attempts (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            matric_number TEXT,
            ip_address    TEXT,
            attempted_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
            status        TEXT,
            reason        TEXT
        );
    """)

    # ── Seed data (only inserted if tables are empty) ─────────────────────────

    # Default admin: admin / admin123
    admin_exists = db.execute("SELECT id FROM admins LIMIT 1").fetchone()
    if not admin_exists:
        db.execute(
            "INSERT INTO admins (username, password_hash) VALUES (?, ?)",
            ("admin", generate_password_hash("admin123"))
        )

    # Sample courses
    course_exists = db.execute("SELECT id FROM courses LIMIT 1").fetchone()
    if not course_exists:
        db.executemany(
            """INSERT INTO courses (course_code, course_title, lecturer_name,
                                   start_time, end_time, allowed_network)
               VALUES (?, ?, ?, ?, ?, ?)""",
            [
                ("CSC301", "IoT and Cloud Computing",   "Dr. Smith",   "09:00", "11:00", "192.168.1.0/24"),
                ("CSC302", "Computer Networks",          "Dr. Johnson", "11:00", "13:00", "192.168.1.0/24"),
                ("CSC303", "Software Engineering",       "Dr. Lee",     "14:00", "16:00", "192.168.1.0/24"),
            ]
        )

    db.commit()
    print("[init_db] Database initialised successfully.")
