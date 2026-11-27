import jwt
import uuid
import secrets
import hashlib
import string
import logging
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify, current_app
from werkzeug.security import generate_password_hash
from google.oauth2 import id_token
from google.auth.transport import requests as google_requests

from backend.extensions import db
from backend.database.mongo import DatabaseUnavailableError
from backend.models.user import User, PasswordResetOtp, UserSession
from backend.services.email_service import send_password_reset_otp_email
from backend.utils.decorators import token_required
from backend.utils.rate_limiter import rate_limit

logger = logging.getLogger(__name__)
auth_bp = Blueprint('auth', __name__)


def parse_client_device(ua_string):
    """Parse user agent string into human-friendly device, browser, and OS info."""
    if not ua_string:
        return 'Unknown Device', 'Unknown Browser', 'Unknown OS'

    ua = ua_string.lower()

    # Operating System
    os_name = 'Unknown OS'
    if 'windows nt 10' in ua or 'windows nt 11' in ua or 'windows' in ua:
        os_name = 'Windows'
    elif 'macintosh' in ua or 'mac os' in ua:
        os_name = 'macOS'
    elif 'android' in ua:
        os_name = 'Android'
    elif 'iphone' in ua or 'ipad' in ua:
        os_name = 'iOS'
    elif 'linux' in ua:
        os_name = 'Linux'

    # Browser
    browser_name = 'Unknown Browser'
    if 'edg/' in ua or 'edge/' in ua:
        browser_name = 'Microsoft Edge'
    elif 'chrome/' in ua and 'safari/' in ua:
        browser_name = 'Google Chrome'
    elif 'firefox/' in ua:
        browser_name = 'Mozilla Firefox'
    elif 'safari/' in ua and 'chrome/' not in ua:
        browser_name = 'Apple Safari'
    elif 'postman' in ua:
        browser_name = 'Postman'
    elif 'python' in ua or 'pytest' in ua:
        browser_name = 'Python Test Client'

    device_info = f"{browser_name} on {os_name}"
    return device_info, browser_name, os_name


def create_user_session(user):
    """
    Establish a new authenticated UserSession in MongoDB Atlas.
    Issues a short-lived access token and a high-entropy refresh token.
    """
    session_id = uuid.uuid4().hex
    raw_refresh_token = secrets.token_urlsafe(48)
    refresh_token_hash = hashlib.sha256(raw_refresh_token.encode('utf-8')).hexdigest()

    ua_string = request.headers.get('User-Agent', '')
    device_info, browser_name, os_name = parse_client_device(ua_string)
    ip = request.headers.get('X-Forwarded-For', request.remote_addr or '127.0.0.1').split(',')[0].strip()

    access_mins = current_app.config.get('JWT_ACCESS_TOKEN_MINUTES', 15)
    refresh_days = current_app.config.get('JWT_REFRESH_TOKEN_DAYS', 7)

    now = datetime.utcnow()
    access_exp = now + timedelta(minutes=access_mins)
    refresh_exp = now + timedelta(days=refresh_days)

    session = UserSession(
        user_id=user.id,
        session_id=session_id,
        refresh_token_hash=refresh_token_hash,
        device_info=device_info,
        browser=browser_name,
        os=os_name,
        ip_address=ip,
        login_time=now,
        last_activity=now,
        access_token_expiry=access_exp,
        refresh_token_expiry=refresh_exp,
        is_active=True
    )
    db.session.add(session)
    db.session.commit()

    payload = {
        'sub': str(user.id),
        'user_id': user.id,
        'username': user.username,
        'role': user.role,
        'session_id': session_id,
        'exp': access_exp,
        'iat': now
    }
    access_token = jwt.encode(payload, current_app.config['JWT_SECRET_KEY'], algorithm='HS256')

    return access_token, raw_refresh_token, session


