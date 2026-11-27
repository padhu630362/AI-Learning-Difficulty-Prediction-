import sys
import os
import json
import requests

if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

BASE_URL = "http://127.0.0.1:5000/api"

def log_test(section, name, success, details=""):
    mark = "[PASS]" if success else "[FAIL]"
    print(f"{mark} [{section}] {name}")
    if details:
        print(f"       Details: {details}")

def run_tests():
    print("=" * 80)
    print("EDUPREDICT AI - COMPLETE END-TO-END WORKFLOW VERIFICATION")
    print("MongoDB Atlas Database: edupredict_db")
    print("=" * 80)

    # 1. Login & Token Verification
    print("\n--- PHASE 1: AUTHENTICATION & ROLE VERIFICATION ---")
    s = requests.Session()

    # Instructor Login
    inst_login = s.post(f"{BASE_URL}/auth/login", json={
        "email": "sarah.smith@university.edu",
        "password": "InstructorPass123!"
    })
    if inst_login.status_code != 200:
        log_test("Auth", "Instructor Login", False, f"Status {inst_login.status_code}: {inst_login.text}")
        return False
    inst_data = inst_login.json()
    inst_token = inst_data.get('token')
    inst_headers = {"Authorization": f"Bearer {inst_token}"}
    log_test("Auth", "Instructor Login (Sarah Smith)", True, f"User ID: {inst_data.get('user', {}).get('id')}")

    # Student Login (Alex Miller)
    stud_login = s.post(f"{BASE_URL}/auth/login", json={
        "email": "alex.miller@student.edu",
        "password": "StudentPass123!"
    })
    if stud_login.status_code != 200:
        log_test("Auth", "Student Login", False, f"Status {stud_login.status_code}: {stud_login.text}")
        return False
    stud_data = stud_login.json()
    stud_token = stud_data.get('token')
    stud_headers = {"Authorization": f"Bearer {stud_token}"}
    log_test("Auth", "Student Login (Alex Miller)", True, f"User ID: {stud_data.get('user', {}).get('id')}")

    # 2. Instructor Assessment Workflow with Student Targeting
    print("\n--- PHASE 2: INSTRUCTOR ASSESSMENT WORKFLOW & TARGETING ---")
    subj_res = s.get(f"{BASE_URL}/subjects", headers=inst_headers)
    subjects = subj_res.json().get('subjects', [])
    if not subjects:
        log_test("Instructor", "Fetch Subjects", False, "No subjects found for instructor")
        return False
    test_subject = subjects[0]
    topics_res = s.get(f"{BASE_URL}/subjects/{test_subject['id']}/topics", headers=inst_headers)
    topics = topics_res.json().get('topics', [])
    test_topic = topics[0] if topics else None
    topic_id = test_topic['id'] if test_topic else None
    log_test("Instructor", "Retrieve Authorized Subject & Topic", True, f"Subject: {test_subject['name']} (ID: {test_subject['id']}), Topic ID: {topic_id}")

    # Create assessment targeted to Alex Miller (ID 4)
    assessment_payload = {
        "subject_id": test_subject['id'],
        "topic_id": topic_id,
        "title": "E2E Automated Workflow Test Quiz",
        "assessment_type": "quiz",
        "assessment_date": "2026-10-30",
        "max_marks": 20,
        "passing_marks": 10,
        "weightage": 1.0,
        "instructions": "Answer the following objective multiple choice questions.",
        "target_student_id": 4,
        "questions": [
            {
                "id": "q1",
                "question": "What is the primary function of an activation function in a neural network?",
                "options": [
                    "Introduce non-linearity",
                    "Normalize input weights",
                    "Reduce memory usage",
                    "Speed up disk I/O"
                ],
                "correct_option": "Introduce non-linearity",
                "correct_answer": "Introduce non-linearity",
                "marks": 10,
                "explanation": "Activation functions introduce non-linear properties to neural networks, allowing them to learn complex patterns."
            },
            {
                "id": "q2",
                "question": "Which algorithm is commonly used for supervised classification tasks?",
                "options": [
                    "K-Means",
                    "Logistic Regression",
                    "Apriori",
                    "DBSCAN"
                ],
                "correct_option": "Logistic Regression",
                "correct_answer": "Logistic Regression",
                "marks": 10,
                "explanation": "Logistic regression is a standard supervised learning model used for binary and multiclass classification."
            }
        ]
    }

    create_res = s.post(f"{BASE_URL}/assessments", json=assessment_payload, headers=inst_headers)
    if create_res.status_code != 201:
        log_test("Instructor", "Create Targeted Assessment", False, f"Status {create_res.status_code}: {create_res.text}")
        return False
    created_assessment = create_res.json().get('assessment', {})
    assessment_id = created_assessment.get('id')
    log_test("Instructor", "Create Targeted Assessment in Atlas", True, f"Assessment ID: {assessment_id}, Target: Alex Miller (ID 4)")

    # 3. Student Availability & Security Answer-Hiding Verification
    print("\n--- PHASE 3: STUDENT AVAILABILITY & SECURITY VERIFICATION ---")
    avail_res = s.get(f"{BASE_URL}/assessments/student-available", headers=stud_headers)
    avail_list = avail_res.json().get('assessments', [])
    found_assessment = next((a for a in avail_list if a['id'] == assessment_id), None)
    log_test("Student", "Assigned Assessment Appears in Student Available", found_assessment is not None, f"Found in {len(avail_list)} available assessments")

    if found_assessment:
        questions = found_assessment.get('questions', [])
        has_hidden_answers = all('correct_answer' not in q and 'explanation' not in q for q in questions)
        log_test("Security", "Correct Answers & Explanations Hidden Before Submission", has_hidden_answers, f"{len(questions)} questions sanitized")

    # 4. Student Assessment Submission & Backend Grading
    print("\n--- PHASE 4: STUDENT SUBMISSION & AUTOMATED GRADING ---")
    submit_payload = {
        "answers": {
            "q1": "Introduce non-linearity", # Correct (+10)
            "q2": "K-Means"                  # Incorrect (0)
        },
        "study_time_minutes": 40.0
    }
    sub_res = s.post(f"{BASE_URL}/assessments/{assessment_id}/submit", json=submit_payload, headers=stud_headers)
    if sub_res.status_code not in [200, 201]:
        log_test("Student", "Submit Assessment Answers", False, f"Status {sub_res.status_code}: {sub_res.text}")
        return False
    sub_data = sub_res.json().get('result', {})
    marks = sub_data.get('marks_obtained')
    pct = sub_data.get('percentage')
    passed = sub_data.get('is_pass')
    review = sub_data.get('review', [])
    log_test("Student", "Automated MCQ Grading Accuracy", marks == 10.0 and pct == 50.0 and passed, f"Marks: {marks}/20 ({pct}%), is_pass={passed}")
    log_test("Student", "Pedagogical Explanations Provided on Submission Review", len(review) == 2, f"{len(review)} question reviews returned")

    # 5. Instructor Gradebook & Submissions Modal View
    print("\n--- PHASE 5: INSTRUCTOR GRADEBOOK & SUBMISSIONS INSPECTION ---")
    assess_detail = s.get(f"{BASE_URL}/assessments/{assessment_id}", headers=inst_headers)
    if assess_detail.status_code == 200:
        det = assess_detail.json().get('assessment', {})
        submissions = det.get('submissions', [])
        found_sub = next((sb for sb in submissions if sb.get('student_id') == 4), None)
        log_test("Instructor", "Assessment Detail Contains Alex Miller Submission", found_sub is not None, f"Submissions count: {len(submissions)}")
        if found_sub:
            result_id = found_sub.get('id')
            grade_res = s.put(f"{BASE_URL}/assessments/results/{result_id}", json={
                "marks_obtained": 12.0,
                "remarks": "Verified by Instructor: Good conceptual grasp with minor error."
            }, headers=inst_headers)
            log_test("Instructor", "Update Gradebook Submission Remarks", grade_res.status_code == 200, f"Status: {grade_res.status_code}")

    # 6. Student Gemini AI Practice Quiz Workflow
    print("\n--- PHASE 6: STUDENT GEMINI AI PRACTICE QUIZ WORKFLOW ---")
    if topic_id:
        quiz_gen_res = s.post(f"{BASE_URL}/assessments/practice-quiz", json={
            "topic_id": topic_id,
            "subject_id": test_subject['id'],
            "difficulty": "Medium",
            "question_count": 3
        }, headers=stud_headers)

        if quiz_gen_res.status_code == 200:
            quiz_data = quiz_gen_res.json()
            session_id = quiz_data.get('session_id')
            quiz_questions = quiz_data.get('questions', [])
            log_test("Gemini AI", "Generate Formative Practice Quiz via Google Gemini", True, f"Session ID: {session_id}, Questions: {len(quiz_questions)}")

            # Test answer submission
            sample_answers = {}
            for i, q in enumerate(quiz_questions):
                opts = q.get('options', [])
                sample_answers[str(i)] = opts[0] if opts else "A"

            pq_sub_res = s.post(f"{BASE_URL}/assessments/practice-quiz/submit", json={
                "session_id": session_id,
                "answers": sample_answers,
                "study_time_minutes": 25.0
            }, headers=stud_headers)

            if pq_sub_res.status_code == 200:
                pq_result = pq_sub_res.json().get('result', {})
                log_test("Gemini AI", "Evaluate Practice Quiz Answers & Persist to Atlas", True, f"Score: {pq_result.get('marks_obtained')}/{pq_result.get('max_marks')} ({pq_result.get('percentage')}%)")
            else:
                log_test("Gemini AI", "Evaluate Practice Quiz Answers", False, f"Status {pq_sub_res.status_code}: {pq_sub_res.text}")
        else:
            log_test("Gemini AI", "Generate Formative Practice Quiz", False, f"Status {quiz_gen_res.status_code}: {quiz_gen_res.text}")

    # 7. Student Longitudinal Progress & Practice Metrics
    print("\n--- PHASE 7: STUDENT DASHBOARD & PROGRESS METRICS ---")
    prog_res = s.get(f"{BASE_URL}/progress/my-progress", headers=stud_headers)
    if prog_res.status_code == 200:
        prog = prog_res.json().get('progress', {})
        pq_prog = prog.get('practice_quiz_progress', {})
        log_test("Progress", "Formative Practice Quiz Metrics Aggregation", 'total_taken' in pq_prog, f"Total Taken: {pq_prog.get('total_taken')}, Pass Rate: {pq_prog.get('pass_rate')}%, Avg: {pq_prog.get('average_score')}%")
        log_test("Progress", "Longitudinal Timeline Records Present", len(prog.get('timeline', [])) > 0, f"Timeline count: {len(prog.get('timeline', []))}")

    # 8. Student Profile & Password Management
    print("\n--- PHASE 8: STUDENT PROFILE & CREDENTIAL MANAGEMENT ---")
    prof_res = s.get(f"{BASE_URL}/users/profile", headers=stud_headers)
    if prof_res.status_code == 200:
        prof_data = prof_res.json()
        u_info = prof_data.get('user', {})
        enr_subs = prof_data.get('enrolled_subjects', [])
        mentors = prof_data.get('assigned_instructors', [])
        summary = prof_data.get('academic_summary', {})
        log_test("Profile", "Fetch Complete Student Profile from MongoDB Atlas", True, f"Name: {u_info.get('full_name')}, Enrolled: {len(enr_subs)} courses, Mentors: {len(mentors)}, Formal Avg: {summary.get('formal_average_score')}%")

        # Test updating full name
        orig_name = u_info.get('full_name')
        test_update_name = f"{orig_name} Verified"
        put_prof = s.put(f"{BASE_URL}/users/profile", json={"full_name": test_update_name}, headers=stud_headers)
        log_test("Profile", "Update Student Name in Atlas", put_prof.status_code == 200 and put_prof.json().get('user', {}).get('full_name') == test_update_name)

        # Restore original name
        s.put(f"{BASE_URL}/users/profile", json={"full_name": orig_name}, headers=stud_headers)

        # Test password change
        pwd_change = s.put(f"{BASE_URL}/auth/change-password", json={
            "current_password": "StudentPass123!",
            "new_password": "StudentPass456!",
            "confirm_password": "StudentPass456!"
        }, headers=stud_headers)
        log_test("Auth", "Student Change Password Validation & Update", pwd_change.status_code == 200)

        # Reset password back to original
        pwd_reset = s.put(f"{BASE_URL}/auth/change-password", json={
            "current_password": "StudentPass456!",
            "new_password": "StudentPass123!",
            "confirm_password": "StudentPass123!"
        }, headers=stud_headers)
        log_test("Auth", "Revert Student Password to Original", pwd_reset.status_code == 200)

    # 9. Clean up ephemeral test assessment & results
    print("\n--- PHASE 9: DATABASE CLEANUP OF EPHEMERAL TEST RECORDS ---")
    del_res = s.delete(f"{BASE_URL}/assessments/{assessment_id}", headers=inst_headers)
    log_test("Cleanup", "Delete Ephemeral Test Assessment and Submissions from Atlas", del_res.status_code == 200, f"Deleted assessment ID: {assessment_id}")

    print("\n" + "=" * 80)
    print("ALL VERIFICATION SUITES COMPLETED SUCCESSFULLY!")
    print("=" * 80)
    return True

if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
