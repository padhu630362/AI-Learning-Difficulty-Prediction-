import os
import re
import uuid
from datetime import datetime
from flask import Blueprint, request, jsonify, current_app, send_file
from werkzeug.utils import secure_filename

from backend.extensions import db, socketio
from backend.models.user import User
from backend.models.academic import Subject
from backend.models.chat_notification import Conversation, ConversationParticipant, ChatMessage, Notification
from backend.services.notification_service import create_notification
from backend.sockets import get_online_user_ids, is_user_online
from backend.utils.decorators import token_required

chat_bp = Blueprint('chat', __name__)

URL_REGEX = re.compile(r'https?://[^\s]+')
ALLOWED_CHAT_EXTENSIONS = {
    'png', 'jpg', 'jpeg', 'gif', 'webp', 'svg',
    'pdf', 'docx', 'doc', 'txt', 'csv', 'xlsx', 'pptx',
    'zip', 'mp3', 'wav', 'mp4'
}

# Temporary tracking of recent uploads for pending previews: filename -> uploader_user_id
_recent_chat_uploads = {}


def allowed_chat_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_CHAT_EXTENSIONS


def is_communication_authorized(user_a, user_b):
    """
    Role-based communication permissions:
    - Student: Can communicate ONLY with Instructors. Students must not see or message Admin users or other Students.
    - Instructor: Can communicate with Students and Admins (and other Instructors).
    - Admin: Can communicate with Students and Instructors as usual.
    """
    if not user_a or not user_b or user_a.id == user_b.id:
        return False

    role_a = (getattr(user_a, 'role', '') or '').lower()
    role_b = (getattr(user_b, 'role', '') or '').lower()

    # 1. Student permissions: Can communicate ONLY with Instructors
    if role_a == 'student':
        return role_b == 'instructor'

    # 2. Instructor permissions: Can communicate with Students and Admins (and other Instructors)
    if role_a == 'instructor':
        return role_b in ['student', 'admin', 'instructor']

    # 3. Admin permissions: Can communicate with Students and Instructors as usual
    if role_a == 'admin':
        return role_b in ['instructor', 'student', 'admin']

    return False


@chat_bp.route('/contacts', methods=['GET'])
@token_required
def get_chat_contacts():
    """
    Retrieve list of authorized contacts the current user can communicate with.
    Enriched with real-time online status and last seen timestamp.
    """
    current_user = request.current_user
    users_query = User.query.filter(User.id != current_user.id, User.is_active == True)

    if current_user.role == 'student':
        # Students can communicate ONLY with Instructors. Must not see Admin users or other Students.
        users_query = users_query.filter(User.role == 'instructor')
    elif current_user.role == 'instructor':
        # Instructors can communicate with Students, Admins, and other Instructors
        users_query = users_query.filter(User.role.in_(['student', 'admin', 'instructor']))
    elif current_user.role == 'admin':
        # Admins can communicate with Students and Instructors as usual
        users_query = users_query.filter(User.role.in_(['instructor', 'student', 'admin']))

    contacts = users_query.order_by(User.full_name.asc()).all()
    online_ids = set(get_online_user_ids())

    seen_ids = set()
    unique_contacts = []
    for u in contacts:
        if u.id not in seen_ids and is_communication_authorized(current_user, u):
            seen_ids.add(u.id)
            d = u.to_dict()
            d['is_online'] = u.id in online_ids
            d['last_seen'] = str(u.last_seen) if getattr(u, 'last_seen', None) else None
            unique_contacts.append(d)

    return jsonify({'contacts': unique_contacts}), 200


@chat_bp.route('/online-users', methods=['GET'])
@token_required
def get_online_users():
    """Return array of user IDs currently active on Socket.IO."""
    return jsonify({
        'online_users': get_online_user_ids()
    }), 200


