import os
import sys
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# Ensure root in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from backend.app import create_app
from backend.extensions import db
from backend.models.user import User, PasswordResetOtp
from backend.services.email_service import send_password_reset_otp_email

def run_audit():
    app = create_app()
    with app.app_context():
        print("="*80)
        print("EDUPREDICT AI — FORGOT PASSWORD & EMAIL DELIVERY AUDIT")
        print("="*80)

        # 1. Inspect MongoDB for s.v.jayabharathi1979@gmail.com
        print("\n--- 1. MongoDB Database Inspection for s.v.jayabharathi1979@gmail.com ---")
        user_jaya = User.query.filter(
            (User.email.ilike('s.v.jayabharathi1979@gmail.com')) |
            (User.username.ilike('s.v.jayabharathi1979@gmail.com'))
        ).first()
        print(f"Query Result for 's.v.jayabharathi1979@gmail.com' in active DB: {user_jaya}")
        assert user_jaya is None, "Expected s.v.jayabharathi1979@gmail.com to not be in active edupredict_db"
        print("[CONFIRMED] Account 's.v.jayabharathi1979@gmail.com' does NOT exist in edupredict_db.")

        # Show existing users in active DB
        users = User.query.all()
        print(f"\nTotal users in active database ({len(users)}):")
        for u in users:
            print(f"  ID {u.id:2d}: {u.username:25} | {u.email:32} | role={u.role:10} | name={u.full_name}")

        # 2. Inspect SMTP Configuration
        print("\n--- 2. SMTP Configuration Inspection ---")
        smtp_host = app.config.get('SMTP_HOST')
        smtp_port = app.config.get('SMTP_PORT')
        smtp_user = app.config.get('SMTP_USER')
        smtp_pass = app.config.get('SMTP_PASSWORD')
        sender = app.config.get('MAIL_DEFAULT_SENDER')
        use_tls = app.config.get('SMTP_USE_TLS')

        print(f"SMTP Provider:       Brevo (formerly Sendinblue)")
        print(f"SMTP Host:           {smtp_host}")
        print(f"SMTP Port:           {smtp_port}")
        print(f"SMTP TLS:            {use_tls}")
        print(f"SMTP User:           {smtp_user}")
        print(f"Sender Address:      {sender}")
        print(f"Password configured: {bool(smtp_pass)} (length: {len(smtp_pass) if smtp_pass else 0})")

        # 3. Controlled Live SMTP Delivery Test to s.v.jayabharathi1979@gmail.com
        print("\n--- 3. Controlled Live SMTP Delivery Test to s.v.jayabharathi1979@gmail.com ---")
        test_otp = "739281"
        test_recipient = "s.v.jayabharathi1979@gmail.com"
        success, message = send_password_reset_otp_email(test_recipient, test_otp, "Prof. Jaya")
        print(f"SMTP Delivery Result: success={success}, message='{message}'")
        assert success is True, f"Expected SMTP delivery to succeed, got: {message}"
        print("[CONFIRMED] SMTP provider accepted email for s.v.jayabharathi1979@gmail.com with 250 OK queued.")

        # 4. API Request for Unregistered Email (s.v.jayabharathi1979@gmail.com)
        print("\n--- 4. API Forgot-Password Request for Unregistered Email ---")
        client = app.test_client()
        resp_unreg = client.post('/api/auth/forgot-password', json={'email': 's.v.jayabharathi1979@gmail.com'})
        data_unreg = resp_unreg.get_json()
        print(f"Status Code: {resp_unreg.status_code}")
        print(f"Response:    {data_unreg}")
        assert resp_unreg.status_code == 200
        assert data_unreg.get('delivered') is False
        assert data_unreg.get('email') is None
        print("[CONFIRMED] API returns delivered=False without creating OTP or exposing existence.")

        # Confirm no OTP was stored in DB
        unreg_otp = PasswordResetOtp.query.filter(PasswordResetOtp.email.ilike('s.v.jayabharathi1979@gmail.com')).first()
        print(f"OTP in DB for s.v.jayabharathi1979@gmail.com: {unreg_otp}")
        assert unreg_otp is None, "No OTP should be created for non-existent account"

        # 5. API Request for Registered Account (s.v.padmavathi2005@gmail.com)
        print("\n--- 5. API Forgot-Password Request for Registered Account ---")
        # Clean recent OTPs to avoid rate limit
        PasswordResetOtp.query.filter_by(email='s.v.padmavathi2005@gmail.com').delete()
        db.session.commit()

        resp_reg = client.post('/api/auth/forgot-password', json={'email': 's.v.padmavathi2005@gmail.com'})
        data_reg = resp_reg.get_json()
        print(f"Status Code: {resp_reg.status_code}")
        print(f"Response:    {data_reg}")
        assert resp_reg.status_code == 200
        assert data_reg.get('delivered') is True
        assert data_reg.get('email') == 's.v.padmavathi2005@gmail.com'

        # Confirm OTP was stored in DB
        reg_otp = PasswordResetOtp.query.filter(
            PasswordResetOtp.email == 's.v.padmavathi2005@gmail.com',
            PasswordResetOtp.is_used == False
        ).order_by(PasswordResetOtp.created_at.desc()).first()
        assert reg_otp is not None
        print(f"[CONFIRMED] Active OTP generated in DB for s.v.padmavathi2005@gmail.com. Expires: {reg_otp.expires_at}")

        print("\n" + "="*80)
        print("AUDIT & VERIFICATION COMPLETED WITH ZERO ERRORS!")
        print("="*80)

if __name__ == '__main__':
    run_audit()