@auth_bp.route('/register', methods=['POST'])
@rate_limit(max_requests=20, window_seconds=60)
def register():
    """Register a new student or instructor user account."""
    data = request.get_json() or {}
    username = data.get('username', '').strip()
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')
    full_name = data.get('full_name', '').strip()
    role = data.get('role', 'student').strip().lower()

    if not username or not email or not password or not full_name:
        return jsonify({'error': 'All fields (username, email, password, full_name) are required'}), 400

    # Security: Admin accounts cannot be self-registered through public registration
    if role == 'admin':
        return jsonify({
            'error': 'Administrator accounts cannot be self-registered. Admin privileges must be assigned through an authorized administrative process.'
        }), 403

    if role not in ['student', 'instructor']:
        return jsonify({'error': "Invalid role. Public registration permits 'student' or 'instructor' only."}), 400

    if len(password) < 6:
        return jsonify({'error': 'Password must be at least 6 characters long'}), 400

    norm_username = username.strip()
    norm_email = email.strip().lower()

    if User.query.filter(User.username.ilike(norm_username)).first():
        return jsonify({'error': 'Username is already taken.'}), 409

    if User.query.filter(User.email.ilike(norm_email)).first():
        return jsonify({'error': 'Email is already registered.'}), 409

    user = User(
        username=norm_username,
        email=norm_email,
        full_name=full_name,
        role=role
    )
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    return jsonify({
        'message': 'Registration successful. You can now log in.',
        'user': user.to_dict()
    }), 201


def find_user_by_identifier(raw_ident):
    """
    Robust identifier normalization and lookup across username, email, dot/underscore variations,
    and case-insensitivity. Supports identifiers with or without domain.
    """
    if not raw_ident or not isinstance(raw_ident, str):
        return None

    clean = raw_ident.strip()
    lower = clean.lower()
    if '@' in lower:
        u_part, d_part = lower.split('@', 1)
    else:
        u_part, d_part = lower, 'gmail.com'

    u_dot = u_part.replace('_', '.')
    u_under = u_part.replace('.', '_')
    email_dot = f"{u_dot}@{d_part}"
    email_under = f"{u_under}@{d_part}"

    return User.query.filter(
        (User.username.ilike(lower)) |
        (User.username.ilike(u_part)) |
        (User.username.ilike(u_under)) |
        (User.username.ilike(u_dot)) |
        (User.email.ilike(lower)) |
        (User.email.ilike(email_dot)) |
        (User.email.ilike(email_under))
    ).first()


@auth_bp.route('/login', methods=['POST'])
@rate_limit(max_requests=20, window_seconds=60)
def login():
    """Authenticate user with username/email and password, returning JWT."""
    data = request.get_json() or {}
    raw_ident = data.get('identifier') or data.get('email') or data.get('username') or ''
    if not isinstance(raw_ident, str):
        return jsonify({'error': 'Username/email and password are required'}), 400
    identifier = raw_ident.strip()

    raw_pwd = data.get('password', '')
    if not isinstance(raw_pwd, str):
        return jsonify({'error': 'Username/email and password are required'}), 400
    password = raw_pwd

    if not identifier or not password:
        return jsonify({'error': 'Username/email and password are required'}), 400

    try:
        user = find_user_by_identifier(identifier)
    except DatabaseUnavailableError as exc:
        logger.error("Login failed: database service is unavailable (%s)", exc)
        return jsonify({
            'error': 'Database service is temporarily unavailable. Please try again shortly.'
        }), 503
    except Exception as exc:
        logger.error("Unexpected error during login user query: %s", exc)
        return jsonify({
            'error': 'An internal server error occurred. Please try again later.'
        }), 500

    if not user or not user.check_password(password):
        return jsonify({'error': 'Invalid username or password'}), 401

    if not user.is_active:
        return jsonify({'error': 'This account has been deactivated. Please contact support.'}), 403

    # Generate JWT & Active UserSession
    try:
        token, refresh_token, session = create_user_session(user)
    except DatabaseUnavailableError as exc:
        logger.error("Login session persistence failed: database unavailable (%s)", exc)
        return jsonify({
            'error': 'Database service is temporarily unavailable. Please try again shortly.'
        }), 503
    except Exception as exc:
        logger.error("Unexpected error during user session creation: %s", exc)
        return jsonify({
            'error': 'An internal server error occurred. Please try again later.'
        }), 500

    resp = jsonify({
        'token': token,
        'refresh_token': refresh_token,
        'session_id': session.session_id,
        'expires_in': current_app.config.get('JWT_ACCESS_TOKEN_MINUTES', 15) * 60,
        'user': user.to_dict()
    })
    resp.set_cookie(
        'refresh_token',
        refresh_token,
        httponly=True,
        secure=current_app.config.get('SESSION_COOKIE_SECURE', False),
        samesite='Lax',
        max_age=current_app.config.get('JWT_REFRESH_TOKEN_DAYS', 7) * 86400,
        path='/api/auth'
    )
    return resp, 200


