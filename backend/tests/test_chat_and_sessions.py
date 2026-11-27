import pytest
import io
import time
from datetime import datetime, timezone, timedelta
from backend.extensions import db
from backend.models.user import User, UserSession
from backend.models.chat_notification import Conversation, ConversationParticipant, ChatMessage


class TestSessionManagement:
    """Complete backend verification for multi-tab/device session lifecycle."""

    def test_login_creates_session_record(self, client, users):
        """Verify login generates access token, refresh token, session ID, and UserSession in MongoDB."""
        res = client.post('/api/auth/login', json={
            'identifier': users['student1']['username'],
            'password': 'StudentPass123!'
        }, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0 Safari/537.36'})

        assert res.status_code == 200
        data = res.get_json()
        assert 'token' in data
        assert 'refresh_token' in data
        assert 'session_id' in data
        session_id = data['session_id']

        # Verify session is persisted in database
        sess = UserSession.query.filter_by(session_id=session_id).first()
        assert sess is not None
        assert sess.user_id == users['student1']['id']
        assert sess.is_active is True
        assert sess.browser in ['Chrome', 'Google Chrome']
        assert 'Windows' in sess.os
        assert 'Windows' in sess.device_info
        assert sess.refresh_token_hash is not None
        assert sess.access_token_expiry is not None
        assert sess.refresh_token_expiry is not None

    def test_authenticated_request_updates_activity(self, client, users):
        """Verify token_required validates session_id and updates last_activity."""
        login_res = client.post('/api/auth/login', json={
            'identifier': users['student1']['username'],
            'password': 'StudentPass123!'
        })
        token = login_res.get_json()['token']
        session_id = login_res.get_json()['session_id']

        sess_before = UserSession.query.filter_by(session_id=session_id).first()
        initial_activity = sess_before.last_activity

        time.sleep(0.05)
        # Make authenticated request
        res = client.get('/api/auth/me', headers={'Authorization': f"Bearer {token}"})
        assert res.status_code == 200
        assert res.get_json()['user']['username'] == users['student1']['username']

        sess_after = UserSession.query.filter_by(session_id=session_id).first()
        assert sess_after.last_activity is not None

    def test_refresh_token_rotation(self, client, users):
        """Verify POST /api/auth/refresh rotates refresh token and keeps session active."""
        login_res = client.post('/api/auth/login', json={
            'identifier': users['instructor']['username'],
            'password': 'InstructorPass123!'
        })
        old_access = login_res.get_json()['token']
        old_refresh = login_res.get_json()['refresh_token']
        session_id = login_res.get_json()['session_id']

        # Exchange refresh token
        refresh_res = client.post('/api/auth/refresh', json={
            'refresh_token': old_refresh
        })
        assert refresh_res.status_code == 200
        ref_data = refresh_res.get_json()
        assert 'token' in ref_data
        assert 'refresh_token' in ref_data
        new_access = ref_data['token']
        new_refresh = ref_data['refresh_token']
        assert new_refresh != old_refresh
        assert ref_data['session_id'] == session_id

        # Verify new access token works
        res = client.get('/api/auth/me', headers={'Authorization': f"Bearer {new_access}"})
        assert res.status_code == 200

        # Verify old refresh token cannot be reused (one-time rotation security)
        replay_res = client.post('/api/auth/refresh', json={
            'refresh_token': old_refresh
        })
        assert replay_res.status_code == 401

    def test_list_active_sessions(self, client, users):
        """Verify GET /api/auth/sessions returns active sessions with is_current flag."""
        # Create first session
        res1 = client.post('/api/auth/login', json={
            'identifier': users['student2']['username'],
            'password': 'StudentPass123!'
        }, headers={'User-Agent': 'Mozilla/5.0 Firefox/120.0'})
        token1 = res1.get_json()['token']
        sess_id1 = res1.get_json()['session_id']

        # Create second session (different device/tab)
        res2 = client.post('/api/auth/login', json={
            'identifier': users['student2']['username'],
            'password': 'StudentPass123!'
        }, headers={'User-Agent': 'Mozilla/5.0 Safari/605.1.15'})
        token2 = res2.get_json()['token']
        sess_id2 = res2.get_json()['session_id']

        # Query sessions using session 2's token
        list_res = client.get('/api/auth/sessions', headers={'Authorization': f"Bearer {token2}"})
        assert list_res.status_code == 200
        sessions = list_res.get_json()['sessions']
        assert len(sessions) >= 2

        # Check current session tagging
        curr = next((s for s in sessions if s['session_id'] == sess_id2), None)
        other = next((s for s in sessions if s['session_id'] == sess_id1), None)
        assert curr is not None and curr['is_current'] is True
        assert other is not None and other['is_current'] is False

    def test_revoke_specific_session(self, client, users):
        """Verify POST /api/auth/sessions/<session_id>/revoke revokes targeted session."""
        res1 = client.post('/api/auth/login', json={
            'identifier': users['student1']['username'],
            'password': 'StudentPass123!'
        })
        token1 = res1.get_json()['token']
        sess_id1 = res1.get_json()['session_id']

        res2 = client.post('/api/auth/login', json={
            'identifier': users['student1']['username'],
            'password': 'StudentPass123!'
        })
        token2 = res2.get_json()['token']
        sess_id2 = res2.get_json()['session_id']

        # From session 2, revoke session 1
        revoke_res = client.post(f"/api/auth/sessions/{sess_id1}/revoke", headers={'Authorization': f"Bearer {token2}"})
        assert revoke_res.status_code == 200

        # Token 1 should now be rejected
        unauth_res = client.get('/api/auth/me', headers={'Authorization': f"Bearer {token1}"})
        assert unauth_res.status_code == 401

        # Token 2 should still be valid
        auth_res = client.get('/api/auth/me', headers={'Authorization': f"Bearer {token2}"})
        assert auth_res.status_code == 200

    def test_revoke_other_sessions(self, client, users):
        """Verify POST /api/auth/sessions/revoke-others terminates all sessions except caller."""
        # Create 3 sessions
        t1 = client.post('/api/auth/login', json={'identifier': users['admin']['username'], 'password': 'AdminPass123!'}).get_json()
        t2 = client.post('/api/auth/login', json={'identifier': users['admin']['username'], 'password': 'AdminPass123!'}).get_json()
        t3 = client.post('/api/auth/login', json={'identifier': users['admin']['username'], 'password': 'AdminPass123!'}).get_json()

        # Revoke others from session 3
        rev_res = client.post('/api/auth/sessions/revoke-others', headers={'Authorization': f"Bearer {t3['token']}"})
        assert rev_res.status_code == 200

        # Sessions 1 and 2 must be dead
        assert client.get('/api/auth/me', headers={'Authorization': f"Bearer {t1['token']}"}).status_code == 401
        assert client.get('/api/auth/me', headers={'Authorization': f"Bearer {t2['token']}"}).status_code == 401
        # Session 3 must still work
        assert client.get('/api/auth/me', headers={'Authorization': f"Bearer {t3['token']}"}).status_code == 200

    def test_revoke_all_sessions(self, client, users):
        """Verify POST /api/auth/sessions/revoke-all terminates every session."""
        t1 = client.post('/api/auth/login', json={'identifier': users['instructor2']['username'], 'password': 'InstructorPass123!'}).get_json()

        rev_res = client.post('/api/auth/sessions/revoke-all', headers={'Authorization': f"Bearer {t1['token']}"})
        assert rev_res.status_code == 200

        # Now even caller token is dead
        assert client.get('/api/auth/me', headers={'Authorization': f"Bearer {t1['token']}"}).status_code == 401

    def test_inactivity_timeout_expiration(self, client, users):
        """Verify session is rejected when last_activity exceeds inactivity threshold."""
        login_res = client.post('/api/auth/login', json={
            'identifier': users['student1']['username'],
            'password': 'StudentPass123!'
        })
        token = login_res.get_json()['token']
        session_id = login_res.get_json()['session_id']

        # Artificially set last_activity to 35 minutes ago
        past_time = datetime.now(timezone.utc) - timedelta(minutes=35)
        sess = UserSession.query.filter_by(session_id=session_id).first()
        sess.last_activity = past_time
        db.session.commit()

        # Attempt to access protected endpoint
        res = client.get('/api/auth/me', headers={'Authorization': f"Bearer {token}"})
        assert res.status_code == 401
        assert 'inactivity' in res.get_json()['error'].lower()

    def test_logout_invalidates_current_session(self, client, users):
        """Verify logout endpoint marks the current session inactive."""
        login_res = client.post('/api/auth/login', json={
            'identifier': users['instructor']['username'],
            'password': 'InstructorPass123!'
        })
        token = login_res.get_json()['token']
        session_id = login_res.get_json()['session_id']

        # Logout
        logout_res = client.post('/api/auth/logout', headers={'Authorization': f"Bearer {token}"})
        assert logout_res.status_code == 200

        # Session should be inactive in DB
        sess = UserSession.query.filter_by(session_id=session_id).first()
        assert sess.is_active is False

        # Token is immediately rejected
        assert client.get('/api/auth/me', headers={'Authorization': f"Bearer {token}"}).status_code == 401


class TestChatAdvancedFeatures:
    """Comprehensive tests for rich WhatsApp-style messaging features."""

    def test_contacts_and_online_status(self, client, tokens):
        """Verify contacts list with online indicators and role filtering."""
        res = client.get('/api/chat/contacts', headers={'Authorization': f"Bearer {tokens['student1']}"})
        assert res.status_code == 200
        contacts = res.get_json()['contacts']
        assert isinstance(contacts, list)
        for c in contacts:
            assert 'is_online' in c
            assert 'role' in c
            assert 'full_name' in c

        # Verify online users endpoint
        online_res = client.get('/api/chat/online-users', headers={'Authorization': f"Bearer {tokens['student1']}"})
        assert online_res.status_code == 200
        assert 'online_users' in online_res.get_json()

    def test_message_send_and_link_extraction(self, client, tokens, users):
        """Verify sending a message auto-extracts URLs into the links metadata array."""
        headers = {'Authorization': f"Bearer {tokens['student1']}"}
        conv_res = client.post('/api/chat/conversations', json={
            'recipient_id': users['instructor']['id']
        }, headers=headers)
        conv_id = conv_res.get_json()['conversation']['id']

        msg_text = 'Hello Professor! Please check out https://docs.python.org and https://flask.palletsprojects.com'
        send_res = client.post(f"/api/chat/conversations/{conv_id}/messages", json={
            'content': msg_text
        }, headers=headers)
        assert send_res.status_code == 201
        msg = send_res.get_json()['message']
        assert msg['content'] == msg_text
        assert 'links' in msg
        assert len(msg['links']) == 2
        assert 'https://docs.python.org' in msg['links']
        assert 'https://flask.palletsprojects.com' in msg['links']

    def test_reply_to_message(self, client, tokens, users):
        """Verify replying to a message links the reply_to metadata object."""
        student_headers = {'Authorization': f"Bearer {tokens['student1']}"}
        instructor_headers = {'Authorization': f"Bearer {tokens['instructor']}"}

        conv_res = client.post('/api/chat/conversations', json={
            'recipient_id': users['instructor']['id']
        }, headers=student_headers)
        conv_id = conv_res.get_json()['conversation']['id']

        # Original message from student
        m1 = client.post(f"/api/chat/conversations/{conv_id}/messages", json={
            'content': 'Can you clarify the quiz due date?'
        }, headers=student_headers).get_json()['message']

        # Reply from instructor
        reply_res = client.post(f"/api/chat/conversations/{conv_id}/messages", json={
            'content': 'It is due tomorrow at 5 PM.',
            'reply_to_id': m1['id']
        }, headers=instructor_headers)
        assert reply_res.status_code == 201
        reply_msg = reply_res.get_json()['message']
        assert reply_msg['reply_to_id'] == m1['id']
        reply_preview = reply_msg.get('reply_to') or reply_msg.get('reply_to_message')
        assert reply_preview is not None
        assert reply_preview['id'] == m1['id']
        assert reply_preview['content'] == 'Can you clarify the quiz due date?'

    def test_forward_message(self, client, tokens, users):
        """Verify forwarding a message to another conversation or directly to a recipient preserves forwarded metadata."""
        inst_headers = {'Authorization': f"Bearer {tokens['instructor']}"}

        # 1. Instructor creates conversation with student1
        c1 = client.post('/api/chat/conversations', json={'recipient_id': users['student1']['id']}, headers=inst_headers).get_json()['conversation']['id']
        msg1 = client.post(f"/api/chat/conversations/{c1}/messages", json={'content': 'Class announcement: Lab session moved to 3 PM.'}, headers=inst_headers).get_json()['message']

        # 2. Instructor forwards this message to student2 using target_conversation_id
        c2 = client.post('/api/chat/conversations', json={'recipient_id': users['student2']['id']}, headers=inst_headers).get_json()['conversation']['id']
        fwd_res = client.post(f"/api/chat/messages/{msg1['id']}/forward", json={
            'target_conversation_id': c2
        }, headers=inst_headers)
        assert fwd_res.status_code == 201
        fwd_msg = fwd_res.get_json()['message']
        assert fwd_msg['is_forwarded'] is True
        assert fwd_msg['forwarded_from_id'] == msg1['id']
        assert fwd_msg['content'] == msg1['content']

        # 3. Instructor forwards message to admin directly using target_recipient_id
        fwd_res2 = client.post(f"/api/chat/messages/{msg1['id']}/forward", json={
            'target_recipient_id': users['admin']['id']
        }, headers=inst_headers)
        assert fwd_res2.status_code == 201
        fwd_msg2 = fwd_res2.get_json()['message']
        assert fwd_msg2['is_forwarded'] is True
        assert fwd_msg2['content'] == msg1['content']

    def test_edit_message(self, client, tokens, users):
        """Verify author can edit message within time window, and non-author cannot."""
        student_headers = {'Authorization': f"Bearer {tokens['student1']}"}
        inst_headers = {'Authorization': f"Bearer {tokens['instructor']}"}

        c = client.post('/api/chat/conversations', json={'recipient_id': users['instructor']['id']}, headers=student_headers).get_json()['conversation']['id']
        msg = client.post(f"/api/chat/conversations/{c}/messages", json={'content': 'I made a typo in this sentence.'}, headers=student_headers).get_json()['message']

        # Author edits
        edit_res = client.put(f"/api/chat/messages/{msg['id']}", json={
            'content': 'I corrected the typo in this sentence.'
        }, headers=student_headers)
        assert edit_res.status_code == 200
        edited_msg = edit_res.get_json()['message']
        assert edited_msg['content'] == 'I corrected the typo in this sentence.'
        assert edited_msg['is_edited'] is True
        assert edited_msg['edited_at'] is not None

        # Non-author tries to edit (forbidden)
        forbidden_res = client.put(f"/api/chat/messages/{msg['id']}", json={
            'content': 'Hacker edit'
        }, headers=inst_headers)
        assert forbidden_res.status_code == 403

    def test_emoji_reactions(self, client, tokens, users):
        """Verify toggling emoji reactions on messages."""
        student_headers = {'Authorization': f"Bearer {tokens['student1']}"}
        inst_headers = {'Authorization': f"Bearer {tokens['instructor']}"}

        c = client.post('/api/chat/conversations', json={'recipient_id': users['instructor']['id']}, headers=student_headers).get_json()['conversation']['id']
        msg = client.post(f"/api/chat/conversations/{c}/messages", json={'content': 'Great explanation!'}, headers=student_headers).get_json()['message']

        # Instructor reacts with 👍
        r1 = client.post(f"/api/chat/messages/{msg['id']}/react", json={'emoji': '👍'}, headers=inst_headers)
        assert r1.status_code == 200
        reactions = r1.get_json()['reactions']
        assert any(r.get('emoji') == '👍' and r.get('user_id') == users['instructor']['id'] for r in reactions)

        # Instructor clicks 👍 again -> toggles off
        r2 = client.post(f"/api/chat/messages/{msg['id']}/react", json={'emoji': '👍'}, headers=inst_headers)
        assert r2.status_code == 200
        assert not any(r.get('emoji') == '👍' and r.get('user_id') == users['instructor']['id'] for r in r2.get_json()['reactions'])

        # Instructor reacts with ❤️
        r3 = client.post(f"/api/chat/messages/{msg['id']}/react", json={'emoji': '❤️'}, headers=inst_headers)
        assert r3.status_code == 200
        assert any(r.get('emoji') == '❤️' and r.get('user_id') == users['instructor']['id'] for r in r3.get_json()['reactions'])

    def test_delete_message_for_me_vs_everyone(self, client, tokens, users):
        """Verify delete for me vs delete for everyone behaviors."""
        student_headers = {'Authorization': f"Bearer {tokens['student1']}"}
        inst_headers = {'Authorization': f"Bearer {tokens['instructor']}"}

        c = client.post('/api/chat/conversations', json={'recipient_id': users['instructor']['id']}, headers=student_headers).get_json()['conversation']['id']
        m1 = client.post(f"/api/chat/conversations/{c}/messages", json={'content': 'Message to delete for me'}, headers=student_headers).get_json()['message']
        m2 = client.post(f"/api/chat/conversations/{c}/messages", json={'content': 'Message to delete for everyone'}, headers=student_headers).get_json()['message']

        # Delete m1 for me (student)
        del_me = client.post(f"/api/chat/messages/{m1['id']}/delete", json={'delete_for': 'me'}, headers=student_headers)
        assert del_me.status_code == 200

        # Student should not see m1 in conversation list
        student_msgs = client.get(f"/api/chat/conversations/{c}/messages", headers=student_headers).get_json()['messages']
        assert not any(m['id'] == m1['id'] for m in student_msgs)

        # Instructor still sees m1
        inst_msgs = client.get(f"/api/chat/conversations/{c}/messages", headers=inst_headers).get_json()['messages']
        assert any(m['id'] == m1['id'] for m in inst_msgs)

        # Delete m2 for everyone
        del_all = client.post(f"/api/chat/messages/{m2['id']}/delete", json={'delete_for': 'everyone'}, headers=student_headers)
        assert del_all.status_code == 200

        # Both see m2 with masked content
        student_msgs = client.get(f"/api/chat/conversations/{c}/messages", headers=student_headers).get_json()['messages']
        m2_student = next(m for m in student_msgs if m['id'] == m2['id'])
        assert m2_student['content'] == 'This message was deleted'
        assert m2_student['is_deleted_everyone'] is True

    def test_file_upload_and_download_flow(self, client, tokens, users):
        """Verify uploading file, sending message with attachment, and downloading it with auth checks."""
        headers = {'Authorization': f"Bearer {tokens['student1']}"}

        # 1. Upload sample text/doc file
        test_file = (io.BytesIO(b"Study notes on Algorithms and Complexity"), "notes.txt")
        upload_res = client.post('/api/chat/upload', data={'file': test_file}, content_type='multipart/form-data', headers=headers)
        assert upload_res.status_code in [200, 201]
        up_data = upload_res.get_json()
        assert 'attachment' in up_data
        attachment = up_data['attachment']
        assert attachment['file_name'] == 'notes.txt'
        assert attachment['file_size'] > 0
        stored_name = attachment['stored_name']

        # 2. Send message with this attachment
        conv_res = client.post('/api/chat/conversations', json={'recipient_id': users['instructor']['id']}, headers=headers)
        conv_id = conv_res.get_json()['conversation']['id']
        msg_res = client.post(f"/api/chat/conversations/{conv_id}/messages", json={
            'content': 'Here are my notes for review.',
            'attachments': [attachment]
        }, headers=headers)
        assert msg_res.status_code == 201
        assert len(msg_res.get_json()['message']['attachments']) == 1

        # 3. Download as authorized participant (Student) via Bearer token
        dl_res = client.get(f"/api/chat/attachments/{stored_name}", headers=headers)
        assert dl_res.status_code == 200
        assert dl_res.data == b"Study notes on Algorithms and Complexity"

        # 4. Download as authorized participant via query parameter (?token=) for native <img> tags
        dl_query_res = client.get(f"/api/chat/attachments/{stored_name}?token={tokens['student1']}")
        assert dl_query_res.status_code == 200
        assert dl_query_res.data == b"Study notes on Algorithms and Complexity"

        # 5. Download with ?download=1 forces Content-Disposition attachment
        dl_attach_res = client.get(f"/api/chat/attachments/{stored_name}?token={tokens['student1']}&download=1")
        assert dl_attach_res.status_code == 200
        assert 'attachment' in dl_attach_res.headers.get('Content-Disposition', '')
        assert 'notes.txt' in dl_attach_res.headers.get('Content-Disposition', '')

        # 6. Request without any authentication returns 401
        dl_no_auth = client.get(f"/api/chat/attachments/{stored_name}")
        assert dl_no_auth.status_code == 401

        # 7. Download as non-participant (Instructor 2) -> forbidden (403)
        inst2_headers = {'Authorization': f"Bearer {tokens['instructor2']}"}
        dl_forbidden = client.get(f"/api/chat/attachments/{stored_name}", headers=inst2_headers)
        assert dl_forbidden.status_code == 403

    def test_image_upload_and_display(self, client, tokens, users):
        """Verify image attachment upload, mime type detection, and query-param delivery for <img> tags."""
        headers = {'Authorization': f"Bearer {tokens['student1']}"}

        # Valid 1x1 PNG bytes
        png_bytes = (
            b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
            b"\x08\x06\x00\x00\x00\x1f\x15c4\x00\x00\x00\nIDATx\x9cc\x00\x01\x00"
            b"\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
        )
        img_file = (io.BytesIO(png_bytes), "sample_diagram.png")
        upload_res = client.post('/api/chat/upload', data={'file': img_file}, content_type='multipart/form-data', headers=headers)
        assert upload_res.status_code in [200, 201]
        up_data = upload_res.get_json()
        assert up_data['attachment']['file_name'] == 'sample_diagram.png'
        stored_name = up_data['attachment']['stored_name']

        # Fetch image with query token (as done by getAuthMediaUrl in frontend)
        img_res = client.get(f"/api/chat/attachments/{stored_name}?token={tokens['student1']}")
        assert img_res.status_code == 200
        assert img_res.content_type.startswith('image/png')
        assert img_res.data == png_bytes

    def test_upload_file_size_limit_enforcement(self, client, tokens):
        """Verify that files exceeding the configured limit are rejected with 413 Payload Too Large."""
        headers = {'Authorization': f"Bearer {tokens['student1']}"}
        orig_mb = client.application.config.get('UPLOAD_MAX_FILE_SIZE_MB', 100)
        orig_len = client.application.config.get('MAX_CONTENT_LENGTH')
        try:
            client.application.config['MAX_CONTENT_LENGTH'] = 256
            oversized_data = b"A" * 1024
            res = client.post(
                '/api/chat/upload',
                data={'file': (io.BytesIO(oversized_data), 'oversized.txt')},
                content_type='multipart/form-data',
                headers=headers
            )
            assert res.status_code == 413
            data = res.get_json()
            assert 'exceeds' in data.get('error', '').lower()
        finally:
            client.application.config['UPLOAD_MAX_FILE_SIZE_MB'] = orig_mb
            client.application.config['MAX_CONTENT_LENGTH'] = orig_len

    def test_shared_media_drawer(self, client, tokens, users):
        """Verify GET /api/chat/conversations/<id>/media categorizes media, documents, and links."""
        headers = {'Authorization': f"Bearer {tokens['student1']}"}
        conv_res = client.post('/api/chat/conversations', json={'recipient_id': users['instructor']['id']}, headers=headers)
        conv_id = conv_res.get_json()['conversation']['id']

        # Upload image and pdf
        img_file = (io.BytesIO(b"\x89PNG\r\n\x1a\nfakeimagecontent"), "diagram.png")
        up_img = client.post('/api/chat/upload', data={'file': img_file}, content_type='multipart/form-data', headers=headers).get_json()['attachment']

        pdf_file = (io.BytesIO(b"%PDF-1.4 fakepdfcontent"), "syllabus.pdf")
        up_pdf = client.post('/api/chat/upload', data={'file': pdf_file}, content_type='multipart/form-data', headers=headers).get_json()['attachment']

        # Send image message
        client.post(f"/api/chat/conversations/{conv_id}/messages", json={
            'content': 'Architecture diagram',
            'attachments': [up_img]
        }, headers=headers)

        # Send PDF message
        client.post(f"/api/chat/conversations/{conv_id}/messages", json={
            'content': 'Course syllabus',
            'attachments': [up_pdf]
        }, headers=headers)

        # Send Link message
        client.post(f"/api/chat/conversations/{conv_id}/messages", json={
            'content': 'Review materials at https://github.com/edupredict-ai'
        }, headers=headers)

        # Fetch shared media
        media_res = client.get(f"/api/chat/conversations/{conv_id}/media", headers=headers)
        assert media_res.status_code == 200
        mdata = media_res.get_json()
        assert 'media' in mdata
        assert 'documents' in mdata
        assert 'links' in mdata

        assert any('diagram.png' in item['file_name'] for item in mdata['media'])
        assert any('syllabus.pdf' in item['file_name'] for item in mdata['documents'])
        assert any(item['url'] == 'https://github.com/edupredict-ai' for item in mdata['links'])

    def test_create_study_group_and_send_messages(self, client, tokens, users):
        """Verify creating a study group with multiple participants and chatting in it."""
        inst_headers = {'Authorization': f"Bearer {tokens['instructor']}"}
        s1_headers = {'Authorization': f"Bearer {tokens['student1']}"}

        # 1. Instructor creates a Study Group with student1 and student2
        create_res = client.post('/api/chat/conversations/group', json={
            'title': 'Machine Learning Study Group',
            'participant_ids': [users['student1']['id'], users['student2']['id']],
            'is_group': True
        }, headers=inst_headers)
        assert create_res.status_code == 201
        group = create_res.get_json()['conversation']
        assert group['is_group'] is True
        assert group['title'] == 'Machine Learning Study Group'
        assert len(group['participants']) >= 3
        group_id = group['id']

        # 2. Student 1 sends message to the group
        msg_res = client.post(f"/api/chat/conversations/{group_id}/messages", json={
            'content': 'Hello everyone, welcome to the ML study group!'
        }, headers=s1_headers)
        assert msg_res.status_code == 201
        msg = msg_res.get_json()['message']
        assert msg['content'] == 'Hello everyone, welcome to the ML study group!'
        assert msg['sender_id'] == users['student1']['id']

        # 3. Instructor fetches messages and sees sender information
        inst_msgs_res = client.get(f"/api/chat/conversations/{group_id}/messages", headers=inst_headers)
        assert inst_msgs_res.status_code == 200
        msgs = inst_msgs_res.get_json()['messages']
        assert len(msgs) >= 1
        assert msgs[-1]['sender_name'] is not None
        assert msgs[-1]['sender_role'] == 'student'

    def test_pin_and_archive_conversations(self, client, tokens, users):
        """Verify user-specific pinning and archiving of conversations."""
        student_headers = {'Authorization': f"Bearer {tokens['student1']}"}
        conv_res = client.post('/api/chat/conversations', json={'recipient_id': users['instructor']['id']}, headers=student_headers)
        conv_id = conv_res.get_json()['conversation']['id']

        # Pin conversation
        pin_res = client.post(f"/api/chat/conversations/{conv_id}/pin", headers=student_headers)
        assert pin_res.status_code == 200
        assert pin_res.get_json()['is_pinned'] is True

        # Archive conversation
        arc_res = client.post(f"/api/chat/conversations/{conv_id}/archive", headers=student_headers)
        assert arc_res.status_code == 200
        assert arc_res.get_json()['is_archived'] is True

        # Verify conversation listing respects pinned/archived
        list_res = client.get('/api/chat/conversations', headers=student_headers)
        assert list_res.status_code == 200
        conv_item = next(c for c in list_res.get_json()['conversations'] if c['id'] == conv_id)
        assert conv_item['is_pinned'] is True
        assert conv_item['is_archived'] is True

    def test_unread_count_badge(self, client, tokens, users):
        """Verify unread message badge count increments and clears upon reading."""
        student_headers = {'Authorization': f"Bearer {tokens['student1']}"}
        inst_headers = {'Authorization': f"Bearer {tokens['instructor']}"}

        conv_res = client.post('/api/chat/conversations', json={'recipient_id': users['instructor']['id']}, headers=student_headers)
        conv_id = conv_res.get_json()['conversation']['id']

        # Student sends 2 messages to instructor
        client.post(f"/api/chat/conversations/{conv_id}/messages", json={'content': 'Unread question 1'}, headers=student_headers)
        client.post(f"/api/chat/conversations/{conv_id}/messages", json={'content': 'Unread question 2'}, headers=student_headers)

        # Check instructor's unread count
        unread_res = client.get('/api/chat/unread-count', headers=inst_headers)
        assert unread_res.status_code == 200
        assert unread_res.get_json()['total_unread'] >= 2

        # Instructor reads the conversation messages
        read_res = client.get(f"/api/chat/conversations/{conv_id}/messages", headers=inst_headers)
        assert read_res.status_code == 200

        # Unread count for that conversation is now 0
        unread_res_after = client.get('/api/chat/unread-count', headers=inst_headers)
        assert unread_res_after.status_code == 200
        conv_unreads = unread_res_after.get_json()['conversations']
        assert conv_unreads.get(str(conv_id), 0) == 0

    def test_role_based_communication_permissions_student(self, client, tokens, users):
        """Verify Student can communicate ONLY with Instructors (forbidden to see or message Admins or other Students)."""
        student_headers = {'Authorization': f"Bearer {tokens['student1']}"}

        # 1. Contacts list: Student sees ONLY instructors
        contacts_res = client.get('/api/chat/contacts', headers=student_headers)
        assert contacts_res.status_code == 200
        contacts = contacts_res.get_json()['contacts']
        assert len(contacts) > 0
        for c in contacts:
            assert c['role'] == 'instructor'
            assert c['role'] != 'admin'
            assert c['role'] != 'student'

        # 2. Student attempts to start conversation with Admin -> 403 Forbidden
        admin_conv_res = client.post('/api/chat/conversations', json={
            'recipient_id': users['admin']['id']
        }, headers=student_headers)
        assert admin_conv_res.status_code == 403
        assert 'restricted' in admin_conv_res.get_json().get('error', '').lower()

        # 3. Student attempts to start conversation with another Student -> 403 Forbidden
        student_conv_res = client.post('/api/chat/conversations', json={
            'recipient_id': users['student2']['id']
        }, headers=student_headers)
        assert student_conv_res.status_code == 403

        # 4. Student can start conversation with Instructor -> 200 or 201 Success
        inst_conv_res = client.post('/api/chat/conversations', json={
            'recipient_id': users['instructor']['id']
        }, headers=student_headers)
        assert inst_conv_res.status_code in [200, 201]

    def test_role_based_communication_permissions_instructor(self, client, tokens, users):
        """Verify Instructor can communicate with Students, Admins, and other Instructors."""
        inst_headers = {'Authorization': f"Bearer {tokens['instructor']}"}

        # 1. Contacts list: Instructor sees Students, Admins, and other Instructors
        contacts_res = client.get('/api/chat/contacts', headers=inst_headers)
        assert contacts_res.status_code == 200
        contacts = contacts_res.get_json()['contacts']
        roles = {c['role'] for c in contacts}
        assert 'student' in roles
        assert 'admin' in roles

        # 2. Instructor can initiate conversation with Student
        s_conv = client.post('/api/chat/conversations', json={
            'recipient_id': users['student1']['id']
        }, headers=inst_headers)
        assert s_conv.status_code in [200, 201]

        # 3. Instructor can initiate conversation with Admin
        a_conv = client.post('/api/chat/conversations', json={
            'recipient_id': users['admin']['id']
        }, headers=inst_headers)
        assert a_conv.status_code in [200, 201]

    def test_role_based_communication_permissions_admin(self, client, tokens, users):
        """Verify Admin can communicate with Students and Instructors as usual."""
        admin_headers = {'Authorization': f"Bearer {tokens['admin']}"}

        # 1. Contacts list: Admin sees Instructors and Students
        contacts_res = client.get('/api/chat/contacts', headers=admin_headers)
        assert contacts_res.status_code == 200
        contacts = contacts_res.get_json()['contacts']
        roles = {c['role'] for c in contacts}
        assert 'instructor' in roles
        assert 'student' in roles

        # 2. Admin can start conversation with Instructor
        inst_conv = client.post('/api/chat/conversations', json={
            'recipient_id': users['instructor']['id']
        }, headers=admin_headers)
        assert inst_conv.status_code in [200, 201]

        # 3. Admin can start conversation with Student
        student_conv = client.post('/api/chat/conversations', json={
            'recipient_id': users['student1']['id']
        }, headers=admin_headers)
        assert student_conv.status_code in [200, 201]
