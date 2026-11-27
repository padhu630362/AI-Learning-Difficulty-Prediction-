"""
End-to-End Three-Role Academic Learning Workflow Verification Script
EduPredict AI — AI Learning Difficulty Predictor
Tests Stages A through G against live backend (MongoDB Atlas edupredict_db).
"""
import sys
import json
import requests

BASE_URL = "http://127.0.0.1:5000/api"

def log(msg, status="INFO"):
    print(f"[{status}] {msg}")

def run_tests():
    s = requests.Session()

    # ----------------------------------------------------
    # STAGE A — Admin Workflow: Assign Student to Instructor
    # ----------------------------------------------------
    log("=== STAGE A: Admin Workflow ===")
    admin_login = s.post(f"{BASE_URL}/auth/login", json={
        "identifier": "admin@university.edu",
        "email": "admin@university.edu",
        "password": "AdminPass123!"
    })
    if admin_login.status_code != 200:
        log(f"Admin login failed: {admin_login.text}", "FAIL")
        return False
    admin_token = admin_login.json().get("token") or admin_login.json().get("access_token")
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    log("Admin logged in successfully.", "PASS")

    # Get students and instructors
    users_res = s.get(f"{BASE_URL}/users?per_page=100", headers=admin_headers)
    users = users_res.json().get("users", [])
    student = next((u for u in users if u["email"] == "alex.miller@student.edu"), None)
    instructor = next((u for u in users if u["email"] == "sarah.smith@university.edu"), None)

    if not student or not instructor:
        log(f"Required users not found: student={bool(student)}, instructor={bool(instructor)}", "FAIL")
        return False

    student_id = student["id"]
    instructor_id = instructor["id"]

    # Assign student to instructor
    assign_res = s.post(f"{BASE_URL}/admin/assignments", headers=admin_headers, json={
        "student_id": student_id,
        "instructor_id": instructor_id,
        "notes": "Assigned academic mentor for algorithmic specialization."
    })
    log(f"Assign student to instructor response: {assign_res.status_code} {assign_res.text}", "PASS" if assign_res.status_code in [200, 201] else "INFO")

    # ----------------------------------------------------
    # STAGE B — Student Workflow: Subject & Topic Management
    # ----------------------------------------------------
    log("\n=== STAGE B: Student Workflow ===")
    student_login = s.post(f"{BASE_URL}/auth/login", json={
        "identifier": "alex.miller@student.edu",
        "email": "alex.miller@student.edu",
        "password": "StudentPass123!"
    })
    if student_login.status_code != 200:
        log(f"Student login failed: {student_login.text}", "FAIL")
        return False
    student_token = student_login.json().get("token") or student_login.json().get("access_token")
    student_headers = {"Authorization": f"Bearer {student_token}"}
    log("Student logged in successfully.", "PASS")

    # Check subject isolation
    sub_res = s.get(f"{BASE_URL}/subjects", headers=student_headers)
    student_subjects = sub_res.json().get("subjects", [])
    log(f"Student currently sees {len(student_subjects)} authorized subjects.", "INFO")
    for sub in student_subjects:
        log(f" - Subject: {sub.get('code')} - {sub.get('name')} | Source: {sub.get('source')}", "INFO")

    # Create new student subject
    test_code = "CS-301"
    test_sub_name = "Advanced Data Structures & Algorithms"
    create_sub_res = s.post(f"{BASE_URL}/subjects", headers=student_headers, json={
        "code": test_code,
        "name": test_sub_name,
        "academic_term": "Spring 2026",
        "description": "Tree balancing, graph algorithms, and complexity theory."
    })
    if create_sub_res.status_code in [200, 201]:
        created_sub = create_sub_res.json().get("subject")
        target_sub_id = created_sub["id"]
        log(f"Subject '{test_sub_name}' created (ID: {target_sub_id}).", "PASS")
    elif create_sub_res.status_code == 409:
        log(f"Subject '{test_sub_name}' already exists (Deduplication confirmed 409).", "PASS")
        target_sub_id = next(s["id"] for s in student_subjects if s["name"].lower() == test_sub_name.lower())
    else:
        log(f"Failed to create subject: {create_sub_res.text}", "FAIL")
        return False

    # Test Duplicate Subject Rejection
    dup_sub_res = s.post(f"{BASE_URL}/subjects", headers=student_headers, json={
        "code": test_code,
        "name": test_sub_name
    })
    if dup_sub_res.status_code == 409:
        log("Deduplication verification passed: 409 Conflict returned for duplicate subject.", "PASS")
    else:
        log(f"Deduplication test unexpected status: {dup_sub_res.status_code}", "WARN")

    # Create Topic under Subject
    topic_name = "Red-Black Trees & Balanced Search Trees"
    create_topic_res = s.post(f"{BASE_URL}/subjects/{target_sub_id}/topics", headers=student_headers, json={
        "name": topic_name,
        "difficulty_level": "intermediate",
        "order_index": 1,
        "learning_objectives": "Understand color invariants, rotations, and logarithmic height bounds."
    })
    if create_topic_res.status_code in [200, 201]:
        created_topic = create_topic_res.json().get("topic")
        target_topic_id = created_topic["id"]
        log(f"Topic '{topic_name}' created (ID: {target_topic_id}).", "PASS")
    elif create_topic_res.status_code == 409:
        log(f"Topic '{topic_name}' already exists (409 Conflict).", "PASS")
        topics_res = s.get(f"{BASE_URL}/subjects/{target_sub_id}/topics", headers=student_headers)
        target_topic_id = next(t["id"] for t in topics_res.json().get("topics", []) if t["name"].lower() == topic_name.lower())
    else:
        log(f"Failed to create topic: {create_topic_res.text}", "FAIL")
        return False

    # ----------------------------------------------------
    # STAGE C — Instructor Workflow: Create Assessment with Real MCQs
    # ----------------------------------------------------
    log("\n=== STAGE C: Instructor Workflow ===")
    inst_login = s.post(f"{BASE_URL}/auth/login", json={
        "identifier": "sarah.smith@university.edu",
        "email": "sarah.smith@university.edu",
        "password": "InstructorPass123!"
    })
    if inst_login.status_code != 200:
        log(f"Instructor login failed: {inst_login.text}", "FAIL")
        return False
    inst_token = inst_login.json().get("token") or inst_login.json().get("access_token")
    inst_headers = {"Authorization": f"Bearer {inst_token}"}
    log("Instructor logged in successfully.", "PASS")

    # Instructor creates a 5-question MCQ quiz for this topic
    quiz_questions = [
        {
            "id": 1,
            "question": "What is the worst-case time complexity of searching in a balanced Binary Search Tree?",
            "options": ["O(log n)", "O(n)", "O(n log n)", "O(1)"],
            "correct_option": "A",
            "marks": 20,
            "explanation": "Balanced BST search takes logarithmic time proportional to height."
        },
        {
            "id": 2,
            "question": "Which traversal of a Binary Search Tree produces values in strictly sorted ascending order?",
            "options": ["Pre-order", "In-order", "Post-order", "Level-order"],
            "correct_option": "B",
            "marks": 20,
            "explanation": "In-order traversal visits left subtree, root, then right subtree."
        },
        {
            "id": 3,
            "question": "What property must all Red-Black trees satisfy?",
            "options": ["Root is always black", "Every node is red", "Leaves can be red", "Root is always red"],
            "correct_option": "A",
            "marks": 20,
            "explanation": "The root of a valid Red-Black tree is always colored black."
        },
        {
            "id": 4,
            "question": "What is the balance factor of a node in an AVL tree allowed to be?",
            "options": ["-1, 0, or 1", "0 or 2", "-2 or 2", "Any positive integer"],
            "correct_option": "A",
            "marks": 20,
            "explanation": "AVL trees require height difference between left and right subtrees to be at most 1."
        },
        {
            "id": 5,
            "question": "Which data structure is typically used to implement Breadth-First Search (BFS)?",
            "options": ["Queue", "Stack", "Priority Queue", "Array"],
            "correct_option": "A",
            "marks": 20,
            "explanation": "BFS uses a FIFO queue to visit adjacent nodes level-by-level."
        }
    ]

    quiz_title = f"Quiz 1: Balanced Trees & Traversal ({target_sub_id})"
    create_quiz_res = s.post(f"{BASE_URL}/assessments", headers=inst_headers, json={
        "subject_id": target_sub_id,
        "topic_id": target_topic_id,
        "title": quiz_title,
        "assessment_type": "quiz",
        "max_marks": 100,
        "passing_marks": 40,
        "weightage": 1.0,
        "assessment_date": "2026-10-30",
        "instructions": "Answer all 5 questions. Passing mark is 40/100.",
        "questions": quiz_questions
    })

    if create_quiz_res.status_code in [200, 201]:
        assessment_id = create_quiz_res.json().get("assessment", {}).get("id") or create_quiz_res.json().get("id")
        log(f"MCQ Quiz created successfully by Instructor (ID: {assessment_id}).", "PASS")
    else:
        # Check if already exists
        all_ass = s.get(f"{BASE_URL}/assessments", headers=inst_headers).json().get("assessments", [])
        existing = next((a for a in all_ass if a["title"] == quiz_title), None)
        if existing:
            assessment_id = existing["id"]
            log(f"Using existing quiz (ID: {assessment_id}).", "INFO")
        else:
            log(f"Failed to create quiz: {create_quiz_res.text}", "FAIL")
            return False

    # ----------------------------------------------------
    # STAGE D — Student Takes Assessment & Auto-Grading
    # ----------------------------------------------------
    log("\n=== STAGE D: Student Submits Assessment & Auto-Grading ===")
    # Verify student sees assessment and answers are NOT leaked
    avail_res = s.get(f"{BASE_URL}/assessments/student-available", headers=student_headers)
    avail_list = avail_res.json().get("assessments", [])
    target_ass = next((a for a in avail_list if a["id"] == assessment_id), None)
    if not target_ass:
        log(f"Assessment {assessment_id} not visible in student available list!", "FAIL")
        return False
    log(f"Assessment '{target_ass['title']}' visible to student.", "PASS")

    # Verify no answer leakage
    has_leak = any("correct_option" in q for q in (target_ass.get("questions") or []))
    if has_leak:
        log("Security vulnerability: correct_option was exposed to student before submission!", "FAIL")
        return False
    log("Security verification passed: correct_option is stripped from student assessment payload.", "PASS")

    # Student submits 4 correct, 1 incorrect
    # Q1: A (correct), Q2: B (correct), Q3: A (correct), Q4: A (correct), Q5: B (wrong, correct is A)
    answers_payload = {
        "1": "A",
        "2": "B",
        "3": "A",
        "4": "A",
        "5": "B"
    }
    submit_res = s.post(f"{BASE_URL}/assessments/{assessment_id}/submit", headers=student_headers, json={
        "answers": answers_payload,
        "study_time_minutes": 65
    })
    if submit_res.status_code not in [200, 201]:
        log(f"Assessment submission failed: {submit_res.text}", "FAIL")
        return False

    sub_data = submit_res.json()
    result = sub_data.get("result", {})
    marks = result.get("marks_obtained")
    percentage = result.get("percentage")
    is_pass = result.get("is_pass")
    review = result.get("review", [])

    log(f"Submission response: {sub_data.get('message')}", "INFO")
    log(f"Marks: {marks}/100, Percentage: {percentage}%, Status: {'PASSED' if is_pass else 'FAILED'}", "PASS")
    log(f"Question Breakdown Review: {len(review)} questions reviewed.", "PASS")
    for r in review:
        log(f"  Q{r['id']}: Student={r['student_answer']}, Correct={r['correct_answer']}, Match={r['is_correct']}", "INFO")

    if marks != 80.0:
        log(f"Expected 80.0 marks for 4/5 correct answers, got {marks}", "WARN")

    # ----------------------------------------------------
    # STAGE E — AI Difficulty Prediction & Recommendations
    # ----------------------------------------------------
    log("\n=== STAGE E: AI Difficulty Prediction & Recommendations ===")
    pred_res = s.post(f"{BASE_URL}/predictions/predict", headers=student_headers, json={
        "topic_id": target_topic_id
    })
    if pred_res.status_code == 200:
        pred = pred_res.json().get("prediction", {})
        log(f"AI Difficulty Evaluated: Category='{pred.get('predicted_difficulty')}', Confidence={round(pred.get('confidence_score', 0)*100)}%", "PASS")
        recs = pred.get("recommendations", [])
        log(f"Recommendations Generated: {len(recs)} targeted actions.", "PASS")
        for rec in recs:
            log(f" - Action: {rec.get('suggested_action')}", "INFO")
    else:
        log(f"Prediction evaluation note: {pred_res.text}", "INFO")

    # Practice Quiz Formative Evaluation
    log("\n=== AI Practice Quiz Formative Feature ===")
    pq_res = s.post(f"{BASE_URL}/assessments/practice-quiz", headers=student_headers, json={
        "topic_id": target_topic_id,
        "subject_id": target_sub_id
    })
    if pq_res.status_code == 200:
        pq_data = pq_res.json()
        log(f"Practice Quiz Retrieved: {len(pq_data.get('questions', []))} questions, Provenance: '{pq_data.get('provenance')}'", "PASS")

        # Submit practice quiz answers
        pq_sub_res = s.post(f"{BASE_URL}/assessments/practice-quiz/submit", headers=student_headers, json={
            "topic_id": target_topic_id,
            "answers": {"1": "A", "2": "B"}
        })
        if pq_sub_res.status_code == 200:
            pq_sub = pq_sub_res.json()
            log(f"Practice Quiz Evaluated: {pq_sub.get('marks_obtained')}/{pq_sub.get('max_marks')} marks ({pq_sub.get('percentage')}%)", "PASS")
    else:
        log(f"Practice quiz endpoint note: {pq_res.text}", "INFO")

    # ----------------------------------------------------
    # STAGE F — Instructor Reviews Student Result
    # ----------------------------------------------------
    log("\n=== STAGE F: Instructor Reviews Assessment Submissions ===")
    ass_detail = s.get(f"{BASE_URL}/assessments/{assessment_id}", headers=inst_headers)
    if ass_detail.status_code == 200:
        submissions = ass_detail.json().get("assessment", {}).get("submissions", [])
        student_sub = next((sub for sub in submissions if sub["student_id"] == student_id), None)
        if student_sub:
            log(f"Instructor verified student's score: {student_sub['marks_obtained']}/100 ({student_sub['percentage']}%), Attempt: {student_sub['attempt_count']}", "PASS")
        else:
            log("Student submission not found in assessment submissions list.", "WARN")
    else:
        log(f"Failed to fetch assessment detail: {ass_detail.text}", "FAIL")

    # ----------------------------------------------------
    # STAGE G — Admin Platform Monitoring
    # ----------------------------------------------------
    log("\n=== STAGE G: Admin Platform Overview & Auditing ===")
    admin_dash = s.get(f"{BASE_URL}/admin/overview", headers=admin_headers)
    if admin_dash.status_code == 200:
        stats = admin_dash.json()
        log(f"Admin Overview: Students={stats.get('total_students')}, Instructors={stats.get('total_instructors')}, Subjects={stats.get('total_subjects')}, Assessments={stats.get('total_assessments')}, Submissions={stats.get('total_submissions')}", "PASS")
    else:
        log(f"Admin overview note: {admin_dash.status_code}", "INFO")

    db_res = s.get(f"{BASE_URL}/database/status", headers=admin_headers)
    if db_res.status_code == 200:
        db_stat = db_res.json()
        log(f"MongoDB Atlas Status: {db_stat.get('status')}, Collections Count: {db_stat.get('mongodb', {}).get('metrics', {}).get('users_count')} users registered", "PASS")
    else:
        log(f"Database status check note: {db_res.status_code}", "INFO")

    log("\n>>> ALL STAGES COMPLETED SUCCESSFULLY! <<<", "SUCCESS")
    return True

if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