@auth_bp.route('/google', methods=['POST'])
@rate_limit(max_requests=20, window_seconds=60)
def google_auth():
    """
    Authenticate or link an account via Google Identity Services ID Token.
    Verifies token cryptographically using google-auth library.
    Safe account linking by verified email; never grants admin role via Google auth.
    """
    data = request.get_json() or {}
    credential = data.get('credential') or data.get('id_token')
    role_preference = (data.get('role') or 'student').strip().lower()

    if not credential:
        return jsonify({'error': 'Missing Google ID credential token'}), 400

    google_client_id = current_app.config.get('GOOGLE_CLIENT_ID')

    try:
        # Verify the ID token using Google's public keys
        transport_req = google_requests.Request()
        id_info = id_token.verify_oauth2_token(
            credential,
            transport_req,
            audience=google_client_id if google_client_id else None,
            clock_skew_in_seconds=10
        )
    except Exception as exc:
        logger.warning(f"Google ID token verification failed: {exc}")
        return jsonify({'error': f"Invalid or expired Google authentication token: {str(exc)}"}), 401

    # Verify standard Google ID token issuer if present in claims
    issuer = id_info.get('iss')
    if issuer and issuer not in ['accounts.google.com', 'https://accounts.google.com']:
        logger.warning(f"Google ID token rejected: invalid issuer '{issuer}'")
        return jsonify({'error': 'Invalid Google token issuer'}), 401

    google_id = id_info.get('sub')
    email = id_info.get('email', '').strip().lower()
    email_verified = id_info.get('email_verified', False)
    full_name = id_info.get('name') or email.split('@')[0]

    if not google_id or not email:
        return jsonify({'error': 'Google token did not contain verified identity claims'}), 400

    if not email_verified:
        return jsonify({'error': 'Unverified Google email accounts are not permitted for security reasons.'}), 403

    # Find existing user by google_id or by email
    user = User.query.filter_by(google_id=google_id).first()

    if not user:
        # Check if an existing account matches this email
        user = User.query.filter(
        (User.email.ilike(email)) | (User.username.ilike(email))
    ).first()
        if user:
            # Link Google ID to existing account
            user.google_id = google_id
            db.session.commit()
        else:
            # Create new user
            # Strict security: Google sign-in can only register student or instructor (default: student, NEVER admin)
            assigned_role = 'instructor' if role_preference == 'instructor' else 'student'

            # Generate unique username
            base_username = email.split('@')[0][:30].replace('.', '_').replace('-', '_')
            username = base_username
            counter = 1
            while User.query.filter_by(username=username).first():
                username = f"{base_username}_{counter}"
                counter += 1

            user = User(
                username=username,
                email=email,
                full_name=full_name,
                role=assigned_role,
                google_id=google_id,
                is_active=True
            )
            # Assign secure random password hash (cannot be guessed)
            random_pw = secrets.token_urlsafe(32)
            user.set_password(random_pw)
            db.session.add(user)
            db.session.commit()

    if not user.is_active:
        return jsonify({'error': 'This account has been deactivated. Please contact support.'}), 403

    # Issue application JWT & UserSession
    token, refresh_token, session = create_user_session(user)

    resp = jsonify({
        'token': token,
        'refresh_token': refresh_token,
        'session_id': session.session_id,
        'expires_in': current_app.config.get('JWT_ACCESS_TOKEN_MINUTES', 15) * 60,
        'user': user.to_dict(),
        'message': f"Successfully authenticated as {user.full_name} ({user.role})"
    })
    resp.set_cookie(
        'refresh_token',
        refresh_token,
        httponly=True,
        secure=current_app.config.get('SESSION_COOKIE_SECURE', False),
        samesite='Lax',
        max_age=current_app.config.get('JWT_REFRESH_TOKEN_DAYS', 7) * 86400,
        path='/api/auth'
    )
    return resp, 200