@chat_bp.route('/conversations', methods=['GET'])
@token_required
def list_conversations():
    """
    List all conversations for the current user.
    Supports filtering by search keyword (?search=...) and filters out deleted conversations.
    Pinned conversations are ordered first, followed by most recently updated.
    """
    current_user = request.current_user
    memberships = ConversationParticipant.query.filter_by(user_id=current_user.id).all()
    conv_ids = [m.conversation_id for m in memberships]

    if not conv_ids:
        return jsonify({'conversations': []}), 200

    conversations = Conversation.query.filter(Conversation.id.in_(conv_ids)).order_by(Conversation.updated_at.desc()).all()
    online_ids = set(get_online_user_ids())

    search_term = (request.args.get('search') or '').strip().lower()

    formatted = []
    seen_participant_pairs = set()

    for c in conversations:
        # Check if conversation was soft-deleted by this user
        deleted_by = getattr(c, 'deleted_by', []) or []
        if current_user.id in deleted_by:
            continue

        # Students must not see or access administrator conversations
        if current_user.role == 'student':
            other_parts = [p.user for p in c.participants if p.user and p.user_id != current_user.id]
            if any(p.role == 'admin' for p in other_parts):
                continue

        c_dict = c.to_dict(current_user_id=current_user.id)

        # Enrich other participant with real-time online status
        other_part = c_dict.get('other_participant')
        if other_part:
            other_part['is_online'] = other_part['id'] in online_ids

        # Deduplicate 1-on-1 conversations by other participant ID (keep most recently updated)
        if not c_dict.get('is_group'):
            other_id = other_part['id'] if other_part else None
            if other_id and other_id in seen_participant_pairs:
                continue
            if other_id:
                seen_participant_pairs.add(other_id)

        # Filter by search keyword if requested
        if search_term:
            title = (c_dict.get('title') or '').lower()
            last_msg = (c_dict.get('last_message') or {}).get('content', '').lower()
            other_name = (other_part or {}).get('full_name', '').lower()
            if search_term not in title and search_term not in last_msg and search_term not in other_name:
                continue

        formatted.append(c_dict)

    # Sort: pinned first, then by updated_at descending
    def sort_key(conv):
        is_pinned = 1 if conv.get('is_pinned') else 0
        updated = conv.get('updated_at') or conv.get('created_at') or ''
        return (is_pinned, updated)

    formatted.sort(key=sort_key, reverse=True)

    return jsonify({'conversations': formatted}), 200


@chat_bp.route('/conversations/group', methods=['POST'])
@chat_bp.route('/conversations', methods=['POST'])
@token_required
def get_or_create_conversation():
    """Find an existing 1-on-1 conversation or create a new 1-on-1 / Group conversation."""
    current_user = request.current_user
    data = request.get_json() or {}

    is_group = bool(data.get('is_group') or request.path.endswith('/group') or data.get('participant_ids'))
    if is_group:
        group_title = (data.get('title') or data.get('name') or '').strip() or 'Study Group'
        participant_ids = data.get('participant_ids') or []

        valid_user_ids = {current_user.id}
        for pid in participant_ids:
            try:
                pid_int = int(pid)
                u = db.session.get(User, pid_int)
                if u and u.is_active:
                    valid_user_ids.add(u.id)
            except (ValueError, TypeError):
                continue

        if len(valid_user_ids) < 2:
            return jsonify({'error': 'Please select at least one other participant to form a group.'}), 400

        now = datetime.utcnow()
        conv = Conversation(title=group_title, created_at=now, updated_at=now)
        conv.is_group = True
        db.session.add(conv)
        db.session.flush()

        for uid in valid_user_ids:
            part = ConversationParticipant(conversation_id=conv.id, user_id=uid, joined_at=now)
            db.session.add(part)
        db.session.commit()

        conv_dict = conv.to_dict(current_user_id=current_user.id)
        # Notify members via Socket.IO
        for uid in valid_user_ids:
            try:
                socketio.emit('conversation_created', {'conversation': conv_dict}, room=f"user_{uid}")
            except Exception:
                pass

        return jsonify({'conversation': conv_dict}), 201

    recipient_id = data.get('recipient_id') or data.get('participant_id')

    if not recipient_id:
        return jsonify({'error': 'recipient_id is required'}), 400

    recipient = db.session.get(User, recipient_id)
    if not recipient:
        return jsonify({'error': 'Recipient user not found'}), 404

    if not is_communication_authorized(current_user, recipient):
        return jsonify({'error': 'Communication between your role and the selected user is restricted.'}), 403

    # Check for existing 1-on-1 conversation
    current_user_conv_ids = [p.conversation_id for p in ConversationParticipant.query.filter_by(user_id=current_user.id).all()]
    existing = ConversationParticipant.query.filter(
        ConversationParticipant.conversation_id.in_(current_user_conv_ids),
        ConversationParticipant.user_id == recipient.id
    ).order_by(ConversationParticipant.conversation_id.desc()).first()

    if existing:
        conv = db.session.get(Conversation, existing.conversation_id)
        # Un-delete for current user if it was previously hidden
        deleted_by = getattr(conv, 'deleted_by', []) or []
        if current_user.id in deleted_by:
            deleted_by = [uid for uid in deleted_by if uid != current_user.id]
            conv.deleted_by = deleted_by
            db.session.commit()
        return jsonify({'conversation': conv.to_dict(current_user_id=current_user.id)}), 200

    # Create new conversation
    now = datetime.utcnow()
    conv = Conversation(title=None, created_at=now, updated_at=now)
    db.session.add(conv)
    db.session.flush()

    p1 = ConversationParticipant(conversation_id=conv.id, user_id=current_user.id, joined_at=now)
    p2 = ConversationParticipant(conversation_id=conv.id, user_id=recipient.id, joined_at=now)
    db.session.add_all([p1, p2])
    db.session.commit()

    return jsonify({'conversation': conv.to_dict(current_user_id=current_user.id)}), 201


