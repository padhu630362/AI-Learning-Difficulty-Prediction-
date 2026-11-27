from flask import Blueprint, request, jsonify
from backend.extensions import db, socketio
from backend.models.chat_notification import Notification
from backend.utils.decorators import token_required

notifications_bp = Blueprint('notifications', __name__)


@notifications_bp.route('', methods=['GET'])
@token_required
def list_notifications():
    """Retrieve notifications for the authenticated user."""
    current_user = request.current_user
    unread_only = request.args.get('unread_only', 'false').lower() == 'true'
    limit = min(request.args.get('limit', 50, type=int), 100)

    query = Notification.query.filter_by(user_id=current_user.id)
    if unread_only:
        query = query.filter_by(is_read=False)

    notifications = query.order_by(Notification.created_at.desc()).limit(limit).all()
    unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()

    return jsonify({
        'notifications': [n.to_dict() for n in notifications],
        'unread_count': unread_count
    }), 200


@notifications_bp.route('/unread-count', methods=['GET'])
@token_required
def get_unread_count():
    """Lightweight endpoint to retrieve unread notification count for badge."""
    current_user = request.current_user
    unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    return jsonify({'unread_count': unread_count}), 200


@notifications_bp.route('/<int:notification_id>/read', methods=['PUT'])
@token_required
def mark_notification_read(notification_id):
    """Mark a single notification as read."""
    current_user = request.current_user
    notification = db.session.get(Notification, notification_id)

    if not notification:
        return jsonify({'error': 'Notification not found'}), 404

    if notification.user_id != current_user.id:
        return jsonify({'error': 'Access denied: You do not own this notification'}), 403

    notification.is_read = True
    db.session.commit()

    unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    return jsonify({
        'message': 'Notification marked as read',
        'notification': notification.to_dict(),
        'unread_count': unread_count
    }), 200


@notifications_bp.route('/mark-all-read', methods=['PUT'])
@token_required
def mark_all_read():
    """Mark all unread notifications as read for current user."""
    current_user = request.current_user
    Notification.query.filter_by(user_id=current_user.id, is_read=False).update({'is_read': True})
    db.session.commit()

    return jsonify({
        'message': 'All notifications marked as read',
        'unread_count': 0
    }), 200


@notifications_bp.route('/<int:notification_id>', methods=['DELETE'])
@token_required
def delete_notification(notification_id):
    """Delete a notification record."""
    current_user = request.current_user
    notification = db.session.get(Notification, notification_id)

    if not notification:
        return jsonify({'error': 'Notification not found'}), 404

    if notification.user_id != current_user.id:
        return jsonify({'error': 'Access denied'}), 403

    db.session.delete(notification)
    db.session.commit()

    unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    return jsonify({
        'message': 'Notification deleted',
        'unread_count': unread_count
    }), 200

