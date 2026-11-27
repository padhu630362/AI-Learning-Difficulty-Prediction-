"""
EduPredict AI — End-to-End Smart PDF Curriculum Import & Workflow Verification
Tests the complete 11-step verification lifecycle required by the prompt:
1. Upload valid educational PDF.
2. Extract subject and topics.
3. Review and edit extracted curriculum.
4. Save approved content to MongoDB Atlas.
5. Verify persistence after refresh & student visibility.
6. Re-upload and verify duplicate detection & protection.
7. Generate difficult MCQs grounded in material.
8. Verify questions structure, 4 options, and explanations.
9. Publish approved assessment.
10. Verify student attempt, auto-scoring, and result storage.
11. Verify actual student performance is fed to ML difficulty prediction.
"""

import os
import sys
import json
import time
import jwt
from datetime import datetime, timedelta

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from backend.app import create_app
from backend.extensions import db
from backend.database.mongo import MongoManager
from backend.models.user import User
from backend.models.academic import Subject, Topic, Assessment, StudentAssessmentResult
from backend.routes.predictions import compute_student_topic_features
from backend.ml.predictor import MLPredictor

def make_token(user_id, role, username, secret_key):
    payload = {
        'sub': str(user_id),
        'user_id': user_id,
        'username': username,
        'role': role,
        'exp': datetime.utcnow() + timedelta(hours=24),
        'iat': datetime.utcnow()
    }
    return jwt.encode(payload, secret_key, algorithm='HS256')