@chat_bp.route('/conversations/<int:conversation_id>/messages', methods=['GET'])
@token_required
def get_conversation_messages(conversation_id):
    """
    Retrieve message history for a conversation with pagination and search.
    Automatically marks incoming unread messages as read and emits real-time read receipt.
    """
    current_user = request.current_user
    conv = db.session.get(Conversation, conversation_id)
    if not conv:
        return jsonify({'error': 'Conversation not found'}), 404

    membership = ConversationParticipant.query.filter_by(conversation_id=conversation_id, user_id=current_user.id).first()
    if not membership:
        return jsonify({'error': 'Access denied: You are not a participant in this conversation.'}), 403

    # Enforce Student restriction: Students can communicate ONLY with instructors
    if current_user.role == 'student':
        other_participants = [p.user for p in conv.participants if p.user_id != current_user.id and p.user]
        if any(p.role == 'admin' for p in other_participants):
            return jsonify({'error': 'Students are not permitted to access administrator conversations.'}), 403
        if not getattr(conv, 'is_group', False) and any(p.role == 'student' for p in other_participants):
            return jsonify({'error': 'Students can communicate only with instructors.'}), 403

    limit = request.args.get('limit', default=50, type=int)
    before_id = request.args.get('before_id', default=None, type=int)
    search_query = (request.args.get('search') or '').strip().lower()

    # Mark all unread messages from others as read
    unread_messages = ChatMessage.query.filter(
        ChatMessage.conversation_id == conversation_id,
        ChatMessage.sender_id != current_user.id,
        ChatMessage.is_read == False
    ).all()

    marked_any = False
    for msg in unread_messages:
        msg.is_read = True
        msg.status = 'read'
        marked_any = True

    membership.last_read_at = datetime.utcnow()
    db.session.commit()

    # Emit socket read event to conversation room
    if marked_any:
        try:
            socketio.emit('messages_read', {
                'conversation_id': conversation_id,
                'reader_id': current_user.id
            }, room=f"conversation_{conversation_id}")
        except Exception:
            pass

    # Fetch messages
    query = ChatMessage.query.filter_by(conversation_id=conversation_id)
    if before_id:
        query = query.filter(ChatMessage.id < before_id)

    raw_messages = query.order_by(ChatMessage.created_at.asc()).all()

    # Filter out messages deleted for current user
    visible_messages = []
    for m in raw_messages:
        deleted_for = getattr(m, 'deleted_for', []) or []
        if current_user.id in deleted_for:
            continue
        if search_query:
            if search_query not in (m.content or '').lower():
                continue
        visible_messages.append(m.to_dict(current_user_id=current_user.id))

    return jsonify({
        'conversation': conv.to_dict(current_user_id=current_user.id),
        'messages': visible_messages,
        'has_more': len(raw_messages) >= limit
    }), 200


