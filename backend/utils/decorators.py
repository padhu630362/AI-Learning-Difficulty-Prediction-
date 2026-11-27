import jwt
from functools import wraps
from flask import request, jsonify, current_app
from backend.extensions import db
from backend.models.user import User

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get('Authorization')
        token = None
        if auth_header:
            parts = auth_header.split()
            if len(parts) == 2 and parts[0].lower() == 'bearer':
                token = parts[1]
            else:
                return jsonify({'error': 'Invalid authorization header format. Expected "Bearer <token>"'}), 401
        elif request.args.get('token'):
            token = request.args.get('token')
        elif request.cookies.get('access_token'):
            token = request.cookies.get('access_token')
        elif request.cookies.get('token'):
            token = request.cookies.get('token')
        
        if not token:
            return jsonify({'error': 'Authorization token is missing'}), 401
        
        # Sanitize token
        token = str(token).strip()
        if token.lower().startswith('bearer '):
            token = token[7:].strip()
        token = token.strip('"\'')

        try:
            payload = jwt.decode(
                token,
                current_app.config['JWT_SECRET_KEY'],
                algorithms=['HS256'],
                leeway=10
            )
            sub_id = payload.get('sub') or payload.get('user_id')
            if sub_id is None:
                return jsonify({'error': 'Invalid token payload: missing user identifier'}), 401
            
            user_id = int(sub_id)
            user = db.session.get(User, user_id)

            if not user or not user.is_active:
                return jsonify({'error': 'User account is inactive or not found'}), 401
            request.current_user = user

            # Session validation and activity tracking
            session_id = payload.get('session_id')
            current_session = None
            if session_id:
                from backend.models.user import UserSession
                from datetime import datetime
                current_session = UserSession.query.filter_by(session_id=session_id).first()
                if current_session:
                    is_valid, reason = current_session.is_valid(
                        inactivity_minutes=current_app.config.get('SESSION_INACTIVITY_MINUTES', 30)
                    )
                    if not is_valid:
                        # For media attachments, permit viewing/rendering if JWT signature is valid
                        if request.endpoint == 'chat.download_chat_attachment':
                            pass
                        else:
                            return jsonify({'error': reason or 'Your session has ended. Please log in again.'}), 401
                    current_session.last_activity = datetime.utcnow()
                    db.session.commit()
            request.current_session = current_session
        except jwt.ExpiredSignatureError:
            return jsonify({'error': 'Token has expired. Please log in again.'}), 401
        except (jwt.InvalidTokenError, Exception):
            return jsonify({'error': 'Invalid authentication token'}), 401

        return f(*args, **kwargs)
    return decorated

def roles_required(*allowed_roles):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if not hasattr(request, 'current_user') or not request.current_user:
                return jsonify({'error': 'Authentication required'}), 401
            
            if request.current_user.role not in allowed_roles:
                return jsonify({
                    'error': f'Access restricted. Required roles: {list(allowed_roles)}. Your role: {request.current_user.role}'
                }), 403
            
            return f(*args, **kwargs)
        return decorated
    return decorator