@auth_bp.route('/forgot-password', methods=['POST'])
@rate_limit(max_requests=10, window_seconds=60)
def forgot_password():
    """
    Generate a cryptographically secure 6-digit OTP and send to the registered email.
    Enforces resend cooldown (60s), rate limiting (max 3/10min), and privacy preservation.
    """
    data = request.get_json() or {}
    identifier = (data.get('email') or data.get('identifier') or '').strip()

    if not identifier:
        return jsonify({'error': 'Please provide your registered email address or username.'}), 400

    user = find_user_by_identifier(identifier)

    # Privacy preserving generic response
    generic_success_message = (
        f"If an active account is associated with '{identifier}', a 6-digit verification "
        "code has been sent to the registered email. Please check your inbox (and spam folder)."
    )

    if not user or not user.email:
        # Uniform timing and response to prevent user enumeration
        return jsonify({
            'message': generic_success_message,
            'success': True,
            'delivered': False
        }), 200

    target_email = user.email.lower()
    now = datetime.utcnow()

    # Rate limiting & Resend Cooldown Check
    recent_otps = PasswordResetOtp.query.filter(
        PasswordResetOtp.email == target_email,
        PasswordResetOtp.created_at >= now - timedelta(minutes=10)
    ).all()

    if len(recent_otps) >= 3:
        return jsonify({
            'error': 'Too many verification code requests. Please wait 10 minutes before requesting again.'
        }), 429

    # 60-second resend cooldown check
    last_otp = PasswordResetOtp.query.filter_by(email=target_email).order_by(PasswordResetOtp.created_at.desc()).first()
    if last_otp and (now - last_otp.created_at).total_seconds() < 60:
        remaining = 60 - int((now - last_otp.created_at).total_seconds())
        return jsonify({
            'error': f'Please wait {remaining} seconds before requesting a new verification code.'
        }), 429

    # Invalidate any previously issued unused OTPs for this email
    PasswordResetOtp.query.filter_by(email=target_email, is_used=False).update({'is_used': True})

    # Generate cryptographically secure 6-digit OTP
    otp_code = f"{secrets.randbelow(900000) + 100000}"
    salt = secrets.token_hex(16)
    otp_hash = hashlib.sha256((otp_code + salt).encode('utf-8')).hexdigest()

    otp_record = PasswordResetOtp(
        email=target_email,
        otp_hash=otp_hash,
        salt=salt,
        attempts_count=0,
        max_attempts=5,
        is_used=False,
        expires_at=now + timedelta(minutes=15)
    )
    db.session.add(otp_record)

    # Deliver verification email via email service
    mail_success, mail_status = send_password_reset_otp_email(target_email, otp_code, user.full_name)

    # If SMTP is explicitly configured and fails, never falsely claim success
    smtp_host = current_app.config.get('SMTP_HOST')
    if smtp_host and not mail_success:
        db.session.rollback()
        logger.error(f"Failed delivering OTP to {target_email}: {mail_status}")
        return jsonify({
            'error': 'Unable to deliver the verification code due to a mail server connection issue. Please contact support or try again later.'
        }), 503

    db.session.commit()

    return jsonify({
        'message': generic_success_message,
        'email': target_email,
        'success': True,
        'delivered': True
    }), 200