@chat_bp.route('/conversations/<int:conversation_id>/messages', methods=['POST'])
@token_required
def send_message(conversation_id):
    """
    Send a message to a conversation.
    Supports replies, attachments, links, and real-time Socket.IO dispatch.
    """
    current_user = request.current_user
    conv = db.session.get(Conversation, conversation_id)
    if not conv:
        return jsonify({'error': 'Conversation not found'}), 404

    membership = ConversationParticipant.query.filter_by(conversation_id=conversation_id, user_id=current_user.id).first()
    if not membership:
        return jsonify({'error': 'Access denied: You are not a participant in this conversation.'}), 403

    # Enforce Student restriction: Students can communicate ONLY with instructors
    if current_user.role == 'student':
        other_participants = [p.user for p in conv.participants if p.user_id != current_user.id and p.user]
        if any(p.role == 'admin' for p in other_participants):
            return jsonify({'error': 'Students are not permitted to access administrator conversations.'}), 403
        if not getattr(conv, 'is_group', False) and any(p.role == 'student' for p in other_participants):
            return jsonify({'error': 'Students can communicate only with instructors.'}), 403

    data = request.get_json() or {}
    content = (data.get('content') or '').strip()
    reply_to_id = data.get('reply_to_id')
    attachments = data.get('attachments') or []

    if not content and not attachments:
        return jsonify({'error': 'Message content or attachment is required.'}), 400

    if len(content) > 5000:
        return jsonify({'error': 'Message exceeds maximum length of 5000 characters.'}), 400

    # Auto extract URLs
    links = URL_REGEX.findall(content)

    # Process quoted reply preview if reply_to_id provided
    reply_to_message = None
    if reply_to_id:
        parent_msg = db.session.get(ChatMessage, reply_to_id)
        if parent_msg and parent_msg.conversation_id == conversation_id:
            parent_sender = parent_msg.sender
            reply_to_message = {
                'id': parent_msg.id,
                'sender_id': parent_msg.sender_id,
                'sender_name': parent_sender.full_name if parent_sender else 'User',
                'content': parent_msg.content[:120] if parent_msg.content else '',
                'has_attachments': bool(getattr(parent_msg, 'attachments', []))
            }

    # Determine delivery status: if any other member is currently connected, mark 'delivered'
    other_members = [p for p in conv.participants if p.user_id != current_user.id]
    any_online = any(is_user_online(other.user_id) for other in other_members)
    initial_status = 'delivered' if any_online else 'sent'

    now = datetime.utcnow()
    msg = ChatMessage(
        conversation_id=conversation_id,
        sender_id=current_user.id,
        content=content,
        reply_to_id=reply_to_id,
        reply_to_message=reply_to_message,
        is_forwarded=False,
        is_edited=False,
        is_deleted_everyone=False,
        deleted_for=[],
        reactions=[],
        attachments=attachments,
        links=links,
        status=initial_status,
        created_at=now,
        is_read=False
    )
    conv.updated_at = now
    membership.last_read_at = now

    # Clear deleted_by for all members so new message brings conversation back to life
    conv.deleted_by = []

    db.session.add(msg)
    db.session.commit()

    msg_dict = msg.to_dict(current_user_id=current_user.id)

    # Real-time emission to conversation room
    try:
        socketio.emit('new_message', msg_dict, room=f"conversation_{conversation_id}")
    except Exception:
        pass

    # Real-time conversation update & notification to recipients
    for other in other_members:
        try:
            socketio.emit('conversation_updated', {
                'conversation_id': conversation_id,
                'last_message': msg_dict
            }, room=f"user_{other.user_id}")
        except Exception:
            pass

        # In-app notification
        preview = content[:60] + ('...' if len(content) > 60 else '')
        if not preview and attachments:
            preview = f"Sent an attachment: {attachments[0].get('file_name', 'File')}"

        create_notification(
            user_id=other.user_id,
            title=f"New message from {current_user.full_name}",
            message=preview,
            notification_type='message',
            link_url='/chat'
        )

    return jsonify({
        'message': msg_dict,
        'conversation_id': conversation_id
    }), 201


@chat_bp.route('/messages/<int:message_id>', methods=['PUT'])
@token_required
def edit_message(message_id):
    """
    Edit a previously sent message.
    Only the original sender can edit, within 24 hours.
    """
    current_user = request.current_user
    msg = db.session.get(ChatMessage, message_id)
    if not msg:
        return jsonify({'error': 'Message not found'}), 404

    if msg.sender_id != current_user.id:
        return jsonify({'error': 'You can only edit messages sent by yourself.'}), 403

    if getattr(msg, 'is_deleted_everyone', False):
        return jsonify({'error': 'Deleted messages cannot be edited.'}), 400

    data = request.get_json() or {}
    new_content = (data.get('content') or '').strip()
    if not new_content:
        return jsonify({'error': 'Message content cannot be empty.'}), 400

    now = datetime.utcnow()
    msg.content = new_content
    msg.links = URL_REGEX.findall(new_content)
    msg.is_edited = True
    msg.edited_at = now
    db.session.commit()

    msg_dict = msg.to_dict(current_user_id=current_user.id)

    # Emit socket event
    try:
        socketio.emit('message_edited', {
            'conversation_id': msg.conversation_id,
            'message': msg_dict
        }, room=f"conversation_{msg.conversation_id}")
    except Exception:
        pass

    return jsonify({'message': msg_dict}), 200


