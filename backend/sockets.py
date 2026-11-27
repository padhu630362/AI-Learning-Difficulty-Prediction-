import logging
from datetime import datetime
import jwt
from flask import request, current_app
from flask_socketio import emit, join_room, leave_room, disconnect
from backend.extensions import socketio, db
from backend.models.user import User
from backend.models.chat_notification import ConversationParticipant, ChatMessage

logger = logging.getLogger(__name__)

# Map session IDs to authenticated users: sid -> user_id
_connected_users = {}
# Map user ID to set of active socket session IDs: user_id -> set([sid, ...])
_user_sockets = {}
# Map sid to session_id: sid -> session_id
_sid_sessions = {}
# Map session_id to set of sids: session_id -> set([sid, ...])
_session_sids = {}


def get_online_user_ids():
    """Return a list of user IDs that currently have at least one active socket connection."""
    return list(_user_sockets.keys())


def is_user_online(user_id):
    """Check if a specific user has an active socket connection."""
    return bool(_user_sockets.get(user_id))


def disconnect_session(session_id):
    """Disconnect all active socket connections belonging to a revoked session."""
    sids = _session_sids.pop(session_id, set())
    for sid in sids:
        _sid_sessions.pop(sid, None)
        try:
            socketio.server.disconnect(sid)
        except Exception:
            pass


def register_socket_events(socketio_instance):
    """Register all real-time SocketIO event listeners."""

    @socketio_instance.on('connect')
    def handle_connect(auth):
        token = None
        if auth and isinstance(auth, dict):
            token = auth.get('token')
        if not token:
            token = request.args.get('token')
        if not token:
            auth_header = request.headers.get('Authorization', '')
            if auth_header.startswith('Bearer '):
                token = auth_header.split(' ', 1)[1]

        if not token:
            logger.warning(f"Socket connection rejected: No authentication token (sid={request.sid})")
            return False

        try:
            payload = jwt.decode(
                token,
                current_app.config['JWT_SECRET_KEY'],
                algorithms=['HS256'],
                options={'verify_sub': False},
                leeway=10
            )
            sub_id = payload.get('sub') or payload.get('user_id')
            if not sub_id:
                logger.warning(f"Socket connection rejected: No user identity in token (sid={request.sid})")
                return False

            user_id = int(sub_id)
            user = db.session.get(User, user_id)
            if not user or not user.is_active:
                logger.warning(f"Socket connection rejected: Invalid or inactive user id {user_id}")
                return False

            session_id = payload.get('session_id')
            if session_id:
                from backend.models.user import UserSession
                current_session = UserSession.query.filter_by(session_id=session_id).first()
                if not current_session or not current_session.is_active:
                    logger.warning(f"Socket connection rejected: Session revoked (session_id={session_id})")
                    return False
                _sid_sessions[request.sid] = session_id
                if session_id not in _session_sids:
                    _session_sids[session_id] = set()
                _session_sids[session_id].add(request.sid)

            _connected_users[request.sid] = user.id

            was_offline = user.id not in _user_sockets or len(_user_sockets[user.id]) == 0
            if user.id not in _user_sockets:
                _user_sockets[user.id] = set()
            _user_sockets[user.id].add(request.sid)

            # Join personal user channel for private notifications and message alerts
            join_room(f"user_{user.id}")
            logger.info(f"Socket connected: User {user.username} (id={user.id}, sid={request.sid})")

            # Broadcast online presence if user just came online
            if was_offline:
                socketio_instance.emit('user_status_changed', {
                    'user_id': user.id,
                    'status': 'online',
                    'last_seen': None
                })

            emit('authenticated', {
                'user_id': user.id,
                'username': user.username,
                'status': 'connected',
                'online_users': get_online_user_ids()
            })
            return True
        except Exception as e:
            logger.warning(f"Socket authentication error: {e}")
            return False

    @socketio_instance.on('disconnect')
    def handle_disconnect():
        sess_id = _sid_sessions.pop(request.sid, None)
        if sess_id and sess_id in _session_sids:
            _session_sids[sess_id].discard(request.sid)
            if not _session_sids[sess_id]:
                _session_sids.pop(sess_id, None)

        user_id = _connected_users.pop(request.sid, None)
        if user_id:
            sids = _user_sockets.get(user_id, set())
            sids.discard(request.sid)
            if not sids:
                _user_sockets.pop(user_id, None)
                now = datetime.utcnow()
                # Update user last seen
                try:
                    user = db.session.get(User, user_id)
                    if user:
                        user.last_seen = now
                        db.session.commit()
                except Exception:
                    pass

                # Broadcast offline status to everyone
                socketio_instance.emit('user_status_changed', {
                    'user_id': user_id,
                    'status': 'offline',
                    'last_seen': str(now)
                })

            logger.info(f"Socket disconnected: User id={user_id} (sid={request.sid})")

    @socketio_instance.on('get_online_users')
    def handle_get_online_users():
        emit('online_users_list', {'online_users': get_online_user_ids()})

    @socketio_instance.on('join_conversation')
    def handle_join_conversation(data):
        user_id = _connected_users.get(request.sid)
        if not user_id:
            emit('error', {'message': 'Unauthorized connection'})
            return

        conv_id = data.get('conversation_id')
        if not conv_id:
            return

        # Authorization check: verify user is participant
        membership = ConversationParticipant.query.filter_by(
            conversation_id=conv_id,
            user_id=user_id
        ).first()

        if not membership:
            emit('error', {'message': 'You are not authorized to join this conversation.'})
            return

        room = f"conversation_{conv_id}"
        join_room(room)
        emit('joined_conversation', {'conversation_id': conv_id, 'room': room})

    @socketio_instance.on('leave_conversation')
    def handle_leave_conversation(data):
        conv_id = data.get('conversation_id')
        if conv_id:
            leave_room(f"conversation_{conv_id}")
            emit('left_conversation', {'conversation_id': conv_id})

    @socketio_instance.on('typing')
    def handle_typing(data):
        user_id = _connected_users.get(request.sid)
        if not user_id:
            return
        conv_id = data.get('conversation_id')
        is_typing = data.get('is_typing', True)
        user = db.session.get(User, user_id)
        if conv_id and user:
            emit('user_typing', {
                'conversation_id': conv_id,
                'user_id': user.id,
                'username': user.username,
                'full_name': user.full_name,
                'is_typing': is_typing
            }, room=f"conversation_{conv_id}", include_self=False)

    @socketio_instance.on('mark_read')
    def handle_mark_read(data):
        user_id = _connected_users.get(request.sid)
        if not user_id:
            return
        conv_id = data.get('conversation_id')
        if not conv_id:
            return

        # Update in database
        try:
            ChatMessage.query.filter(
                ChatMessage.conversation_id == conv_id,
                ChatMessage.sender_id != user_id,
                ChatMessage.is_read == False
            ).update({'is_read': True, 'status': 'read'})
            db.session.commit()

            # Broadcast read status to the room
            emit('messages_read', {
                'conversation_id': conv_id,
                'reader_id': user_id
            }, room=f"conversation_{conv_id}", include_self=False)
        except Exception:
            pass
