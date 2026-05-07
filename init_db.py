"""
init_db.py — Standalone script to initialise the database.

Run this once before starting the Flask app for the first time:
    python init_db.py

It is safe to run multiple times — tables are created with IF NOT EXISTS
and seed data is only inserted if the tables are empty.
"""

from app import app
from db import init_db

if __name__ == "__main__":
    with app.app_context():
        init_db()
    print("Database initialised. Default admin: admin / admin123")
    print("IMPORTANT: Change the admin password before any real deployment.")
