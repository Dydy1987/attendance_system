"""
test_registration.py — TC-01, TC-02, TC-03
Tests for the student registration route.
"""

import pytest


def test_tc01_register_valid_student(client):
    """TC-01: Register a new student with valid data → 200 success page."""
    response = client.post("/register", data={
        "full_name":     "Jane Adeyemi",
        "matric_number": "CSC001",
        "department":    "Computer Science",
        "course_code":   "CSC301",
        "email":         "jane@university.edu",
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"Registration successful" in response.data or b"device token" in response.data.lower()


def test_tc02_register_duplicate_matric(client):
    """TC-02: Register a student with a duplicate matric number → error, no new record."""
    data = {
        "full_name":     "Jane Adeyemi",
        "matric_number": "CSC001",
        "department":    "Computer Science",
        "course_code":   "CSC301",
        "email":         "jane@university.edu",
    }
    client.post("/register", data=data)
    response = client.post("/register", data=data, follow_redirects=True)
    assert response.status_code == 200
    assert b"already registered" in response.data


def test_tc03_register_empty_full_name(client):
    """TC-03: Register with an empty full_name → validation error."""
    response = client.post("/register", data={
        "full_name":     "",
        "matric_number": "CSC002",
        "department":    "Computer Science",
        "course_code":   "CSC301",
        "email":         "test@university.edu",
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"Full name" in response.data or b"required" in response.data or b"characters" in response.data


def test_register_invalid_email(client):
    """Register with a malformed email → validation error."""
    response = client.post("/register", data={
        "full_name":     "John Doe",
        "matric_number": "CSC003",
        "department":    "Physics",
        "course_code":   "CSC301",
        "email":         "not-an-email",
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"Email" in response.data or b"valid" in response.data


def test_register_unknown_course(client):
    """Register with a course code that does not exist → error."""
    response = client.post("/register", data={
        "full_name":     "Mary Smith",
        "matric_number": "CSC004",
        "department":    "Mathematics",
        "course_code":   "FAKE999",
        "email":         "",
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"not recognised" in response.data or b"recognised" in response.data


def test_register_page_loads(client):
    """GET /register returns 200 and contains the form."""
    response = client.get("/register")
    assert response.status_code == 200
    assert b"Register" in response.data
    assert b"matric" in response.data.lower()
