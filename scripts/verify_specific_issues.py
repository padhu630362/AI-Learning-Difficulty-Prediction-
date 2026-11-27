import os
import sys
import time
import json
import requests

BASE_URL = 'http://127.0.0.1:5000'

def test_specific_areas():
    print("=== DEEP VERIFICATION OF TARGET FUNCTIONALITIES ===")
    
    # Logins
    stu_res = requests.post(f"{BASE_URL}/api/auth/login", json={"username": "alex.miller@student.edu", "password": "StudentPass123!"})
    stu_token = stu_res.json().get('token')
    stu_headers = {"Authorization": f"Bearer {stu_token}"}
    
    inst_res = requests.post(f"{BASE_URL}/api/auth/login", json={"username": "sarah.smith@university.edu", "password": "InstructorPass123!"})
    inst_token = inst_res.json().get('token')
    inst_headers = {"Authorization": f"Bearer {inst_token}"}
    
    adm_res = requests.post(f"{BASE_URL}/api/auth/login", json={"username": "admin@university.edu", "password": "AdminPass123!"})
    adm_token = adm_res.json().get('token')
    adm_headers = {"Authorization": f"Bearer {adm_token}"}

    # -------------------------------------------------------------
    # 1. SMART PDF IMPORT: EXTRACT & COMMIT
    # -------------------------------------------------------------
    print("\n--- A. Smart PDF Syllabus Upload & Commit ---")
    test_pdf = os.path.abspath("backend/data/test_syllabus.pdf")
    with open(test_pdf, 'rb') as f:
        pdf_res = requests.post(
            f"{BASE_URL}/api/instructor/pdf-import/upload-and-extract",
            headers=inst_headers,
            files={"file": (os.path.basename(test_pdf), f, "application/pdf")}
        )
    print(f"Extract Status: {pdf_res.status_code}")
    extract_json = pdf_res.json()
    curr = extract_json.get('curriculum', {})
    subject_name = curr.get('subject_name', 'Advanced Distributed Systems')
    subject_code = curr.get('subject_code', 'CS502')
    topics = curr.get('topics', [])
    print(f"Extracted Subject: {subject_name} ({subject_code}), Topics count: {len(topics)}")
    
    # Test Commit (using unique name if exists)
    unique_sub_name = f"{subject_name} Test {int(time.time())}"
    commit_payload = {
        "mode": "create_new",
        "subject_name": unique_sub_name,
        "subject_code": f"DS{int(time.time()) % 1000}",
        "description": curr.get('description', 'Test Description'),
        "topics": topics
    }
    commit_res = requests.post(
        f"{BASE_URL}/api/instructor/pdf-import/commit",
        headers=inst_headers,
        json=commit_payload
    )
    print(f"Commit Status: {commit_res.status_code}, Message: {commit_res.json().get('message')}")
    saved_subj = commit_res.json().get('subject')
    if saved_subj:
        print(f"Created Subject ID: {saved_subj.get('id')}, Topics saved: {len(saved_subj.get('topics', []))}")

    # -------------------------------------------------------------
    # 2. AI PRACTICE QUIZ: GENERATION, CODE EXECUTION & SUBMISSION
    # -------------------------------------------------------------
    print("\n--- B. AI Practice Quiz: Generation, Execution, Submission ---")
    quiz_res = requests.post(f"{BASE_URL}/api/assessments/practice-quiz", headers=stu_headers, json={
        "subject_id": 1,
        "topic_id": 1,
        "difficulty": "Medium",
        "question_count": 3,
        "question_type": "mixed"
    })
    print(f"Quiz Generation Status: {quiz_res.status_code}")
    quiz_json = quiz_res.json()
    session_id = quiz_json.get('session_id')
    questions = quiz_json.get('questions', [])
    print(f"Session ID: {session_id}, Questions: {len(questions)}")
    for q in questions:
        print(f"  - Q{q.get('id')} [{q.get('question_type')}]: {q.get('question')[:60]}...")

    # Test practice code execution on the programming question (if present)
    prog_q = next((q for q in questions if q.get('question_type') == 'programming'), None)
    if prog_q:
        q_id = prog_q.get('id')
        code_run_res = requests.post(f"{BASE_URL}/api/assessments/practice-quiz/run-code", headers=stu_headers, json={
            "session_id": session_id,
            "question_id": q_id,
            "language": "python",
            "code": "print('8 6')",
            "custom_input": "2 5"
        })
        print(f"Code Run Status: {code_run_res.status_code}, Output: {code_run_res.json()}")

    # Test quiz submission
    answers_payload = {
        "1": "O(1)",
        "2": "Contiguous memory allows constant time O(1) random index access via base address arithmetic.",
        "3": "print('8 6')"
    }
    submit_res = requests.post(f"{BASE_URL}/api/assessments/practice-quiz/submit", headers=stu_headers, json={
        "session_id": session_id,
        "answers": answers_payload,
        "time_spent_seconds": 120
    })
    print(f"Quiz Submission Status: {submit_res.status_code}")
    submit_json = submit_res.json()
    print(f"Score: {submit_json.get('score')}/{submit_json.get('total_marks')} ({submit_json.get('percentage')}%), Feedback items: {len(submit_json.get('feedback', []))}")

    # -------------------------------------------------------------
    # 3. ADMIN STUDENT DIRECTORY & ASSIGNMENTS
    # -------------------------------------------------------------
    print("\n--- C. Admin Student Directory & Assignments ---")
    stus_res = requests.get(f"{BASE_URL}/api/users/students", headers=adm_headers)
    print(f"GET /api/users/students Status: {stus_res.status_code}, Students: {len(stus_res.json().get('students', [])) if stus_res.ok else stus_res.text}")
    
    users_res = requests.get(f"{BASE_URL}/api/users?per_page=100", headers=adm_headers)
    print(f"GET /api/users Status: {users_res.status_code}, Total Users: {users_res.json().get('total') if users_res.ok else users_res.text}")

    assign_res = requests.get(f"{BASE_URL}/api/admin/assignments", headers=adm_headers)
    print(f"GET /api/admin/assignments Status: {assign_res.status_code}")
    assignments = assign_res.json().get('assignments', [])
    print(f"Active Assignments Count: {len(assignments)}")

    # Test creating assignment: assign student Alex to Instructor Sarah for a subject
    if saved_subj:
        test_assign_payload = {
            "student_id": stu_res.json().get('user', {}).get('id'),
            "instructor_id": inst_res.json().get('user', {}).get('id'),
            "subject_id": saved_subj.get('id')
        }
        create_assign_res = requests.post(f"{BASE_URL}/api/admin/assignments", headers=adm_headers, json=test_assign_payload)
        print(f"Create Assignment Status: {create_assign_res.status_code}, Msg: {create_assign_res.json().get('message')}")
        new_assign_id = create_assign_res.json().get('assignment', {}).get('id')
        
        # Test delete assignment
        if new_assign_id:
            del_assign_res = requests.delete(f"{BASE_URL}/api/admin/assignments/{new_assign_id}", headers=adm_headers)
            print(f"Delete Assignment Status: {del_assign_res.status_code}, Msg: {del_assign_res.json().get('message')}")

    # -------------------------------------------------------------
    # 4. ADMIN DATASET & MODEL DIAGNOSTICS
    # -------------------------------------------------------------
    print("\n--- D. Admin Datasets & ML Diagnostics ---")
    ds_res = requests.get(f"{BASE_URL}/api/datasets", headers=adm_headers)
    print(f"Datasets Status: {ds_res.status_code}, Count: {len(ds_res.json().get('datasets', [])) if ds_res.ok else ds_res.text}")

    models_res = requests.get(f"{BASE_URL}/api/models/active", headers=adm_headers)
    print(f"Active Model Status: {models_res.status_code}, Version: {models_res.json().get('model', {}).get('version') if models_res.ok else models_res.text}")

    hist_res = requests.get(f"{BASE_URL}/api/models/history", headers=adm_headers)
    print(f"Model History Status: {hist_res.status_code}, History count: {len(hist_res.json().get('history', [])) if hist_res.ok else hist_res.text}")

    print("\n=== SPECIFIC AREAS VERIFICATION COMPLETED ===")

if __name__ == '__main__':
    test_specific_areas()