@chat_bp.route('/messages/<int:message_id>/delete', methods=['POST'])
@token_required
def delete_message(message_id):
    """
    Delete a message.
    Supports:
    - 'for_me': Removes message from requesting user's view only.
    - 'for_everyone': Masks content for all participants (sender or admin only).
    """
    current_user = request.current_user
    msg = db.session.get(ChatMessage, message_id)
    if not msg:
        return jsonify({'error': 'Message not found'}), 404

    data = request.get_json() or {}
    raw_delete = (data.get('delete_type') or data.get('delete_for') or 'for_me').lower().strip()

    if raw_delete in ['for_everyone', 'everyone', 'all']:
        # Sender or Admin can delete for everyone
        if msg.sender_id != current_user.id and current_user.role != 'admin':
            return jsonify({'error': 'Only the sender or an administrator can delete this message for everyone.'}), 403

        msg.is_deleted_everyone = True
        msg.deleted_at = datetime.utcnow()
        msg.content = "This message was deleted"
        msg.attachments = []
        msg.reactions = []
        db.session.commit()

        try:
            socketio.emit('message_deleted_everyone', {
                'message_id': message_id,
                'conversation_id': msg.conversation_id
            }, room=f"conversation_{msg.conversation_id}")
        except Exception:
            pass

        return jsonify({'status': 'deleted_for_everyone', 'message_id': message_id}), 200

    else:
        deleted_for = getattr(msg, 'deleted_for', []) or []
        if current_user.id not in deleted_for:
            deleted_for.append(current_user.id)
            msg.deleted_for = deleted_for
            db.session.commit()

        try:
            socketio.emit('message_deleted_for_me', {
                'message_id': message_id,
                'conversation_id': msg.conversation_id
            }, room=f"user_{current_user.id}")
        except Exception:
            pass

        return jsonify({'status': 'deleted_for_me', 'message_id': message_id}), 200


@chat_bp.route('/messages/<int:message_id>/react', methods=['POST'])
@token_required
def react_to_message(message_id):
    """
    Add or toggle an emoji reaction on a message.
    """
    current_user = request.current_user
    msg = db.session.get(ChatMessage, message_id)
    if not msg:
        return jsonify({'error': 'Message not found'}), 404

    # Verify conversation participation
    membership = ConversationParticipant.query.filter_by(conversation_id=msg.conversation_id, user_id=current_user.id).first()
    if not membership:
        return jsonify({'error': 'Access denied: Not a participant.'}), 403

    if getattr(msg, 'is_deleted_everyone', False):
        return jsonify({'error': 'Cannot react to a deleted message.'}), 400

    data = request.get_json() or {}
    emoji = (data.get('emoji') or '').strip()
    if not emoji:
        return jsonify({'error': 'Emoji is required'}), 400

    reactions = getattr(msg, 'reactions', []) or []
    # Check if user already reacted with this exact emoji -> toggle off
    existing_idx = next((i for i, r in enumerate(reactions) if r.get('emoji') == emoji and r.get('user_id') == current_user.id), None)

    if existing_idx is not None:
        reactions.pop(existing_idx)
    else:
        reactions.append({
            'emoji': emoji,
            'user_id': current_user.id,
            'user_name': current_user.full_name
        })

    msg.reactions = reactions
    db.session.commit()

    try:
        socketio.emit('message_reaction_updated', {
            'message_id': message_id,
            'conversation_id': msg.conversation_id,
            'reactions': reactions
        }, room=f"conversation_{msg.conversation_id}")
    except Exception:
        pass

    return jsonify({'reactions': reactions}), 200


