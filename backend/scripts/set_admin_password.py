#!/usr/bin/env python
"""
Secure Password Reset Tool for Admin Accounts (MongoDB Atlas ONLY)
Allows an administrator to securely set or update their password locally in MongoDB Atlas
using getpass (no plaintext passwords in CLI arguments, logs, or history).
"""

import sys
import os
import getpass
from werkzeug.security import generate_password_hash

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

import dotenv
dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

from backend.app import create_app
from backend.models.user import User
from backend.database.mongo import MongoManager


def set_admin_password(email):
    app = create_app()

    with app.app_context():
        email_clean = email.strip().lower()
        user = User.query.filter_by(email=email_clean).first()
        if not user:
            print(f"[ERROR] No user found in MongoDB Atlas with email: {email_clean}")
            return False

        if user.role != 'admin':
            print(f"[ERROR] User '{email_clean}' has role '{user.role}', not 'admin'.")
            return False

        print(f"Setting secure password for Administrator: {user.full_name} ({user.email})")
        pwd = getpass.getpass("Enter new password (min 8 chars): ")
        if len(pwd) < 8:
            print("[ERROR] Password must be at least 8 characters long.")
            return False

        pwd_confirm = getpass.getpass("Confirm new password: ")
        if pwd != pwd_confirm:
            print("[ERROR] Passwords do not match.")
            return False

        pwd_hash = generate_password_hash(pwd)
        user.password_hash = pwd_hash
        user.save()

        print("[SUCCESS] Password successfully updated directly in MongoDB Atlas!")
        return True


if __name__ == '__main__':
    email = sys.argv[1] if len(sys.argv) > 1 else 'sainikhil.kotha44@gmail.com'
    set_admin_password(email)
