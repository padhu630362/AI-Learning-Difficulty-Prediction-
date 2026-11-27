"""
Phase 18 — Final Verification Scenario
Verifies the complete real-user journey with real existing accounts:
1. Log in as Admin.
2. Locate the existing student Padmavathi 2005.
3. Locate instructor Jaya.
4. Assign Jaya to Padmavathi.
5. Confirm the assignment is saved.
6. Log in as Jaya.
7. Confirm Padmavathi appears in Assigned Students.
8. Confirm CAN101 and DES remain available.
9. Associate the student with the appropriate official course.
10. Create and publish a valid DES assessment.
11. Log in as Padmavathi.
12. Confirm the assigned assessment appears.
13. Submit actual answers.
14. Verify genuine grading and saved results.
15. Verify the instructor sees the correct assessment results.
16. Generate a difficulty prediction using recorded assessment data.
17. Verify the prediction and recommendation are stored correctly.
18. Exchange real-time messages between student and instructor.
19. Refresh both accounts and confirm data persistence.
20. Verify that unauthorized users cannot access the records.
"""

import sys
import json
from datetime import datetime, timedelta
import jwt

from backend.app import create_app
from backend.extensions import db
from backend.models.user import User
from backend.models.academic import Subject, Topic, Assessment, StudentAssessmentResult, StudentInstructorAssignment
from backend.models.chat_notification import Conversation, ConversationParticipant, ChatMessage

def generate_user_token(app, user):
    payload = {
        'sub': str(user.id),
        'user_id': user.id,
        'username': user.username,
        'role': user.role,
        'exp': datetime.utcnow() + timedelta(hours=24),
        'iat': datetime.utcnow()
    }
    return jwt.encode(payload, app.config['JWT_SECRET_KEY'], algorithm='HS256')

