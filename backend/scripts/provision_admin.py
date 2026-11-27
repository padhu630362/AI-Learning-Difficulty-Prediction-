#!/usr/bin/env python
"""
Secure Admin Account Provisioning Script for EduPredict AI (MongoDB Atlas ONLY)
Safely creates an authorized administrative account directly in MongoDB Atlas.
Guarantees:
- Zero SQLite dependencies.
- Zero plaintext password exposure.
- Idempotency: Checks whether email or username already exists before creating.
- Enforces role='admin'.
- Direct persistence into MongoDB Atlas 'users' collection.
"""

import sys
import os
import argparse
import secrets
import getpass
from werkzeug.security import generate_password_hash

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

import dotenv
dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

from backend.app import create_app
from backend.extensions import db
from backend.models.user import User
from backend.database.mongo import MongoManager


def provision_admin(email, full_name, username=None, password=None, interactive=False, dry_run=False):
    app = create_app()

    with app.app_context():
        email_clean = email.strip().lower()
        if not username:
            base = email_clean.split('@')[0].replace('.', '_').replace('-', '_')
            username = base
            counter = 1
            while User.query.filter_by(username=username).first():
                username = f"{base}_{counter}"
                counter += 1

        print(f"[*] Checking existing accounts in MongoDB Atlas for: {email_clean}")

        # Check MongoDB Atlas
        mongo = MongoManager.get_instance()
        if not mongo.is_connected:
            mongo.connect()

        if not mongo.is_connected:
            print("[ERROR] MongoDB Atlas connection failed. Check your network and MONGODB_URI.")
            return False, None

        existing_user = mongo.db.users.find_one({
            '$or': [{'email': email_clean}, {'username': username}]
        })
        if existing_user:
            print(f"[!] User already exists in MongoDB Atlas (ID: {existing_user.get('id')}, Role: {existing_user.get('role')}). Aborting.")
            return False, existing_user

        if dry_run:
            print(f"[DRY-RUN] Account would be created in MongoDB Atlas: Email={email_clean}, Username={username}, Role=admin, FullName={full_name}")
            return True, None

        # Resolve password
        if interactive:
            pwd = getpass.getpass("Enter secure password for admin: ")
            pwd_confirm = getpass.getpass("Confirm password: ")
            if pwd != pwd_confirm:
                print("[ERROR] Passwords do not match.")
                return False, None
            if len(pwd) < 8:
                print("[ERROR] Password must be at least 8 characters.")
                return False, None
            password_to_hash = pwd
        elif password:
            password_to_hash = password
        else:
            password_to_hash = secrets.token_urlsafe(24)

        pwd_hash = generate_password_hash(password_to_hash)

        # Create user record directly in MongoDB Atlas
        new_admin = User(
            username=username,
            email=email_clean,
            full_name=full_name,
            password_hash=pwd_hash,
            role='admin',
            is_active=True
        )

        db.session.add(new_admin)
        db.session.commit()

        print(f"[SUCCESS] Authorized Admin provisioned successfully in MongoDB Atlas!")
        print(f"  - User ID: {new_admin.id}")
        print(f"  - Username: {new_admin.username}")
        print(f"  - Email: {new_admin.email}")
        print(f"  - Role: {new_admin.role}")
        print(f"  - Full Name: {new_admin.full_name}")
        print(f"  - Engine: MongoDB Atlas (edupredict_db.users)")
        print(f"  - Secure Password: [HASHED & STORED SECURELY]")

        return True, new_admin


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Provision Admin Account for EduPredict AI in MongoDB Atlas")
    parser.add_argument('--email', default='sainikhil.kotha44@gmail.com', help='Admin email address')
    parser.add_argument('--name', default='Sai Nikhil Kotha', help='Admin full name')
    parser.add_argument('--username', default='sainikhil_kotha', help='Admin username')
    parser.add_argument('--interactive', action='store_true', help='Prompt securely for password')
    parser.add_argument('--dry-run', action='store_true', help='Simulate without creating record')
    parser.add_argument('--confirm', action='store_true', help='Confirm execution')

    args = parser.parse_args()

    if not args.confirm and not args.dry_run and not args.interactive:
        print("[!] Safety Guard: Pass --confirm to execute provisioning or --dry-run to preview.")
        sys.exit(1)

    provision_admin(
        email=args.email,
        full_name=args.name,
        username=args.username,
        interactive=args.interactive,
        dry_run=args.dry_run
    )
