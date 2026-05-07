"""
conftest.py — Shared pytest fixtures for the attendance system test suite.
"""

import os
import sys
import pytest
import tempfile

# Ensure the project root is on the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app import app as flask_app
from db import init_db, get_db


@pytest.fixture
def app():
    """
    Create a Flask application configured for testing.
    Uses a temporary SQLite database that is discarded after each test.
    """
    db_fd, db_path = tempfile.mkstemp(suffix=".db")

    # Patch the DATABASE path used by db.py
    import db as db_module
    db_module.DATABASE = db_path

    flask_app.config.update({
        "TESTING": True,
        "SECRET_KEY": "test-secret-key",
    })

    with flask_app.app_context():
        init_db()

    yield flask_app

    # Teardown: close file descriptor and delete temp db
    os.close(db_fd)
    os.unlink(db_path)


@pytest.fixture
def client(app):
    """Flask test client."""
    return app.test_client()


@pytest.fixture
def admin_client(client):
    """Test client pre-logged-in as admin."""
    client.post("/login", data={"username": "admin", "password": "admin123"})
    return client


@pytest.fixture
def registered_student(client):
    """Register a sample student and return their details."""
    data = {
        "full_name":    "Test Student",
        "matric_number": "TST001",
        "department":   "Computer Science",
        "course_code":  "CSC301",
        "email":        "test@uni.edu",
    }
    client.post("/register", data=data)

    # Retrieve the device token from the database
    from db import get_db
    import db as db_module
    import sqlite3
    conn = sqlite3.connect(db_module.DATABASE)
    conn.row_factory = sqlite3.Row
    device = conn.execute(
        """SELECT d.device_token FROM devices d
           JOIN students s ON d.student_id = s.id
           WHERE s.matric_number = 'TST001'"""
    ).fetchone()
    conn.close()

    return {**data, "device_token": device["device_token"]}
