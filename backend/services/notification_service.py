from datetime import datetime, timedelta
import logging
from backend.extensions import db, socketio
from backend.models.chat_notification import Notification

logger = logging.getLogger(__name__)


def create_notification(user_id, title, message, notification_type='system', link_url=None):
    """
    Creates a persistent database-backed notification and delivers it via real-time WebSocket.
    Implements a 30-second idempotency window to prevent duplicate notifications from
    rapid event fires or page reloads.
    """
    try:
        # Idempotency check: prevent duplicate notifications
        recent_threshold = datetime.utcnow() - timedelta(seconds=30)
        recent_duplicate = Notification.query.filter(
            Notification.user_id == user_id,
            Notification.title == title,
            Notification.message == message,
            Notification.created_at >= recent_threshold
        ).first()

        if recent_duplicate:
            logger.info(f"Suppressed duplicate notification for user {user_id}: '{title}'")
            return recent_duplicate

        notification = Notification(
            user_id=user_id,
            title=title,
            message=message,
            notification_type=notification_type,
            link_url=link_url
        )
        db.session.add(notification)
        db.session.commit()

        # Unread count for recipient
        unread_count = Notification.query.filter_by(user_id=user_id, is_read=False).count()

        # Emit real-time WebSocket event to the user's private channel
        try:
            payload = notification.to_dict()
            socketio.emit(
                'notification',
                {'notification': payload, 'unread_count': unread_count},
                room=f"user_{user_id}"
            )
        except Exception as ws_err:
            logger.debug(f"SocketIO notification delivery skipped: {ws_err}")

        return notification
    except Exception as e:
        logger.error(f"Failed to create notification for user {user_id}: {e}")
        db.session.rollback()
        return None