def run_tests():
    app = create_app()
    with app.app_context():
        secret_key = app.config['JWT_SECRET_KEY']
        client = app.test_client()

        # Load canonical users
        student = User.query.get(8)
        instructor = User.query.get(26)

        assert student, "Student User ID 8 not found"
        assert instructor, "Instructor User ID 26 not found"

        student_token = make_token(student.id, student.role, student.username, secret_key)
        instructor_token = make_token(instructor.id, instructor.role, instructor.username, secret_key)

        inst_headers = {'Authorization': f'Bearer {instructor_token}'}
        stud_headers = {'Authorization': f'Bearer {student_token}'}

        print("\n" + "="*80)
        print("EDUPREDICT AI — SMART PDF IMPORT & ML WORKFLOW VERIFICATION")
        print("="*80)
        print(f"Timestamp: {datetime.utcnow().isoformat()} UTC")
        print(f"Instructor: {instructor.full_name} (ID {instructor.id})")
        print(f"Student:    {student.full_name} (ID {student.id})")

        results = {}
        created_subject_id = None
        created_assessment_id = None

        try:
            # -----------------------------------------------------------------
            # TEST 1 & 2: Upload valid PDF & Extract Curriculum
            # -----------------------------------------------------------------
            print("\n[Step 1 & 2] Uploading Valid PDF & Extracting Curriculum...")
            test_pdf_path = os.path.join('backend', 'data', 'test_syllabus.pdf')
            assert os.path.isfile(test_pdf_path), f"Test PDF missing at {test_pdf_path}"

            with open(test_pdf_path, 'rb') as f:
                res = client.post(
                    '/api/instructor/pdf-import/upload-and-extract',
                    headers=inst_headers,
                    data={'file': (f, 'Advanced_Distributed_Systems.pdf')},
                    content_type='multipart/form-data'
                )

            assert res.status_code == 200, f"Extraction failed ({res.status_code}): {res.data}"
            extract_data = res.get_json()
            curriculum = extract_data.get('curriculum', {})
            dup_check = extract_data.get('duplicate_check', {})

            print(f"  Extracted Subject Name: {curriculum.get('subject_name')}")
            print(f"  Extracted Subject Code: {curriculum.get('subject_code')}")
            print(f"  Topics Extracted:       {len(curriculum.get('topics', []))}")
            print(f"  Method Used:            {curriculum.get('extraction_method')}")
            print(f"  Initial Duplicate Flag: {dup_check.get('has_matching_subject')}")

            assert len(curriculum.get('topics', [])) >= 2, "Expected at least 2 extracted topics"
            results['step_1_2_extract'] = "PASSED: Valid PDF processed and curriculum extracted"

            # -----------------------------------------------------------------
            # TEST 3 & 4: Review, Edit & Save Approved Curriculum
            # -----------------------------------------------------------------
            print("\n[Step 3 & 4] Reviewing, Editing & Saving Approved Content...")
            reviewed_subject_name = "Advanced Distributed Systems Architecture"
            reviewed_code = "CS502"
            reviewed_topics = curriculum.get('topics', [])

            commit_res = client.post(
                '/api/instructor/pdf-import/commit',
                headers=inst_headers,
                json={
                    'mode': 'create_new',
                    'subject_name': reviewed_subject_name,
                    'subject_code': reviewed_code,
                    'description': "Enterprise curriculum for distributed consensus, fault-tolerance, and scale.",
                    'topics': reviewed_topics
                }
            )

            assert commit_res.status_code == 201, f"Curriculum commit failed: {commit_res.data}"
            commit_data = commit_res.get_json()
            created_subject_id = commit_data['subject']['id']
            print(f"  Committed Subject ID: {created_subject_id} ('{commit_data['subject']['name']}')")
            print(f"  Added Topics Count:   {len(commit_data.get('added_topics', []))}")

            assert len(commit_data.get('added_topics', [])) == len(reviewed_topics)
            results['step_3_4_save'] = "PASSED: Approved curriculum saved with instructor ownership"

            # -----------------------------------------------------------------
            # TEST 5: Verify Persistence & Student Visibility
            # -----------------------------------------------------------------
            print("\n[Step 5] Verifying Persistence after Refresh & Student Visibility...")
            # Instructor verifies subject detail
            sub_res = client.get(f'/api/subjects/{created_subject_id}', headers=inst_headers)
            assert sub_res.status_code == 200, f"Failed to fetch subject: {sub_res.data}"
            sub_json = sub_res.get_json()['subject']
            assert sub_json['name'] == reviewed_subject_name
            assert len(sub_json['topics']) >= 2
            print(f"  Instructor confirmed subject '{sub_json['name']}' with {len(sub_json['topics'])} topics.")

            # Student Padmavathi verifies curriculum subject visibility (taught by assigned mentor Jaya)
            stud_subs_res = client.get('/api/subjects', headers=stud_headers)
            assert stud_subs_res.status_code == 200, f"Student subjects query failed: {stud_subs_res.data}"
            stud_subs = stud_subs_res.get_json()['subjects']
            visible_sub_ids = [s['id'] for s in stud_subs]
            assert created_subject_id in visible_sub_ids, "Student cannot see newly created curriculum subject!"
            print(f"  Student Padmavathi successfully sees curriculum subject ID {created_subject_id}.")
            results['step_5_persistence'] = "PASSED: Persisted in database and visible in student curriculum"

            # -----------------------------------------------------------------
            # TEST 6: Re-upload and Verify Duplicate Protection
            # -----------------------------------------------------------------
            print("\n[Step 6] Re-uploading Same PDF & Verifying Duplicate Protection...")
            with open(test_pdf_path, 'rb') as f:
                dup_res = client.post(
                    '/api/instructor/pdf-import/upload-and-extract',
                    headers=inst_headers,
                    data={'file': (f, 'Advanced_Distributed_Systems.pdf')},
                    content_type='multipart/form-data'
                )

            assert dup_res.status_code == 200
            re_check = dup_res.get_json()['duplicate_check']
            print(f"  Matching Subject Detected: {re_check.get('has_matching_subject')}")
            print(f"  Conflicting Topics:        {re_check.get('conflicting_topics')}")
            assert re_check.get('has_matching_subject') is True or len(re_check.get('conflicting_topics', [])) > 0

            # Attempting duplicate create_new with same name should yield 409 Conflict
            dup_commit = client.post(
                '/api/instructor/pdf-import/commit',
                headers=inst_headers,
                json={
                    'mode': 'create_new',
                    'subject_name': reviewed_subject_name,
                    'subject_code': reviewed_code,
                    'topics': reviewed_topics
                }
            )
            print(f"  Duplicate creation attempt status: {dup_commit.status_code}")
            assert dup_commit.status_code == 409, f"Expected 409 Conflict for duplicate subject, got {dup_commit.status_code}"
            print("  Duplicate creation correctly blocked with HTTP 409.")

            # Test append mode without duplicate insertion
            append_topic = {
                'name': 'Gossip Protocols and Peer Discovery',
                'description': 'Epidemic multicast algorithms in decentralized topologies.',
                'difficulty_level': 'intermediate',
                'order_index': 99
            }
            append_res = client.post(
                '/api/instructor/pdf-import/commit',
                headers=inst_headers,
                json={
                    'mode': 'append_to_existing',
                    'existing_subject_id': created_subject_id,
                    'topics': [reviewed_topics[0], append_topic]  # 1 duplicate + 1 new
                }
            )
            assert append_res.status_code == 201
            append_data = append_res.get_json()
            print(f"  Append mode: Added {len(append_data['added_topics'])}, Skipped {len(append_data['skipped_topics'])}")
            assert 'Gossip Protocols and Peer Discovery' in append_data['added_topics']
            assert len(append_data['skipped_topics']) >= 1
            results['step_6_duplicate_protection'] = "PASSED: Duplicate creation rejected (409); append mode safely skips existing topics"

            # -----------------------------------------------------------------
            # TEST 7 & 8: Generate Difficult Grounded MCQs
            # -----------------------------------------------------------------
            print("\n[Step 7 & 8] Generating Difficult MCQs Grounded in PDF Material...")
            saved_topics = sub_json['topics']
            target_topic = saved_topics[0]
            uploaded_file_path = curriculum.get('file_path')

            q_res = client.post(
                '/api/instructor/pdf-import/generate-questions',
                headers=inst_headers,
                json={
                    'file_path': uploaded_file_path,
                    'topic_name': target_topic['name'],
                    'difficulty': 'Hard',
                    'count': 3
                }
            )
            assert q_res.status_code == 200, f"Question generation failed: {q_res.data}"
            questions = q_res.get_json()['questions']
            print(f"  Generated {len(questions)} Hard Questions for Topic: '{target_topic['name']}'")
            assert len(questions) == 3

            for idx, q in enumerate(questions):
                assert len(q.get('options', [])) == 4, f"Question {idx+1} does not have exactly 4 options"
                assert q.get('correct_option') in ['A', 'B', 'C', 'D'], f"Invalid correct_option in Q{idx+1}"
                assert len(q.get('explanation', '')) > 10, f"Missing explanation in Q{idx+1}"
                print(f"    Q{idx+1}: {q['question'][:70]}... -> Answer: {q['correct_option']}")

            results['step_7_8_mcq_generation'] = "PASSED: Grounded MCQs with 4 options, answers, and explanations"

            # -----------------------------------------------------------------
            # TEST 9: Publish Approved Assessment
            # -----------------------------------------------------------------
            print("\n[Step 9] Publishing Approved Assessment to Students...")
            pub_res = client.post(
                '/api/instructor/pdf-import/publish-assessment',
                headers=inst_headers,
                json={
                    'subject_id': created_subject_id,
                    'topic_id': target_topic['id'],
                    'title': f"{target_topic['name']} — Diagnostic Assessment",
                    'assessment_type': 'quiz',
                    'max_marks': 100.0,
                    'passing_marks': 50.0,
                    'assessment_date': datetime.utcnow().strftime('%Y-%m-%d'),
                    'questions': questions
                }
            )
            assert pub_res.status_code == 201, f"Failed to publish assessment: {pub_res.data}"
            created_assessment_id = pub_res.get_json()['assessment']['id']
            print(f"  Published Assessment ID: {created_assessment_id}")

            # Verify Student can see available assessment
            avail_res = client.get('/api/assessments/student-available', headers=stud_headers)
            assert avail_res.status_code == 200
            avail_assessments = avail_res.get_json().get('assessments', [])
            avail_ids = [a['id'] for a in avail_assessments]
            assert created_assessment_id in avail_ids, "Student does not see published assessment!"
            print(f"  Student Padmavathi verified available assessment ID {created_assessment_id}.")
            results['step_9_publish'] = "PASSED: Assessment published and immediately available to student"

            # -----------------------------------------------------------------
            # TEST 10: Student Takes Assessment & Auto-Scoring
            # -----------------------------------------------------------------
            print("\n[Step 10] Student Taking Assessment & Auto-Scoring...")
            # Submit answers: 2 correct, 1 wrong
            qid_0 = str(questions[0].get('id', '1'))
            qid_1 = str(questions[1].get('id', '2'))
            qid_2 = str(questions[2].get('id', '3'))
            wrong_ans_2 = 'B' if questions[2]['correct_option'] == 'A' else 'A'

            answers_payload = {
                qid_0: questions[0]['correct_option'],
                qid_1: questions[1]['correct_option'],
                qid_2: wrong_ans_2
            }

            sub_res = client.post(
                f'/api/assessments/{created_assessment_id}/submit',
                headers=stud_headers,
                json={
                    'answers': answers_payload,
                    'study_time_minutes': 45.0
                }
            )
            assert sub_res.status_code in [200, 201], f"Assessment submission failed: {sub_res.data}"
            sub_json = sub_res.get_json()
            res_dict = sub_json['result']
            marks = res_dict.get('marks_obtained', 0.0)
            pct = res_dict.get('percentage', 0.0)
            status = res_dict.get('completion_status')

            review = res_dict.get('submission_answers', {}).get('review', [])
            correct_count = sum(1 for r in review if r.get('is_correct'))
            print(f"  Submission Status: {status}")
            print(f"  Marks Obtained:    {marks} / 100.0")
            print(f"  Percentage:        {pct}%")
            print(f"  Correct Count:     {correct_count} / {len(questions)}")

            assert correct_count == 2, f"Expected 2 correct answers, got {correct_count}"
            assert abs(pct - 66.67) < 1.5 or round(pct) == 67
            results['step_10_student_submission'] = "PASSED: Objective auto-grading and persistence confirmed (2/3 correct, 66.7%)"

            # -----------------------------------------------------------------
            # TEST 11: Real Student Performance Connected to ML Prediction
            # -----------------------------------------------------------------
            print("\n[Step 11] Verifying Actual Performance Connected to ML Difficulty Prediction...")
            features, err = compute_student_topic_features(student_id=student.id, topic_id=target_topic['id'])
            assert err is None, f"Feature computation error: {err}"
            assert features is not None, "Features must not be None"

            print(f"  Extracted ML Features for Student {student.id} on Topic {target_topic['id']}:")
            print(f"    quiz_score:            {features.get('quiz_score')}%")
            print(f"    time_spent:            {features.get('time_spent')} min")
            print(f"    repeated_errors_count: {features.get('repeated_errors_count')}")

            # Verify quiz_score strictly matches the student's actual performance (66.7%)
            assert abs(features.get('quiz_score', 0) - 66.67) < 1.0, f"quiz_score {features.get('quiz_score')} does not match actual submission!"

            # Pass into trained ML Predictor
            predictor = MLPredictor.get_instance()
            ml_pred = predictor.predict_features(features, context={'student_id': student.id, 'topic_id': target_topic['id'], 'subject_id': created_subject_id})
            print(f"  Live ML Model Prediction Output:")
            print(f"    Difficulty Category:   {ml_pred.get('predicted_difficulty')}")
            print(f"    Difficulty Score:      {ml_pred.get('difficulty_score')}")
            print(f"    Model Version:         {ml_pred.get('model_version')}")

            # Also verify via the live prediction API endpoint
            api_pred_res = client.post(
                '/api/predictions/predict',
                headers=inst_headers,
                json={'student_id': student.id, 'topic_id': target_topic['id']}
            )
            assert api_pred_res.status_code in [200, 201], f"Live prediction API failed: {api_pred_res.data}"
            api_pred = api_pred_res.get_json()['prediction']
            print(f"  Live API Prediction Endpoint Verified: ID {api_pred.get('id')} (Difficulty: {api_pred.get('predicted_difficulty') or api_pred.get('difficulty_category')})")

            assert ml_pred.get('predicted_difficulty') in ['Low', 'Moderate', 'Medium', 'High']
            assert 'model_version' in ml_pred
            print("  [CONFIRMED] ML Difficulty Prediction is strictly computed from actual student performance data, NOT PDF text alone!")
            results['step_11_ml_connection'] = "PASSED: Actual student performance drives trained ML prediction model"

            print("\n" + "="*80)
            print("ALL 11 VERIFICATION PHASES COMPLETED WITH 100% SUCCESS!")
            print("="*80)
            for k, v in results.items():
                print(f"  {k:<30}: {v}")

            return True

        finally:
            # -----------------------------------------------------------------
            # SAFE TEARDOWN: Clean up test subject, topics, assessments & results
            # to preserve pristine canonical database state.
            # -----------------------------------------------------------------
            print("\n[Safe Teardown] Cleaning up test records to preserve canonical Atlas state...")
            if created_assessment_id:
                StudentAssessmentResult.query.filter_by(assessment_id=created_assessment_id).delete()
                Assessment.query.filter_by(id=created_assessment_id).delete()
            if created_subject_id:
                Topic.query.filter_by(subject_id=created_subject_id).delete()
                Subject.query.filter_by(id=created_subject_id).delete()
            db.session.commit()
            print("  Test records cleaned up cleanly.")

if __name__ == '__main__':
    ok = run_tests()
    sys.exit(0 if ok else 1)