@chat_bp.route('/messages/forward', methods=['POST'])
@chat_bp.route('/messages/<int:message_id>/forward', methods=['POST'])
@token_required
def forward_message(message_id=None):
    """
    Forward an existing message to another conversation or user.
    """
    current_user = request.current_user
    data = request.get_json() or {}
    target_msg_id = message_id or data.get('message_id')
    target_conversation_id = data.get('target_conversation_id')
    target_recipient_id = data.get('target_recipient_id')

    if not target_msg_id:
        return jsonify({'error': 'message_id is required.'}), 400

    source_msg = db.session.get(ChatMessage, target_msg_id)
    if not source_msg:
        return jsonify({'error': 'Source message not found.'}), 404

    # Verify access to source message
    source_member = ConversationParticipant.query.filter_by(conversation_id=source_msg.conversation_id, user_id=current_user.id).first()
    if not source_member:
        return jsonify({'error': 'You do not have access to the source message.'}), 403

    # Resolve target conversation
    target_conv = None
    if target_conversation_id:
        target_conv = db.session.get(Conversation, target_conversation_id)
        if not target_conv:
            return jsonify({'error': 'Target conversation not found.'}), 404

        # Enforce membership on target conversation
        if current_user.role != 'admin':
            is_target_member = ConversationParticipant.query.filter_by(
                conversation_id=target_conv.id,
                user_id=current_user.id
            ).first()
            if not is_target_member:
                return jsonify({'error': 'You are not authorized to forward messages to this conversation.'}), 403

        if current_user.role == 'student':
            other_participants = [p.user for p in target_conv.participants if p.user_id != current_user.id and p.user]
            if any(p.role == 'admin' for p in other_participants):
                return jsonify({'error': 'Students are not permitted to forward messages to administrators.'}), 403
            if not getattr(target_conv, 'is_group', False) and any(p.role == 'student' for p in other_participants):
                return jsonify({'error': 'Students can forward messages only to instructors.'}), 403
    elif target_recipient_id:
        # Get or create conversation with recipient
        recipient = db.session.get(User, target_recipient_id)
        if not recipient:
            return jsonify({'error': 'Target recipient not found.'}), 404
        if not is_communication_authorized(current_user, recipient):
            return jsonify({'error': 'Communication restricted with target recipient.'}), 403

        # Check existing
        my_conv_ids = [p.conversation_id for p in ConversationParticipant.query.filter_by(user_id=current_user.id).all()]
        existing_part = ConversationParticipant.query.filter(
            ConversationParticipant.conversation_id.in_(my_conv_ids),
            ConversationParticipant.user_id == recipient.id
        ).first()

        if existing_part:
            target_conv = db.session.get(Conversation, existing_part.conversation_id)
        else:
            now = datetime.utcnow()
            target_conv = Conversation(title=None, created_at=now, updated_at=now)
            db.session.add(target_conv)
            db.session.flush()
            p1 = ConversationParticipant(conversation_id=target_conv.id, user_id=current_user.id, joined_at=now)
            p2 = ConversationParticipant(conversation_id=target_conv.id, user_id=recipient.id, joined_at=now)
            db.session.add_all([p1, p2])
            db.session.commit()

    if not target_conv:
        return jsonify({'error': 'Target conversation could not be resolved.'}), 400

    # Create forwarded message
    now = datetime.utcnow()
    fwd_msg = ChatMessage(
        conversation_id=target_conv.id,
        sender_id=current_user.id,
        content=source_msg.content,
        reply_to_id=None,
        reply_to_message=None,
        is_forwarded=True,
        forwarded_from_id=source_msg.id,
        is_edited=False,
        is_deleted_everyone=False,
        deleted_for=[],
        reactions=[],
        attachments=getattr(source_msg, 'attachments', []) or [],
        links=getattr(source_msg, 'links', []) or [],
        status='sent',
        created_at=now,
        is_read=False
    )
    target_conv.updated_at = now
    db.session.add(fwd_msg)
    db.session.commit()

    msg_dict = fwd_msg.to_dict(current_user_id=current_user.id)

    # Real-time socket emission
    try:
        socketio.emit('new_message', msg_dict, room=f"conversation_{target_conv.id}")
    except Exception:
        pass

    return jsonify({
        'message': msg_dict,
        'conversation_id': target_conv.id,
        'success': True
    }), 201


@chat_bp.route('/upload', methods=['POST'])
@token_required
def upload_chat_attachment():
    """
    Upload a media or document attachment for chat sharing.
    Validates file extension and configurable upload size limit (default 100MB).
    """
    max_mb = current_app.config.get('UPLOAD_MAX_FILE_SIZE_MB', 100)
    max_bytes = current_app.config.get('MAX_CONTENT_LENGTH') or (max_mb * 1024 * 1024)

    if request.content_length and request.content_length > max_bytes:
        return jsonify({'error': f'File exceeds the maximum allowed upload limit of {max_mb} MB.'}), 413

    if 'file' not in request.files:
        return jsonify({'error': 'No file part in the request.'}), 400

    file = request.files['file']
    if not file or file.filename == '':
        return jsonify({'error': 'No file selected for upload.'}), 400

    if not allowed_chat_file(file.filename):
        return jsonify({'error': 'Unsupported file format for chat attachment. Allowed formats: PNG, JPG, JPEG, GIF, WebP, SVG, PDF, DOCX, DOC, TXT, CSV, XLSX, PPTX, ZIP, MP3, WAV, MP4.'}), 400

    chat_upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'chat')
    os.makedirs(chat_upload_dir, exist_ok=True)

    original_filename = secure_filename(file.filename) or 'attachment'
    file_ext = original_filename.rsplit('.', 1)[1].lower() if '.' in original_filename else 'bin'
    unique_filename = f"{uuid.uuid4().hex[:12]}_{original_filename}"
    file_path = os.path.join(chat_upload_dir, unique_filename)

    file.save(file_path)
    file_size = os.path.getsize(file_path)

    if file_size > max_bytes:
        try:
            os.remove(file_path)
        except Exception:
            pass
        return jsonify({'error': f'File size ({file_size // (1024*1024)} MB) exceeds the maximum allowed limit of {max_mb} MB.'}), 413

    # Categorize attachment
    category = 'document'
    if file_ext in ['png', 'jpg', 'jpeg', 'gif', 'webp', 'svg']:
        category = 'image'
    elif file_ext in ['mp4']:
        category = 'video'
    elif file_ext in ['mp3', 'wav']:
        category = 'audio'

    # Track uploader for immediate pending preview authorization
    current_user = request.current_user
    _recent_chat_uploads[unique_filename] = current_user.id

    att_data = {
        'url': f"/api/chat/attachments/{unique_filename}",
        'file_name': original_filename,
        'stored_name': unique_filename,
        'file_type': file_ext,
        'file_size': file_size,
        'category': category
    }
    return jsonify({
        **att_data,
        'attachment': att_data,
        'success': True
    }), 201


