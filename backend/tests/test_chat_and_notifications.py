import pytest
from backend.extensions import db
from backend.models.user import User
from backend.models.chat_notification import Conversation, ConversationParticipant, ChatMessage, Notification
from backend.services.notification_service import create_notification


class TestDatabaseStatus:
    """Tests for the safe database health check endpoint."""

    def test_database_status_healthy(self, client):
        res = client.get('/api/database/status')
        assert res.status_code == 200
        data = res.get_json()
        assert data['status'] == 'healthy'
        assert data['database'] == 'connected'
        assert 'engine' in data
        assert 'latency_ms' in data
        assert 'metrics' in data
        assert 'users_count' in data['metrics']
        assert 'predictions_count' in data['metrics']


class TestChatAndMessaging:
    """Tests for real-time messaging, permissions, and history."""

    def test_get_contacts_role_filtered(self, client, tokens):
        # Student contacts
        res = client.get('/api/chat/contacts', headers={'Authorization': f"Bearer {tokens['student1']}"})
        assert res.status_code == 200
        contacts = res.get_json()['contacts']
        # Student should only see instructors and admins, not other students
        roles = {c['role'] for c in contacts}
        assert 'student' not in roles
        assert 'instructor' in roles or 'admin' in roles

    def test_conversation_lifecycle_and_authorization(self, client, tokens, users):
        student_headers = {'Authorization': f"Bearer {tokens['student1']}"}
        instructor_headers = {'Authorization': f"Bearer {tokens['instructor']}"}
        instructor2_headers = {'Authorization': f"Bearer {tokens['instructor2']}"}

        # 1. Student creates conversation with Instructor
        res = client.post('/api/chat/conversations', json={
            'recipient_id': users['instructor']['id']
        }, headers=student_headers)
        assert res.status_code in [200, 201]
        conv_id = res.get_json()['conversation']['id']

        # 2. Student sends a message
        msg_res = client.post(f"/api/chat/conversations/{conv_id}/messages", json={
            'content': 'Hello Professor, I have a question regarding dynamic programming complexity.'
        }, headers=student_headers)
        assert msg_res.status_code == 201
        msg_data = msg_res.get_json()['message']
        assert msg_data['content'] == 'Hello Professor, I have a question regarding dynamic programming complexity.'
        assert msg_data['is_read'] is False

        # 3. Verify notification automatically generated for the instructor
        notif_res = client.get('/api/notifications', headers=instructor_headers)
        assert notif_res.status_code == 200
        notifs = notif_res.get_json()['notifications']
        assert any('New message from' in n['title'] for n in notifs)

        # 4. Instructor reads messages (marks as read)
        read_res = client.get(f"/api/chat/conversations/{conv_id}/messages", headers=instructor_headers)
        assert read_res.status_code == 200
        messages = read_res.get_json()['messages']
        assert len(messages) >= 1
        assert messages[-1]['is_read'] is True

        # 5. Instructor replies
        reply_res = client.post(f"/api/chat/conversations/{conv_id}/messages", json={
            'content': 'Certainly! Please review the subproblem recurrence relation.'
        }, headers=instructor_headers)
        assert reply_res.status_code == 201

        # 6. Unauthorized access: instructor2 is NOT a participant of this conversation
        forbidden_res = client.get(f"/api/chat/conversations/{conv_id}/messages", headers=instructor2_headers)
        assert forbidden_res.status_code == 403

        # Unauthorized message post by non-participant
        forbidden_send = client.post(f"/api/chat/conversations/{conv_id}/messages", json={
            'content': 'Intruder message'
        }, headers=instructor2_headers)
        assert forbidden_send.status_code == 403

        # 7. Empty message validation
        empty_res = client.post(f"/api/chat/conversations/{conv_id}/messages", json={
            'content': '   '
        }, headers=student_headers)
        assert empty_res.status_code == 400


class TestPersistentNotifications:
    """Tests for persistent notification delivery, unread count, and mark-as-read."""

    def test_notification_flow(self, app, client, tokens, users):
        user_id = users['student1']['id']
        headers = {'Authorization': f"Bearer {tokens['student1']}"}

        with app.app_context():
            # Create a persistent notification via service
            create_notification(
                user_id=user_id,
                title='Formative Assessment Published',
                message='A new quiz on Graph Algorithms is available for submission.',
                notification_type='alert',
                link_url='/student/subjects'
            )

        # Get notifications
        res = client.get('/api/notifications', headers=headers)
        assert res.status_code == 200
        data = res.get_json()
        assert data['unread_count'] >= 1
        notif_id = data['notifications'][0]['id']

        # Get unread-count badge
        count_res = client.get('/api/notifications/unread-count', headers=headers)
        assert count_res.status_code == 200
        assert count_res.get_json()['unread_count'] >= 1

        # Mark single as read
        mark_res = client.put(f"/api/notifications/{notif_id}/read", headers=headers)
        assert mark_res.status_code == 200
        assert mark_res.get_json()['notification']['is_read'] is True

        # Mark all as read
        mark_all_res = client.put('/api/notifications/mark-all-read', headers=headers)
        assert mark_all_res.status_code == 200
        assert mark_all_res.get_json()['unread_count'] == 0