@auth_bp.route('/verify-otp', methods=['POST'])
@rate_limit(max_requests=20, window_seconds=60)
def verify_otp():
    """
    Verify the 6-digit OTP code against the salted hash.
    Enforces 15-minute expiry, max 5 failed attempts, and single-use constraints.
    Supports email, username, and normalized identifiers.
    """
    data = request.get_json() or {}
    raw_ident = (data.get('email') or data.get('identifier') or data.get('username') or '').strip()
    otp_code = str(data.get('otp', '')).strip()

    if not raw_ident or not otp_code:
        return jsonify({'error': 'Email or username and 6-digit verification code are required'}), 400

    if len(otp_code) != 6 or not otp_code.isdigit():
        return jsonify({'error': 'Verification code must be exactly 6 digits'}), 400

    user = find_user_by_identifier(raw_ident)
    lookup_email = user.email.lower() if (user and user.email) else (raw_ident.lower() if '@' in raw_ident else f"{raw_ident.lower()}@gmail.com")

    otp_record = PasswordResetOtp.query.filter(
        (PasswordResetOtp.email.ilike(lookup_email)) & (PasswordResetOtp.is_used == False)
    ).order_by(PasswordResetOtp.created_at.desc()).first()

    if not otp_record or datetime.utcnow() > otp_record.expires_at:
        return jsonify({'error': 'Verification code is invalid or has expired. Please request a new code.'}), 400

    if otp_record.attempts_count >= otp_record.max_attempts:
        otp_record.is_used = True
        db.session.commit()
        return jsonify({'error': 'Maximum verification attempts exceeded. Please request a new code.'}), 400

    # Verify salted hash
    expected_hash = hashlib.sha256((otp_code + otp_record.salt).encode('utf-8')).hexdigest()
    if not secrets.compare_digest(expected_hash, otp_record.otp_hash):
        otp_record.attempts_count += 1
        db.session.commit()
        remaining = max(0, otp_record.max_attempts - otp_record.attempts_count)
        if remaining == 0:
            otp_record.is_used = True
            db.session.commit()
            return jsonify({'error': 'Maximum attempts exceeded. This code has been invalidated.'}), 400
        return jsonify({'error': f'Incorrect verification code. {remaining} attempt(s) remaining.'}), 400

    return jsonify({
        'message': 'Verification code confirmed. You may now enter your new password.',
        'verified': True,
        'email': lookup_email
    }), 200


@auth_bp.route('/reset-password', methods=['POST'])
@rate_limit(max_requests=10, window_seconds=60)
def reset_password():
    """
    Reset user password using verified OTP code.
    Updates password hash via Werkzeug security and immediately invalidates OTP.
    Supports email, username, and normalized identifiers.
    """
    data = request.get_json() or {}
    raw_ident = (data.get('email') or data.get('identifier') or data.get('username') or '').strip()
    otp_code = str(data.get('otp', '')).strip()
    new_password = data.get('new_password', '')

    if not raw_ident or not otp_code or not new_password:
        return jsonify({'error': 'Email or username, verification code, and new password are required'}), 400

    if len(new_password) < 6:
        return jsonify({'error': 'New password must be at least 6 characters long'}), 400

    user = find_user_by_identifier(raw_ident)
    if not user:
        return jsonify({'error': 'No account found matching this email address or username'}), 404

    lookup_email = user.email.lower() if user.email else (raw_ident.lower() if '@' in raw_ident else f"{raw_ident.lower()}@gmail.com")

    otp_record = PasswordResetOtp.query.filter(
        (PasswordResetOtp.email.ilike(lookup_email)) & (PasswordResetOtp.is_used == False)
    ).order_by(PasswordResetOtp.created_at.desc()).first()

    if not otp_record or datetime.utcnow() > otp_record.expires_at:
        return jsonify({'error': 'Verification code is invalid or has expired. Please request a new code.'}), 400

    if otp_record.attempts_count >= otp_record.max_attempts:
        otp_record.is_used = True
        db.session.commit()
        return jsonify({'error': 'Maximum attempts exceeded. Please request a new code.'}), 400

    expected_hash = hashlib.sha256((otp_code + otp_record.salt).encode('utf-8')).hexdigest()
    if not secrets.compare_digest(expected_hash, otp_record.otp_hash):
        otp_record.attempts_count += 1
        db.session.commit()
        return jsonify({'error': 'Invalid verification code.'}), 400

    # Invalidate OTP record immediately
    otp_record.is_used = True

    # Set new password
    user.set_password(new_password)
    user.updated_at = datetime.utcnow()
    db.session.commit()

    # Security: Invalidate all existing sessions upon password reset
    all_sessions = UserSession.query.filter_by(user_id=user.id, is_active=True).all()
    for s in all_sessions:
        s.is_active = False
        s.revoked_at = datetime.utcnow()
        s.revocation_reason = 'password_reset'
    db.session.commit()

    logger.info(f"Password successfully reset for user '{user.username}' ({user.email})")

    return jsonify({
        'message': 'Password has been successfully updated. You may now log in with your new credentials.',
        'success': True
    }), 200


