from datetime import datetime
from backend.extensions import db

class ConversationParticipant(db.Model):
    __tablename__ = 'conversation_participants'

    @property
    def user(self):
        from backend.models.user import User
        return User.query.get(self.user_id)

    @property
    def conversation(self):
        return Conversation.query.get(self.conversation_id)


class Conversation(db.Model):
    __tablename__ = 'conversations'

    @property
    def participants(self):
        return ConversationParticipant.query.filter_by(conversation_id=self.id).all()

    @property
    def messages(self):
        return ChatMessage.query.filter_by(conversation_id=self.id)

    def to_dict(self, current_user_id=None):
        parts = self.participants
        other_participants = [p.user.to_dict() for p in parts if p.user and p.user_id != current_user_id]
        if not other_participants and parts:
            other_participants = [p.user.to_dict() for p in parts if p.user]

        last_message = self.messages.order_by(ChatMessage.created_at.desc()).first()

        unread_count = 0
        if current_user_id:
            membership = next((p for p in parts if p.user_id == current_user_id), None)
            all_msgs = self.messages.all()
            if membership and membership.last_read_at:
                unread_count = sum(
                    1 for m in all_msgs
                    if m.sender_id != current_user_id
                    and str(m.created_at) > str(membership.last_read_at)
                    and current_user_id not in (getattr(m, 'deleted_for', []) or [])
                )
            elif membership:
                unread_count = sum(
                    1 for m in all_msgs
                    if m.sender_id != current_user_id
                    and current_user_id not in (getattr(m, 'deleted_for', []) or [])
                )

        archived_by = getattr(self, 'archived_by', []) or []
        pinned_by = getattr(self, 'pinned_by', []) or []
        deleted_by = getattr(self, 'deleted_by', []) or []
        is_group = bool(getattr(self, 'is_group', False) or (self.title and len(parts) > 2) or (getattr(self, 'is_group', None) is True))

        return {
            'id': self.id,
            'title': self.title or (other_participants[0]['full_name'] if other_participants else 'Conversation'),
            'other_participant': other_participants[0] if other_participants else None,
            'participants': [p.user.to_dict() for p in parts if p.user],
            'last_message': last_message.to_dict(current_user_id=current_user_id) if last_message else None,
            'unread_count': unread_count,
            'is_group': is_group,
            'is_archived': bool(current_user_id and current_user_id in archived_by),
            'is_pinned': bool(current_user_id and current_user_id in pinned_by),
            'is_deleted': bool(current_user_id and current_user_id in deleted_by),
            'updated_at': str(self.updated_at) if self.updated_at else None,
            'created_at': str(self.created_at) if self.created_at else None
        }


class ChatMessage(db.Model):
    __tablename__ = 'chat_messages'

    def __init__(self, **kwargs):
        if 'is_read' not in kwargs:
            kwargs['is_read'] = False
        if 'deleted_for' not in kwargs:
            kwargs['deleted_for'] = []
        if 'reactions' not in kwargs:
            kwargs['reactions'] = []
        if 'attachments' not in kwargs:
            kwargs['attachments'] = []
        if 'links' not in kwargs:
            kwargs['links'] = []
        if 'status' not in kwargs:
            kwargs['status'] = 'sent'
        super().__init__(**kwargs)

    @property
    def sender(self):
        from backend.models.user import User
        return User.query.get(self.sender_id)

    @property
    def conversation(self):
        return Conversation.query.get(self.conversation_id)

    def to_dict(self, current_user_id=None):
        s = self.sender
        is_deleted_everyone = bool(getattr(self, 'is_deleted_everyone', False))

        content = "This message was deleted" if is_deleted_everyone else (self.content or '')
        attachments = [] if is_deleted_everyone else (getattr(self, 'attachments', []) or [])
        reactions = [] if is_deleted_everyone else (getattr(self, 'reactions', []) or [])
        links = [] if is_deleted_everyone else (getattr(self, 'links', []) or [])

        return {
            'id': self.id,
            'conversation_id': self.conversation_id,
            'sender_id': self.sender_id,
            'sender_name': s.full_name if s else 'User',
            'sender_role': s.role if s else None,
            'sender_avatar': getattr(s, 'avatar_url', None) if s else None,
            'content': content,
            'is_read': bool(self.is_read),
            'status': getattr(self, 'status', 'read' if self.is_read else 'sent'),
            'reply_to_id': getattr(self, 'reply_to_id', None),
            'reply_to_message': getattr(self, 'reply_to_message', None),
            'reply_to': getattr(self, 'reply_to_message', None),
            'is_forwarded': bool(getattr(self, 'is_forwarded', False)),
            'forwarded_from_id': getattr(self, 'forwarded_from_id', None),
            'is_edited': bool(getattr(self, 'is_edited', False)),
            'edited_at': str(self.edited_at) if getattr(self, 'edited_at', None) else None,
            'is_deleted_everyone': is_deleted_everyone,
            'deleted_for': getattr(self, 'deleted_for', []) or [],
            'reactions': reactions,
            'attachments': attachments,
            'links': links,
            'created_at': str(self.created_at) if self.created_at else None
        }


class Notification(db.Model):
    __tablename__ = 'notifications'

    def __init__(self, **kwargs):
        if 'is_read' not in kwargs:
            kwargs['is_read'] = False
        super().__init__(**kwargs)

    @property
    def recipient(self):
        from backend.models.user import User
        return User.query.get(self.user_id)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'title': self.title,
            'message': self.message,
            'notification_type': self.notification_type or 'system',
            'link_url': self.link_url,
            'is_read': bool(self.is_read),
            'created_at': str(self.created_at) if self.created_at else None
        }
