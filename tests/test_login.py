"""
test_login.py — TC-04, TC-05
Tests for the admin login and logout routes.
"""

import pytest


def test_tc04_admin_login_correct_credentials(client):
    """TC-04: Admin login with correct credentials → session created, redirect to dashboard."""
    response = client.post("/login", data={
        "username": "admin",
        "password": "admin123",
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"Dashboard" in response.data or b"dashboard" in response.data.lower()


def test_tc05_admin_login_wrong_password(client):
    """TC-05: Admin login with incorrect password → no session, error message."""
    response = client.post("/login", data={
        "username": "admin",
        "password": "wrongpassword",
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"Invalid" in response.data or b"incorrect" in response.data.lower()


def test_login_wrong_username(client):
    """Login with a username that does not exist → error."""
    response = client.post("/login", data={
        "username": "notanadmin",
        "password": "admin123",
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"Invalid" in response.data


def test_logout_clears_session(admin_client):
    """Logout → session cleared, subsequent admin route redirects to login."""
    admin_client.get("/logout", follow_redirects=True)
    response = admin_client.get("/dashboard", follow_redirects=True)
    assert b"Log" in response.data   # redirected to login page


def test_login_page_loads(client):
    """GET /login returns 200."""
    response = client.get("/login")
    assert response.status_code == 200
    assert b"Login" in response.data or b"login" in response.data.lower()


def test_already_logged_in_redirects(admin_client):
    """Visiting /login while already logged in redirects to dashboard."""
    response = admin_client.get("/login", follow_redirects=True)
    assert response.status_code == 200
    assert b"Dashboard" in response.data or b"dashboard" in response.data.lower()