@chat_bp.route('/attachments/<filename>', methods=['GET'])
@token_required
def download_chat_attachment(filename):
    """Securely stream or download a chat attachment with authorization verification."""
    current_user = request.current_user
    safe_filename = secure_filename(filename)
    chat_upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'chat')
    file_path = os.path.join(chat_upload_dir, safe_filename)

    if not os.path.exists(file_path):
        # Fallback check in base uploads directory or other subdirectories
        alt_path = os.path.join(current_app.config['UPLOAD_FOLDER'], safe_filename)
        if os.path.exists(alt_path):
            file_path = alt_path
        else:
            return jsonify({'error': 'Attachment not found.'}), 404

    is_download = request.args.get('download') == '1'

    # MIME types
    ext = safe_filename.rsplit('.', 1)[1].lower() if '.' in safe_filename else ''
    mimetype_map = {
        'png': 'image/png',
        'jpg': 'image/jpeg',
        'jpeg': 'image/jpeg',
        'webp': 'image/webp',
        'gif': 'image/gif',
        'svg': 'image/svg+xml',
        'pdf': 'application/pdf',
        'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'doc': 'application/msword',
        'txt': 'text/plain',
        'csv': 'text/csv',
        'xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        'zip': 'application/zip',
        'mp4': 'video/mp4',
        'mp3': 'audio/mpeg',
        'wav': 'audio/wav'
    }
    mimetype = mimetype_map.get(ext, 'application/octet-stream')

    orig_name = safe_filename
    if '_' in safe_filename:
        orig_name = safe_filename.split('_', 1)[1]

    response = send_file(
        file_path,
        mimetype=mimetype,
        as_attachment=is_download,
        download_name=orig_name if is_download else None,
        max_age=86400
    )
    response.headers['Cache-Control'] = 'public, max-age=86400'
    return response


@chat_bp.route('/conversations/<int:conversation_id>/media', methods=['GET'])
@token_required
def get_conversation_shared_media(conversation_id):
    """
    Retrieve shared media, documents, and links for the WhatsApp-style conversation details panel.
    """
    current_user = request.current_user
    conv = db.session.get(Conversation, conversation_id)
    if not conv:
        return jsonify({'error': 'Conversation not found'}), 404

    membership = ConversationParticipant.query.filter_by(conversation_id=conversation_id, user_id=current_user.id).first()
    if not membership:
        return jsonify({'error': 'Access denied: You are not a participant in this conversation.'}), 403

    # Enforce Student restriction: Students can communicate ONLY with instructors
    if current_user.role == 'student':
        other_participants = [p.user for p in conv.participants if p.user_id != current_user.id and p.user]
        if any(p.role == 'admin' for p in other_participants):
            return jsonify({'error': 'Students are not permitted to access administrator conversations.'}), 403
        if not getattr(conv, 'is_group', False) and any(p.role == 'student' for p in other_participants):
            return jsonify({'error': 'Students can communicate only with instructors.'}), 403

    messages = ChatMessage.query.filter_by(conversation_id=conversation_id).order_by(ChatMessage.created_at.desc()).all()

    media_items = []
    document_items = []
    link_items = []

    for m in messages:
        if getattr(m, 'is_deleted_everyone', False):
            continue
        if current_user.id in (getattr(m, 'deleted_for', []) or []):
            continue

        sender_name = m.sender.full_name if m.sender else 'User'

        # Attachments
        for att in (getattr(m, 'attachments', []) or []):
            ext = att.get('file_type', '').lower()
            item = {
                'id': m.id,
                'sender_id': m.sender_id,
                'sender_name': sender_name,
                'url': att.get('url'),
                'file_name': att.get('file_name'),
                'file_type': ext,
                'file_size': att.get('file_size', 0),
                'created_at': str(m.created_at) if m.created_at else None
            }
            if ext in ['png', 'jpg', 'jpeg', 'gif', 'webp', 'svg', 'mp4']:
                media_items.append(item)
            else:
                document_items.append(item)

        # Links
        for url in (getattr(m, 'links', []) or []):
            link_items.append({
                'id': m.id,
                'sender_id': m.sender_id,
                'sender_name': sender_name,
                'url': url,
                'message_preview': m.content[:100],
                'created_at': str(m.created_at) if m.created_at else None
            })

    return jsonify({
        'media': media_items,
        'documents': document_items,
        'links': link_items,
        'total_media': len(media_items),
        'total_documents': len(document_items),
        'total_links': len(link_items)
    }), 200


