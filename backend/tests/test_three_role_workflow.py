"""
End-to-End Three-Role Workflow Integration Test Suite
Validates the complete academic lifecycle:
Admin manages assignments -> Student creates Subject & Topic -> Instructor guides & assesses
-> Student submits quiz -> AI predicts learning difficulty -> Instructor monitors progress
-> Student receives recommendations -> Real-time messaging & notifications.
"""

import json
import pytest
from datetime import datetime, date
from backend.extensions import db
from backend.models.user import User
from backend.models.academic import Subject, Topic, Assessment, StudentAssessmentResult, StudentInstructorAssignment
from backend.models.chat_notification import Conversation, ConversationParticipant, ChatMessage, Notification
from backend.models.ml_records import PredictionRecord


def test_complete_three_role_academic_workflow(client, tokens, users):
    admin_token = tokens['admin']
    inst_token = tokens['instructor']
    stud_token = tokens['student1']
    student_id = users['student1']['id']
    instructor_id = users['instructor']['id']

    # =========================================================================
    # STEP 1: Admin assigns Instructor to Student in MongoDB Atlas
    # =========================================================================
    # Check if assignment already exists, if so delete to test fresh assignment
    existing = StudentInstructorAssignment.query.filter_by(student_id=student_id, instructor_id=instructor_id).first()
    if existing:
        db.session.delete(existing)
        db.session.commit()

    # Admin creates assignment
    res_assign = client.post(
        '/api/admin/assignments',
        json={
            'student_id': student_id,
            'instructor_id': instructor_id,
            'notes': 'Primary Computer Science Mentor'
        },
        headers={'Authorization': f'Bearer {admin_token}'}
    )
    assert res_assign.status_code == 201, f"Failed to create assignment: {res_assign.data}"
    assignment_data = res_assign.get_json()['assignment']
    assert assignment_data['student_id'] == student_id
    assert assignment_data['instructor_id'] == instructor_id

    # Test Duplicate Assignment Prevention (must return 409)
    res_dup = client.post(
        '/api/admin/assignments',
        json={'student_id': student_id, 'instructor_id': instructor_id},
        headers={'Authorization': f'Bearer {admin_token}'}
    )
    assert res_dup.status_code == 409, f"Expected 409 conflict on duplicate assignment, got {res_dup.status_code}"

    # Verify notification delivered to Student in Atlas
    stud_notifs = client.get('/api/notifications', headers={'Authorization': f'Bearer {stud_token}'})
    assert stud_notifs.status_code == 200
    assert any('Mentor' in n['title'] for n in stud_notifs.get_json()['notifications'])

    # =========================================================================
    # STEP 2: Student creates Academic Subject & Syllabus Topic
    # =========================================================================
    unique_suffix = datetime.utcnow().strftime('%M%S')
    subject_name = f"Operating Systems {unique_suffix}"
    topic_name = "Process Scheduling"

    res_sub = client.post(
        '/api/subjects',
        json={
            'name': subject_name,
            'description': 'Core Operating Systems concepts and kernel architecture.'
        },
        headers={'Authorization': f'Bearer {stud_token}'}
    )
    assert res_sub.status_code == 201, f"Student subject creation failed: {res_sub.data}"
    created_subject = res_sub.get_json()['subject']
    subject_id = created_subject['id']
    assert created_subject['student_id'] == student_id

    # Student adds topic under the subject
    res_top = client.post(
        f'/api/subjects/{subject_id}/topics',
        json={
            'name': topic_name,
            'description': 'CPU scheduling algorithms: FCFS, SJF, Priority, and Round Robin.',
            'learning_objectives': 'Analyze CPU scheduling metrics and starvation risks.',
            'difficulty_level': 'intermediate',
            'order_index': 1
        },
        headers={'Authorization': f'Bearer {stud_token}'}
    )
    assert res_top.status_code == 201, f"Topic creation failed: {res_top.data}"
    created_topic = res_top.get_json()['topic']
    topic_id = created_topic['id']
    assert created_topic['subject_id'] == subject_id

    # Verify Topic Mismatch Bug Prevention:
    # Attempting to upload or reference an alien topic must return 400 or 404
    res_mismatch = client.post(
        f'/api/assessments',
        json={
            'subject_id': subject_id,
            'topic_id': 999999,  # Nonexistent / alien topic
            'title': 'Invalid Topic Test',
            'assessment_type': 'quiz',
            'assessment_date': '2026-11-01',
            'max_marks': 100,
            'passing_marks': 40
        },
        headers={'Authorization': f'Bearer {inst_token}'}
    )
    assert res_mismatch.status_code in [400, 404], "Alien topic must be rejected"

    # =========================================================================
    # STEP 3: Instructor views assigned Student & Subject
    # =========================================================================
    # Instructor fetches assigned students
    res_inst_students = client.get('/api/users/students', headers={'Authorization': f'Bearer {inst_token}'})
    assert res_inst_students.status_code == 200
    student_ids = [s['id'] for s in res_inst_students.get_json()['students']]
    assert student_id in student_ids, "Assigned student must appear in instructor's roster"

    # Instructor fetches student's subjects and topics
    res_inst_subj = client.get(
        f'/api/subjects?student_id={student_id}&include_topics=true',
        headers={'Authorization': f'Bearer {inst_token}'}
    )
    assert res_inst_subj.status_code == 200
    assigned_subs = res_inst_subj.get_json()['subjects']
    target_sub = next((s for s in assigned_subs if s['id'] == subject_id), None)
    assert target_sub is not None, "Instructor must see student's Operating Systems subject"
    assert any(t['id'] == topic_id for t in target_sub['topics']), "Instructor must see Process Scheduling topic"

    # =========================================================================
    # STEP 4: Instructor creates Process Scheduling Quiz for the Student
    # =========================================================================
    quiz_questions = [
        {
            "id": "q1",
            "question": "Which scheduling algorithm selects the process with the smallest execution time?",
            "options": ["Round Robin", "Shortest Job First", "FCFS", "Priority Scheduling"],
            "correct_option": "Shortest Job First"
        },
        {
            "id": "q2",
            "question": "Which scheduling algorithm uses time quanta to prevent starvation?",
            "options": ["FCFS", "Shortest Job First", "Round Robin", "LIFO"],
            "correct_option": "Round Robin"
        },
        {
            "id": "q3",
            "question": "Which scheduling algorithm suffers from the convoy effect?",
            "options": ["FCFS", "Round Robin", "Multilevel Feedback", "Priority"],
            "correct_option": "FCFS"
        },
        {
            "id": "q4",
            "question": "Aging is a technique commonly used to prevent:",
            "options": ["Starvation in Priority Scheduling", "Deadlock", "Thrashing", "Paging"],
            "correct_option": "Starvation in Priority Scheduling"
        }
    ]

    res_quiz = client.post(
        '/api/assessments',
        json={
            'subject_id': subject_id,
            'topic_id': topic_id,
            'title': 'Process Scheduling Mastery Quiz',
            'assessment_type': 'quiz',
            'max_marks': 100,
            'passing_marks': 40,
            'weightage': 1.0,
            'assessment_date': '2026-11-01',
            'instructions': 'Covering FCFS, Shortest Job First, Round Robin, and Priority Scheduling.',
            'questions': quiz_questions
        },
        headers={'Authorization': f'Bearer {inst_token}'}
    )
    assert res_quiz.status_code == 201, f"Failed to create quiz: {res_quiz.data}"
    created_quiz = res_quiz.get_json()['assessment']
    quiz_id = created_quiz['id']

    # Verify notification delivered to student about the new quiz
    res_stud_notifs = client.get('/api/notifications', headers={'Authorization': f'Bearer {stud_token}'})
    assert any('Process Scheduling' in n['title'] or 'Assessment' in n['title'] for n in res_stud_notifs.get_json()['notifications'])

    # =========================================================================
    # STEP 5: Student completes and submits Assessment
    # =========================================================================
    res_available = client.get('/api/assessments/student-available', headers={'Authorization': f'Bearer {stud_token}'})
    assert res_available.status_code == 200
    avail_quizzes = [q['id'] for q in res_available.get_json()['assessments']]
    assert quiz_id in avail_quizzes, "Assigned quiz must appear in student's available assessments"

    # Student submits 4 out of 4 correct answers
    submit_answers = {
        "q1": "Shortest Job First",
        "q2": "Round Robin",
        "q3": "FCFS",
        "q4": "Starvation in Priority Scheduling"
    }

    res_submit = client.post(
        f'/api/assessments/{quiz_id}/submit',
        json={
            'answers': submit_answers,
            'study_time_minutes': 75.0
        },
        headers={'Authorization': f'Bearer {stud_token}'}
    )
    assert res_submit.status_code == 201, f"Assessment submission failed: {res_submit.data}"
    result_data = res_submit.get_json()['result']
    assert result_data['marks_obtained'] == 100.0
    assert result_data['percentage'] == 100.0
    assert result_data['attempt_count'] >= 1
    assert result_data['student_id'] == student_id

    # =========================================================================
    # STEP 6: AI predicts Learning Difficulty using empirical assessment data
    # =========================================================================
    res_predict = client.post(
        '/api/predictions/predict',
        json={'topic_id': topic_id},
        headers={'Authorization': f'Bearer {stud_token}'}
    )
    assert res_predict.status_code in [200, 201], f"AI prediction failed: {res_predict.data}"
    pred_data = res_predict.get_json()['prediction']
    assert pred_data['predicted_difficulty'] in ['Low', 'Moderate', 'High']
    assert 'difficulty_score' in pred_data
    assert pred_data['model_version'] == 'v1.0.0-production-baseline'
    assert pred_data['topic_id'] == topic_id
    assert pred_data['student_id'] == student_id

    # Verify prediction record persisted in MongoDB Atlas
    db_pred = PredictionRecord.query.filter_by(student_id=student_id, topic_id=topic_id).first()
    assert db_pred is not None, "Prediction record must exist in MongoDB Atlas"

    # =========================================================================
    # STEP 7: Instructor monitors student progress and prediction
    # =========================================================================
    res_inst_preds = client.get(
        f'/api/predictions/student/{student_id}',
        headers={'Authorization': f'Bearer {inst_token}'}
    )
    assert res_inst_preds.status_code == 200
    inst_preds = res_inst_preds.get_json()['predictions']
    assert any(p['topic_id'] == topic_id for p in inst_preds), "Instructor must see student's prediction"

    # Instructor reviews and grades/provides feedback
    submission_res = client.get(
        f'/api/assessments/student/{student_id}',
        headers={'Authorization': f'Bearer {inst_token}'}
    )
    assert submission_res.status_code == 200
    student_results = submission_res.get_json()['results']
    assert any(r['assessment_id'] == quiz_id for r in student_results)

    # =========================================================================
    # STEP 8: Student receives recommendations and tracks progress
    # =========================================================================
    res_recs = client.get(
        '/api/recommendations',
        headers={'Authorization': f'Bearer {stud_token}'}
    )
    assert res_recs.status_code == 200
    assert 'recommendations' in res_recs.get_json()

    res_progress = client.get(
        '/api/progress/my-progress',
        headers={'Authorization': f'Bearer {stud_token}'}
    )
    assert res_progress.status_code == 200
    progress_data = res_progress.get_json()['progress']
    assert len(progress_data['timeline']) >= 1
    assert len(progress_data['prediction_timeline']) >= 1

    # =========================================================================
    # STEP 9: Admin monitors platform aggregates & system health
    # =========================================================================
    res_admin_overview = client.get('/api/admin/overview', headers={'Authorization': f'Bearer {admin_token}'})
    assert res_admin_overview.status_code == 200
    overview_data = res_admin_overview.get_json()
    assert overview_data['users']['total'] >= 3
    assert overview_data['academics']['subjects'] >= 1
    assert overview_data['predictions']['total'] >= 1

    res_db_status = client.get('/api/database/status', headers={'Authorization': f'Bearer {admin_token}'})
    assert res_db_status.status_code == 200
    assert res_db_status.get_json()['engine'] == 'mongodb'
    assert res_db_status.get_json()['status'] == 'healthy'

    # =========================================================================
    # STEP 10: Real-time Communication between Student and Instructor
    # =========================================================================
    # Student contacts list includes assigned Instructor
    res_contacts = client.get('/api/chat/contacts', headers={'Authorization': f'Bearer {stud_token}'})
    assert res_contacts.status_code == 200
    contact_ids = [c['id'] for c in res_contacts.get_json()['contacts']]
    assert instructor_id in contact_ids, "Assigned instructor must be in student's contacts"

    # Start or retrieve conversation
    res_conv = client.post(
        '/api/chat/conversations',
        json={'participant_id': instructor_id},
        headers={'Authorization': f'Bearer {stud_token}'}
    )
    assert res_conv.status_code in [200, 201]
    conv_id = res_conv.get_json()['conversation']['id']

    # Student sends a message
    res_msg = client.post(
        f'/api/chat/conversations/{conv_id}/messages',
        json={'content': 'Hello Professor Smith, I have completed the Process Scheduling quiz!'},
        headers={'Authorization': f'Bearer {stud_token}'}
    )
    assert res_msg.status_code == 201

    # Instructor replies
    res_reply = client.post(
        f'/api/chat/conversations/{conv_id}/messages',
        json={'content': 'Excellent work, Alex! Your scheduling analysis was spot on.'},
        headers={'Authorization': f'Bearer {inst_token}'}
    )
    assert res_reply.status_code == 201

    # Verify messages persisted in MongoDB Atlas
    res_history = client.get(
        f'/api/chat/conversations/{conv_id}/messages',
        headers={'Authorization': f'Bearer {stud_token}'}
    )
    assert res_history.status_code == 200
    messages = res_history.get_json()['messages']
    assert len(messages) >= 2
    assert any('Process Scheduling quiz' in m['content'] for m in messages)
    assert any('spot on' in m['content'] for m in messages)
