"""
test_export.py — TC-10, TC-11, TC-12
Tests for admin-protected routes and CSV export.
"""

import pytest


def test_tc10_dashboard_without_session(client):
    """TC-10: Access /dashboard without admin session → redirect to login."""
    response = client.get("/dashboard", follow_redirects=False)
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_tc11_export_without_session(client):
    """TC-11: Access /export-attendance without admin session → redirect to login."""
    response = client.get("/export-attendance", follow_redirects=False)
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_tc12_export_csv_with_session(admin_client):
    """TC-12: Export attendance CSV with valid admin session → Content-Type is text/csv."""
    response = admin_client.get("/export-attendance")
    assert response.status_code == 200
    assert "text/csv" in response.content_type
    assert b"Full Name" in response.data   # CSV header row


def test_students_route_protected(client):
    """GET /students without session → redirect to login."""
    response = client.get("/students", follow_redirects=False)
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_attendance_route_protected(client):
    """GET /attendance without session → redirect to login."""
    response = client.get("/attendance", follow_redirects=False)
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_dashboard_loads_for_admin(admin_client):
    """GET /dashboard with valid session → 200 and stats visible."""
    response = admin_client.get("/dashboard")
    assert response.status_code == 200
    assert b"Dashboard" in response.data


def test_students_page_loads_for_admin(admin_client):
    """GET /students with valid session → 200."""
    response = admin_client.get("/students")
    assert response.status_code == 200
    assert b"Students" in response.data


def test_attendance_page_loads_for_admin(admin_client):
    """GET /attendance with valid session → 200."""
    response = admin_client.get("/attendance")
    assert response.status_code == 200


def test_csv_export_contains_headers(admin_client):
    """CSV export always contains the header row even when empty."""
    response = admin_client.get("/export-attendance")
    assert b"Matric Number" in response.data
    assert b"Course Code" in response.data
    assert b"Date" in response.data


def test_csv_export_filename_format(admin_client):
    """CSV Content-Disposition header includes today's date."""
    import re
    from datetime import date
    response = admin_client.get("/export-attendance")
    disposition = response.headers.get("Content-Disposition", "")
    today = date.today().isoformat()
    assert today in disposition