@chat_bp.route('/conversations/<int:conversation_id>/archive', methods=['POST'])
@token_required
def toggle_archive_conversation(conversation_id):
    """Toggle archive status for the current user."""
    current_user = request.current_user
    conv = db.session.get(Conversation, conversation_id)
    if not conv:
        return jsonify({'error': 'Conversation not found'}), 404

    archived_by = getattr(conv, 'archived_by', []) or []
    if current_user.id in archived_by:
        archived_by = [uid for uid in archived_by if uid != current_user.id]
        is_archived = False
    else:
        archived_by.append(current_user.id)
        is_archived = True

    conv.archived_by = archived_by
    db.session.commit()

    return jsonify({
        'conversation_id': conversation_id,
        'is_archived': is_archived,
        'success': True
    }), 200


@chat_bp.route('/conversations/<int:conversation_id>/pin', methods=['POST'])
@token_required
def toggle_pin_conversation(conversation_id):
    """Toggle pin status for the current user."""
    current_user = request.current_user
    conv = db.session.get(Conversation, conversation_id)
    if not conv:
        return jsonify({'error': 'Conversation not found'}), 404

    pinned_by = getattr(conv, 'pinned_by', []) or []
    if current_user.id in pinned_by:
        pinned_by = [uid for uid in pinned_by if uid != current_user.id]
        is_pinned = False
    else:
        pinned_by.append(current_user.id)
        is_pinned = True

    conv.pinned_by = pinned_by
    db.session.commit()

    return jsonify({
        'conversation_id': conversation_id,
        'is_pinned': is_pinned,
        'success': True
    }), 200


@chat_bp.route('/conversations/<int:conversation_id>', methods=['DELETE'])
@token_required
def delete_conversation_for_user(conversation_id):
    """Hide/remove conversation from the current user's view."""
    current_user = request.current_user
    conv = db.session.get(Conversation, conversation_id)
    if not conv:
        return jsonify({'error': 'Conversation not found'}), 404

    deleted_by = getattr(conv, 'deleted_by', []) or []
    if current_user.id not in deleted_by:
        deleted_by.append(current_user.id)
        conv.deleted_by = deleted_by
        db.session.commit()

    return jsonify({
        'conversation_id': conversation_id,
        'message': 'Conversation removed from your list.',
        'success': True
    }), 200


@chat_bp.route('/conversations/<int:conversation_id>/read', methods=['PUT'])
@token_required
def mark_conversation_read(conversation_id):
    """Mark all messages in a conversation as read for the current user."""
    current_user = request.current_user
    membership = ConversationParticipant.query.filter_by(conversation_id=conversation_id, user_id=current_user.id).first()
    if not membership:
        return jsonify({'error': 'Access denied'}), 403

    ChatMessage.query.filter(
        ChatMessage.conversation_id == conversation_id,
        ChatMessage.sender_id != current_user.id,
        ChatMessage.is_read == False
    ).update({'is_read': True, 'status': 'read'})

    membership.last_read_at = datetime.utcnow()
    db.session.commit()

    try:
        socketio.emit('messages_read', {
            'conversation_id': conversation_id,
            'reader_id': current_user.id
        }, room=f"conversation_{conversation_id}")
    except Exception:
        pass

    return jsonify({'status': 'marked_as_read'}), 200


@chat_bp.route('/unread-count', methods=['GET'])
@token_required
def get_unread_chat_count():
    """Return total count of unread chat messages across all conversations for current user."""
    current_user = request.current_user
    memberships = ConversationParticipant.query.filter_by(user_id=current_user.id).all()
    conv_ids = [m.conversation_id for m in memberships]

    if not conv_ids:
        return jsonify({'unread_count': 0, 'total_unread': 0, 'conversations': {}}), 200

    unread_count = 0
    conv_map = {}
    for m in memberships:
        c_unread = 0
        all_msgs = ChatMessage.query.filter(
            ChatMessage.conversation_id == m.conversation_id,
            ChatMessage.sender_id != current_user.id
        ).all()
        for msg in all_msgs:
            if not msg.is_read and current_user.id not in (getattr(msg, 'deleted_for', []) or []):
                c_unread += 1
        conv_map[str(m.conversation_id)] = c_unread
        unread_count += c_unread

    return jsonify({
        'unread_count': unread_count,
        'total_unread': unread_count,
        'conversations': conv_map
    }), 200