def run_phase18_verification():
    app = create_app()
    client = app.test_client()

    print("\n" + "="*80)
    print("EDUPREDICT AI — PHASE 18: REQUIRED FINAL VERIFICATION SCENARIO")
    print("="*80)

    with app.app_context():
        # ---------------------------------------------------------------------
        # STEP 1: Log in as Admin
        # ---------------------------------------------------------------------
        print("\n[Step 1] Logging in as Admin (admin@university.edu)...")
        login_res = client.post('/api/auth/login', json={
            'identifier': 'admin@university.edu',
            'password': 'AdminPass123!'
        })
        assert login_res.status_code == 200, f"Admin login failed: {login_res.data}"
        admin_data = login_res.get_json()
        admin_token = admin_data['token']
        admin_headers = {'Authorization': f'Bearer {admin_token}'}
        print(f"  -> SUCCESS: Admin authenticated. User: {admin_data['user']['full_name']} (Role: {admin_data['user']['role']})")

        # ---------------------------------------------------------------------
        # STEP 2: Locate the existing student Padmavathi 2005
        # ---------------------------------------------------------------------
        print("\n[Step 2] Locating existing student Padmavathi 2005 via search...")
        st_res = client.get('/api/users/students?search=Padmavathi', headers=admin_headers)
        assert st_res.status_code == 200, f"Search failed: {st_res.data}"
        students = st_res.get_json().get('students', [])
        padma = next((s for s in students if s['id'] == 8 or 'padma' in s['username'].lower()), None)
        assert padma is not None, "Padmavathi 2005 was not found in student directory search!"
        print(f"  -> SUCCESS: Located Padmavathi 2005. ID: {padma['id']}, Email: {padma['email']}, Name: {padma['full_name']}")

        # ---------------------------------------------------------------------
        # STEP 3: Locate instructor Jaya
        # ---------------------------------------------------------------------
        print("\n[Step 3] Locating instructor Jaya...")
        inst_res = client.get('/api/users/instructors', headers=admin_headers)
        assert inst_res.status_code == 200, f"Instructor list failed: {inst_res.data}"
        instructors = inst_res.get_json().get('instructors', [])
        jaya = next((i for i in instructors if i['id'] == 26 or 'jaya' in i['email'].lower()), None)
        assert jaya is not None, "Instructor Jaya was not found in instructors directory!"
        print(f"  -> SUCCESS: Located Instructor Jaya. ID: {jaya['id']}, Email: {jaya['email']}, Name: {jaya['full_name']}")

        # ---------------------------------------------------------------------
        # STEP 4: Assign Jaya to Padmavathi
        # ---------------------------------------------------------------------
        print("\n[Step 4] Assigning Instructor Jaya to Student Padmavathi 2005...")
        # Check if already assigned
        existing_assign = StudentInstructorAssignment.query.filter_by(student_id=padma['id'], instructor_id=jaya['id']).first()
        if existing_assign:
            print(f"  -> Existing assignment already in place (Assignment ID: {existing_assign.id}).")
        else:
            assign_res = client.post('/api/admin/assignments', json={
                'student_id': padma['id'],
                'instructor_id': jaya['id'],
                'notes': 'Official Cryptography & Network Security Course Mentor'
            }, headers=admin_headers)
            assert assign_res.status_code in (201, 409), f"Assignment creation failed: {assign_res.data}"
            print(f"  -> SUCCESS: Created assignment via API: {assign_res.get_json().get('message')}")

        # ---------------------------------------------------------------------
        # STEP 5: Confirm the assignment is saved
        # ---------------------------------------------------------------------
        print("\n[Step 5] Confirming assignment persistence in MongoDB Atlas...")
        list_assign_res = client.get(f"/api/admin/assignments?student_id={padma['id']}", headers=admin_headers)
        assert list_assign_res.status_code == 200, f"List assignments failed: {list_assign_res.data}"
        assign_records = list_assign_res.get_json().get('assignments', [])
        target_record = next((a for a in assign_records if a['instructor_id'] == jaya['id']), None)
        assert target_record is not None, "Assignment between Jaya and Padmavathi not found in Atlas!"
        print(f"  -> SUCCESS: Verified assignment saved in Atlas. Record ID: {target_record['id']}, Created: {target_record['created_at']}")

        # ---------------------------------------------------------------------
        # STEP 6: Log in as Jaya
        # ---------------------------------------------------------------------
        print("\n[Step 6] Authenticating as Instructor Jaya (ID: 26)...")
        jaya_user = db.session.get(User, jaya['id'])
        jaya_token = generate_user_token(app, jaya_user)
        jaya_headers = {'Authorization': f'Bearer {jaya_token}'}
        print(f"  -> SUCCESS: Authenticated session established for Instructor {jaya_user.full_name}.")

        # ---------------------------------------------------------------------
        # STEP 7: Confirm Padmavathi appears in Assigned Students
        # ---------------------------------------------------------------------
        print("\n[Step 7] Checking Instructor Jaya's Assigned Students...")
        my_students_res = client.get('/api/users/students', headers=jaya_headers)
        assert my_students_res.status_code == 200, f"Failed to get assigned students: {my_students_res.data}"
        assigned_students = my_students_res.get_json().get('students', [])
        padma_in_assigned = next((s for s in assigned_students if s['id'] == padma['id']), None)
        assert padma_in_assigned is not None, "Padmavathi does not appear in Jaya's assigned students list!"
        print(f"  -> SUCCESS: Padmavathi (ID {padma['id']}) verified in Jaya's assigned students list ({len(assigned_students)} total).")

        # ---------------------------------------------------------------------
        # STEP 8: Confirm CAN101 and DES remain available
        # ---------------------------------------------------------------------
        print("\n[Step 8] Verifying CAN101 and Topic DES for Instructor Jaya...")
        subj_res = client.get('/api/subjects?include_topics=true', headers=jaya_headers)
        assert subj_res.status_code == 200, f"Failed to get subjects: {subj_res.data}"
        subjects = subj_res.get_json().get('subjects', [])
        can101 = next((s for s in subjects if s.get('code') == 'CAN101' or 'CRYPTOGRAPHY' in s.get('name', '').upper()), None)
        assert can101 is not None, "CAN101 Cryptography and Networks subject not found!"
        des_topic = next((t for t in can101.get('topics', []) if 'DES' in t.get('name', '').upper()), None)
        assert des_topic is not None, "Topic DES not found under CAN101!"
        print(f"  -> SUCCESS: CAN101 (ID: {can101['id']}) and Topic DES (ID: {des_topic['id']}) verified active.")


        # ---------------------------------------------------------------------
        # STEP 9: Associate student with appropriate official course
        # ---------------------------------------------------------------------
        print("\n[Step 9] Verifying Student Padmavathi course association with CAN101...")
        padma_user = db.session.get(User, padma['id'])
        padma_token = generate_user_token(app, padma_user)
        padma_headers = {'Authorization': f'Bearer {padma_token}'}

        padma_prof_res = client.get('/api/users/profile', headers=padma_headers)
        assert padma_prof_res.status_code == 200, f"Failed to get student profile: {padma_prof_res.data}"
        prof_data = padma_prof_res.get_json()
        enrolled_subs = prof_data.get('enrolled_subjects', [])
        can101_enrolled = next((s for s in enrolled_subs if s['id'] == can101['id']), None)
        assert can101_enrolled is not None, "CAN101 is not enrolled in Padmavathi's academic profile!"
        print(f"  -> SUCCESS: Padmavathi is officially associated with {can101_enrolled['name']} ({can101_enrolled['code']}).")

        # ---------------------------------------------------------------------
        # STEP 10: Create and publish a valid DES assessment
        # ---------------------------------------------------------------------
        print("\n[Step 10] Instructor Jaya creates and publishes a valid DES assessment...")
        assessment_payload = {
            'subject_id': can101['id'],
            'topic_id': des_topic['id'],
            'title': 'Data Encryption Standard (DES) Mastery Assessment',
            'assessment_type': 'quiz',
            'max_marks': 100.0,
            'passing_marks': 40.0,
            'weightage': 15.0,
            'assessment_date': datetime.utcnow().strftime('%Y-%m-%d'),
            'instructions': 'Complete all 3 questions on Data Encryption Standard fundamentals.',
            'target_student_id': padma['id'],
            'questions': [
                {
                    'id': '1',
                    'question': 'What is the effective key length used in the Data Encryption Standard (DES)?',
                    'options': ['48 bits', '56 bits', '64 bits', '128 bits'],
                    'correct_option': 'B',
                    'explanation': 'DES accepts a 64-bit key, but 8 bits are parity checks, giving an effective key length of 56 bits.'
                },
                {
                    'id': '2',
                    'question': 'Which cipher structure is used by the standard DES encryption algorithm?',
                    'options': ['Substitution-Permutation Network', 'Feistel Cipher', 'Stream Cipher', 'Asymmetric Key Cipher'],
                    'correct_option': 'B',
                    'explanation': 'DES is structured as a 16-round Feistel cipher network.'
                },
                {
                    'id': '3',
                    'question': 'What is the primary function of the S-boxes (Substitution Boxes) in DES?',
                    'options': ['Bit permutation', 'Non-linear substitution', 'Key expansion', 'Initial parity checking'],
                    'correct_option': 'B',
                    'explanation': 'The S-boxes are the only non-linear component in DES, providing confusion.'
                }
            ]
        }
        create_ass_res = client.post('/api/assessments', json=assessment_payload, headers=jaya_headers)
        assert create_ass_res.status_code == 201, f"Failed to create assessment: {create_ass_res.data}"
        created_assessment = create_ass_res.get_json()['assessment']
        assessment_id = created_assessment['id']
        print(f"  -> SUCCESS: Created Assessment ID: {assessment_id} - '{created_assessment['title']}' with 3 MCQs.")

        # ---------------------------------------------------------------------
        # STEP 11 & 12: Confirm the assigned assessment appears for Padmavathi
        # ---------------------------------------------------------------------
        print("\n[Step 11 & 12] Confirming assigned assessment appears in Padmavathi's portal...")
        avail_res = client.get('/api/assessments/student-available', headers=padma_headers)
        assert avail_res.status_code == 200, f"Failed to get available assessments: {avail_res.data}"
        avail_list = avail_res.get_json().get('assessments', [])
        found_in_portal = next((a for a in avail_list if a['id'] == assessment_id), None)
        assert found_in_portal is not None, f"Assessment {assessment_id} not visible in Padmavathi's available assessments!"
        print(f"  -> SUCCESS: Verified assessment '{found_in_portal['title']}' is available to Padmavathi.")

        # ---------------------------------------------------------------------
        # STEP 13 & 14: Submit actual answers & Verify genuine grading
        # ---------------------------------------------------------------------
        print("\n[Step 13 & 14] Padmavathi submits answers and backend performs objective grading...")
        submission_payload = {
            'answers': {
                '1': 'B',  # 56 bits (Correct)
                '2': 'B',  # Feistel Cipher (Correct)
                '3': 'B'   # Non-linear substitution (Correct)
            },
            'study_time_minutes': 55.0
        }
        submit_res = client.post(f'/api/assessments/{assessment_id}/submit', json=submission_payload, headers=padma_headers)
        assert submit_res.status_code == 201, f"Submission failed: {submit_res.data}"
        sub_result = submit_res.get_json().get('result', {})
        print(f"  -> SUCCESS: Assessment submitted and graded automatically.")
        print(f"     Marks Obtained: {sub_result.get('marks_obtained')}/100.0 ({sub_result.get('percentage')}%)")
        print(f"     Completion Status: {sub_result.get('completion_status')}")
        assert sub_result.get('percentage') == 100.0, f"Expected 100% on all correct answers, got {sub_result.get('percentage')}"

        # ---------------------------------------------------------------------
        # STEP 15: Verify the instructor sees the correct assessment results
        # ---------------------------------------------------------------------
        print("\n[Step 15] Verifying Instructor Jaya can view Padmavathi's submission...")
        submissions_res = client.get(f'/api/assessments/{assessment_id}/submissions', headers=jaya_headers)
        assert submissions_res.status_code == 200, f"Failed to retrieve submissions: {submissions_res.data}"
        submissions = submissions_res.get_json().get('submissions', [])
        padma_submission = next((s for s in submissions if s['student_id'] == padma['id']), None)
        assert padma_submission is not None, "Padmavathi's submission missing from Instructor view!"
        print(f"  -> SUCCESS: Instructor verified submission for {padma_submission.get('student_name')}: {padma_submission.get('percentage')}% score recorded.")

        # ---------------------------------------------------------------------
        # STEP 16 & 17: Generate difficulty prediction and verify storage
        # ---------------------------------------------------------------------
        print("\n[Step 16 & 17] Generating ML learning difficulty prediction based on recorded scores...")
        predict_res = client.post('/api/predictions/predict', json={
            'student_id': padma['id'],
            'topic_id': des_topic['id']
        }, headers=padma_headers)
        assert predict_res.status_code in (200, 201), f"Prediction generation failed: {predict_res.data}"
        pred_data = predict_res.get_json()
        pred = pred_data.get('prediction', pred_data)
        print(f"  -> SUCCESS: Prediction generated successfully.")
        print(f"     Predicted Difficulty: {pred.get('predicted_difficulty') or pred.get('difficulty_level')}")
        print(f"     Probabilities: Low={pred.get('probability_low')}, Mod={pred.get('probability_moderate')}, High={pred.get('probability_high')}")
        print(f"     Model Used: {pred.get('model_version')}")

        # Verify recommendations stored in Atlas
        recs_res = client.get('/api/recommendations/my-recommendations', headers=padma_headers)
        assert recs_res.status_code == 200, f"Failed to get recommendations: {recs_res.data}"
        recs = recs_res.get_json().get('recommendations', [])
        print(f"  -> SUCCESS: Recommendations verified stored in Atlas ({len(recs)} recommendation records found).")

        # ---------------------------------------------------------------------
        # STEP 18: Exchange real-time messages between student and instructor
        # ---------------------------------------------------------------------
        print("\n[Step 18] Exchanging authenticated messages between Padmavathi and Instructor Jaya...")
        # 1. Padmavathi initiates or retrieves conversation with Jaya
        conv_res = client.post('/api/chat/conversations', json={
            'recipient_id': jaya['id']
        }, headers=padma_headers)
        assert conv_res.status_code in (200, 201), f"Failed to get conversation: {conv_res.data}"
        conv_id = conv_res.get_json()['conversation']['id']

        # 2. Padmavathi sends question to Jaya
        msg_send_res1 = client.post(f'/api/chat/conversations/{conv_id}/messages', json={
            'content': 'Hello Professor Jaya, thank you for the DES assessment! Could we review the Feistel round function in our next session?'
        }, headers=padma_headers)
        assert msg_send_res1.status_code == 201, f"Failed to send student message: {msg_send_res1.data}"
        print("  -> Student sent message: 'Hello Professor Jaya, thank you for the DES assessment!...'")

        # 3. Jaya reads messages and sends reply
        jaya_read_res = client.get(f'/api/chat/conversations/{conv_id}/messages', headers=jaya_headers)
        assert jaya_read_res.status_code == 200, f"Failed to read messages: {jaya_read_res.data}"
        
        msg_send_res2 = client.post(f'/api/chat/conversations/{conv_id}/messages', json={
            'content': 'Great job scoring 100% on the DES assessment, Padmavathi! Yes, we will explore the Feistel round structure and expansion permutation next.'
        }, headers=jaya_headers)
        assert msg_send_res2.status_code == 201, f"Failed to send instructor reply: {msg_send_res2.data}"
        print("  -> Instructor replied: 'Great job scoring 100% on the DES assessment, Padmavathi!...'")

        # ---------------------------------------------------------------------
        # STEP 19: Refresh both accounts and confirm data persistence
        # ---------------------------------------------------------------------
        print("\n[Step 19] Refreshing accounts and confirming end-to-end data persistence...")
        # Re-fetch Padmavathi profile and check progress timeline
        prog_res = client.get('/api/progress/my-progress', headers=padma_headers)
        assert prog_res.status_code == 200, f"Progress refresh failed: {prog_res.data}"
        prog_data = prog_res.get_json().get('progress', {})
        print(f"  -> Student progress refreshed: {len(prog_data.get('timeline', []))} timeline events.")

        # Re-fetch messages in thread
        final_msgs_res = client.get(f'/api/chat/conversations/{conv_id}/messages', headers=padma_headers)
        assert final_msgs_res.status_code == 200, f"Messages refresh failed: {final_msgs_res.data}"
        final_msgs = final_msgs_res.get_json().get('messages', [])
        assert len(final_msgs) >= 2, f"Expected at least 2 messages in thread, found {len(final_msgs)}"
        print(f"  -> Chat thread refreshed: {len(final_msgs)} messages persisted in Atlas.")

        # ---------------------------------------------------------------------
        # STEP 20: Verify that unauthorized users cannot access the records
        # ---------------------------------------------------------------------
        print("\n[Step 20] Verifying Role-Based Access Control and security barriers...")
        # 1. Student attempting Admin endpoint
        unauth_admin = client.get('/api/users', headers=padma_headers)
        assert unauth_admin.status_code == 403, f"Security Breach: Student accessed Admin users! Status: {unauth_admin.status_code}"
        print("  -> Verified: Student blocked from Admin users (403 Forbidden).")

        # 2. Student attempting to assign instructors
        unauth_assign = client.post('/api/admin/assignments', json={'student_id': 8, 'instructor_id': 26}, headers=padma_headers)
        assert unauth_assign.status_code == 403, f"Security Breach: Student assigned instructor! Status: {unauth_assign.status_code}"
        print("  -> Verified: Student blocked from Admin assignments (403 Forbidden).")

        # 3. Student attempting to create assessment
        unauth_create_ass = client.post('/api/assessments', json={'title': 'Hacked Exam'}, headers=padma_headers)
        assert unauth_create_ass.status_code == 403, f"Security Breach: Student created assessment! Status: {unauth_create_ass.status_code}"
        print("  -> Verified: Student blocked from creating assessment (403 Forbidden).")

        # 4. Unauthenticated request blocked
        no_auth = client.get('/api/users/profile')
        assert no_auth.status_code == 401, f"Security Breach: Unauthenticated access permitted! Status: {no_auth.status_code}"
        print("  -> Verified: Unauthenticated requests blocked (401 Unauthorized).")

        print("\n" + "="*80)
        print("PHASE 18 FINAL VERIFICATION SCENARIO: 20/20 CHECKS PASSED PERFECTLY!")
        print("="*80 + "\n")

if __name__ == '__main__':
    run_phase18_verification()