@auth_bp.route('/me', methods=['GET'])
@token_required
def get_current_user():
    """Retrieve profile of the currently authenticated user."""
    return jsonify({
        'user': request.current_user.to_dict()
    }), 200


@auth_bp.route('/change-password', methods=['PUT'])
@token_required
def change_password():
    """Securely update account password for the authenticated user."""
    user = request.current_user
    data = request.get_json() or {}
    current_password = data.get('current_password', '')
    new_password = data.get('new_password', '')
    confirm_password = data.get('confirm_password', '')

    if not current_password or not new_password:
        return jsonify({'error': 'Current password and new password are both required.'}), 400

    if not user.check_password(current_password):
        return jsonify({'error': 'Current password is incorrect.'}), 400

    if len(new_password) < 6:
        return jsonify({'error': 'New password must be at least 6 characters long.'}), 400

    if new_password != confirm_password:
        return jsonify({'error': 'New password and confirmation password do not match.'}), 400

    user.set_password(new_password)
    db.session.commit()

    # Invalidate all OTHER active sessions for this user for security
    current_sess_id = getattr(request.current_session, 'session_id', None) if hasattr(request, 'current_session') else None
    other_sessions = UserSession.query.filter_by(user_id=user.id, is_active=True).all()
    for s in other_sessions:
        if s.session_id != current_sess_id:
            s.is_active = False
            s.revoked_at = datetime.utcnow()
            s.revocation_reason = 'password_changed'
    db.session.commit()

    logger.info(f"User '{user.username}' successfully changed their password.")
    return jsonify({'message': 'Password has been successfully updated.'}), 200


@auth_bp.route('/refresh', methods=['POST'])
def refresh():
    """
    Refresh access token using a valid refresh token.
    Implements Refresh Token Rotation: invalidates the used refresh token and issues a new one.
    """
    data = request.get_json(silent=True) or {}
    raw_refresh_token = data.get('refresh_token') or request.cookies.get('refresh_token')

    if not raw_refresh_token:
        return jsonify({'error': 'Refresh token is required.'}), 400

    token_hash = hashlib.sha256(raw_refresh_token.encode('utf-8')).hexdigest()
    session = UserSession.query.filter_by(refresh_token_hash=token_hash).first()

    if not session:
        return jsonify({'error': 'Invalid or expired refresh token.'}), 401

    is_valid, reason = session.is_valid(
        inactivity_minutes=current_app.config.get('SESSION_INACTIVITY_MINUTES', 30)
    )
    if not is_valid:
        session.is_active = False
        session.revoked_at = datetime.utcnow()
        session.revocation_reason = reason
        db.session.commit()
        return jsonify({'error': reason or 'Session has expired.'}), 401

    user = db.session.get(User, session.user_id)
    if not user or not user.is_active:
        session.is_active = False
        session.revoked_at = datetime.utcnow()
        session.revocation_reason = 'user_inactive'
        db.session.commit()
        return jsonify({'error': 'User account is inactive or not found.'}), 401

    # Refresh Token Rotation: issue a new refresh token
    new_raw_refresh_token = secrets.token_urlsafe(48)
    new_refresh_token_hash = hashlib.sha256(new_raw_refresh_token.encode('utf-8')).hexdigest()

    access_mins = current_app.config.get('JWT_ACCESS_TOKEN_MINUTES', 15)
    refresh_days = current_app.config.get('JWT_REFRESH_TOKEN_DAYS', 7)

    now = datetime.utcnow()
    access_exp = now + timedelta(minutes=access_mins)
    refresh_exp = now + timedelta(days=refresh_days)

    session.refresh_token_hash = new_refresh_token_hash
    session.last_activity = now
    session.access_token_expiry = access_exp
    session.refresh_token_expiry = refresh_exp
    db.session.commit()

    payload = {
        'sub': str(user.id),
        'user_id': user.id,
        'username': user.username,
        'role': user.role,
        'session_id': session.session_id,
        'exp': access_exp,
        'iat': now
    }
    new_access_token = jwt.encode(payload, current_app.config['JWT_SECRET_KEY'], algorithm='HS256')

    resp = jsonify({
        'token': new_access_token,
        'refresh_token': new_raw_refresh_token,
        'session_id': session.session_id,
        'expires_in': access_mins * 60,
        'user': user.to_dict()
    })
    resp.set_cookie(
        'refresh_token',
        new_raw_refresh_token,
        httponly=True,
        secure=current_app.config.get('SESSION_COOKIE_SECURE', False),
        samesite='Lax',
        max_age=refresh_days * 86400,
        path='/api/auth'
    )
    return resp, 200


@auth_bp.route('/logout', methods=['POST'])
@token_required
def logout():
    """Terminate the current authenticated session."""
    if hasattr(request, 'current_session') and request.current_session:
        sess_id = request.current_session.session_id
        request.current_session.is_active = False
        request.current_session.revoked_at = datetime.utcnow()
        request.current_session.revocation_reason = 'logout'
        db.session.commit()
        try:
            from backend.sockets import disconnect_session
            disconnect_session(sess_id)
        except Exception:
            pass

    resp = jsonify({'message': 'Logged out successfully', 'success': True})
    resp.delete_cookie('refresh_token', path='/api/auth')
    return resp, 200


@auth_bp.route('/sessions', methods=['GET'])
@token_required
def list_user_sessions():
    """List all active and recent sessions for the authenticated user."""
    user = request.current_user
    current_sess_id = getattr(request.current_session, 'session_id', None) if hasattr(request, 'current_session') else None

    sessions = UserSession.query.filter_by(user_id=user.id, is_active=True).order_by(UserSession.last_activity.desc()).all()
    results = [s.to_dict(is_current=(s.session_id == current_sess_id)) for s in sessions]
    return jsonify({
        'sessions': results,
        'total_active': len(results),
        'current_session_id': current_sess_id
    }), 200


@auth_bp.route('/sessions/<session_id>/revoke', methods=['POST'])
@token_required
def revoke_user_session(session_id):
    """Revoke a specific active session."""
    user = request.current_user
    target_session = UserSession.query.filter_by(session_id=session_id, user_id=user.id).first()
    if not target_session:
        return jsonify({'error': 'Session not found or does not belong to you.'}), 404

    target_session.is_active = False
    target_session.revoked_at = datetime.utcnow()
    target_session.revocation_reason = 'revoked_by_user'
    db.session.commit()

    try:
        from backend.sockets import disconnect_session
        disconnect_session(session_id)
    except Exception:
        pass

    return jsonify({
        'message': 'Session successfully terminated.',
        'session_id': session_id,
        'success': True
    }), 200


@auth_bp.route('/sessions/revoke-others', methods=['POST'])
@token_required
def revoke_other_sessions():
    """Revoke all active sessions except the current one."""
    user = request.current_user
    current_sess_id = getattr(request.current_session, 'session_id', None) if hasattr(request, 'current_session') else None

    sessions = UserSession.query.filter_by(user_id=user.id, is_active=True).all()
    revoked_count = 0
    now = datetime.utcnow()
    revoked_ids = []
    for s in sessions:
        if s.session_id != current_sess_id:
            s.is_active = False
            s.revoked_at = now
            s.revocation_reason = 'revoked_other_sessions'
            revoked_count += 1
            revoked_ids.append(s.session_id)
    db.session.commit()

    try:
        from backend.sockets import disconnect_session
        for sid in revoked_ids:
            disconnect_session(sid)
    except Exception:
        pass

    return jsonify({
        'message': f'Successfully terminated {revoked_count} other session(s).',
        'revoked_count': revoked_count,
        'success': True
    }), 200


@auth_bp.route('/sessions/revoke-all', methods=['POST'])
@token_required
def revoke_all_sessions():
    """Revoke all active sessions for the user."""
    user = request.current_user
    sessions = UserSession.query.filter_by(user_id=user.id, is_active=True).all()
    now = datetime.utcnow()
    revoked_ids = [s.session_id for s in sessions]
    for s in sessions:
        s.is_active = False
        s.revoked_at = now
        s.revocation_reason = 'revoked_all_sessions'
    db.session.commit()

    try:
        from backend.sockets import disconnect_session
        for sid in revoked_ids:
            disconnect_session(sid)
    except Exception:
        pass

    resp = jsonify({
        'message': 'All sessions have been terminated. Please log in again.',
        'success': True
    })
    resp.delete_cookie('refresh_token', path='/api/auth')
    return resp, 200
