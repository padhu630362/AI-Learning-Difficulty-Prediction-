import os
import sys
import time
import json
import requests

BASE_URL = 'http://127.0.0.1:5000'

def test_api_workflows():
    print("=== TESTING COMPLETE BACKEND & FRONTEND WORKFLOWS ===")
    
    # 1. Auth: Student, Instructor, Admin Login
    print("\n--- 1. Authentication ---")
    stu_res = requests.post(f"{BASE_URL}/api/auth/login", json={
        "username": "alex.miller@student.edu",
        "password": "StudentPass123!"
    })
    print("Student Login:", stu_res.status_code, stu_res.json().get('user', {}).get('role'))
    stu_token = stu_res.json().get('token')
    stu_headers = {"Authorization": f"Bearer {stu_token}"}
    
    inst_res = requests.post(f"{BASE_URL}/api/auth/login", json={
        "username": "sarah.smith@university.edu",
        "password": "InstructorPass123!"
    })
    print("Instructor Login:", inst_res.status_code, inst_res.json().get('user', {}).get('role'))
    inst_token = inst_res.json().get('token')
    inst_headers = {"Authorization": f"Bearer {inst_token}"}
    
    adm_res = requests.post(f"{BASE_URL}/api/auth/login", json={
        "username": "admin@university.edu",
        "password": "AdminPass123!"
    })
    print("Admin Login:", adm_res.status_code, adm_res.json().get('user', {}).get('role'))
    adm_token = adm_res.json().get('token')
    adm_headers = {"Authorization": f"Bearer {adm_token}"}

    # 2. Forgot Password Request
    print("\n--- 2. Forgot Password OTP ---")
    otp_req = requests.post(f"{BASE_URL}/api/auth/forgot-password", json={
        "identifier": "alex.miller@student.edu"
    })
    print("Forgot Password request:", otp_req.status_code, otp_req.json().get('message'))

    # 3. Student Predictions & Dashboard Data
    print("\n--- 3. Student Predictions & Topic Analysis ---")
    stu_dash = requests.get(f"{BASE_URL}/api/student/dashboard", headers=stu_headers)
    print("Student Dashboard:", stu_dash.status_code, "Keys:", list(stu_dash.json().keys()) if stu_dash.ok else stu_dash.text)
    
    stu_analysis = requests.get(f"{BASE_URL}/api/student/topics", headers=stu_headers)
    print("Student Topics / Analysis:", stu_analysis.status_code, "Count:", len(stu_analysis.json()) if isinstance(stu_analysis.json(), list) else "not a list")

    # 4. Code Execution (Compiler)
    print("\n--- 4. Code Execution Compiler ---")
    code_res = requests.post(f"{BASE_URL}/api/compiler/run", headers=stu_headers, json={
        "language": "python",
        "code": "print('Dynamic Array Simulator Output: Cap=8, Copies=6')",
        "stdin": ""
    })
    print("Compiler execution:", code_res.status_code, code_res.json())

    # 5. AI Practice Quiz Generation & Evaluation
    print("\n--- 5. AI Practice Quiz Generation ---")
    quiz_res = requests.post(f"{BASE_URL}/api/assessments/practice-quiz", headers=stu_headers, json={
        "subject_id": 1,
        "topic_id": 1,
        "difficulty": "Medium",
        "question_count": 3,
        "question_type": "mixed"
    })
    print("Practice Quiz Status:", quiz_res.status_code)
    quiz_data = quiz_res.json()
    questions = quiz_data.get('questions', [])
    print(f"Generated {len(questions)} questions: types={[q.get('question_type') for q in questions]}")

    # 6. Instructor Subjects, Topics & PDF Import
    print("\n--- 6. Instructor Subjects & PDF Import ---")
    subj_list = requests.get(f"{BASE_URL}/api/subjects", headers=inst_headers)
    print("Subjects count:", len(subj_list.json()) if subj_list.ok else subj_list.text)

    # PDF upload and extract
    test_pdf = os.path.abspath("backend/data/test_syllabus.pdf")
    if os.path.exists(test_pdf):
        with open(test_pdf, 'rb') as f:
            pdf_res = requests.post(
                f"{BASE_URL}/api/instructor/pdf-import/upload-and-extract",
                headers=inst_headers,
                files={"file": (os.path.basename(test_pdf), f, "application/pdf")}
            )
        print("PDF Upload & Extract:", pdf_res.status_code, "Subject:", pdf_res.json().get('curriculum', {}).get('subject_name'))
        
        # Test commit
        curr = pdf_res.json().get('curriculum')
        if curr:
            commit_res = requests.post(
                f"{BASE_URL}/api/instructor/pdf-import/commit",
                headers=inst_headers,
                json={"curriculum": curr}
            )
            print("PDF Commit:", commit_res.status_code, commit_res.json().get('message'))
    else:
        print("Test PDF not found at:", test_pdf)

    # 7. Instructor Assessments & Questions
    print("\n--- 7. Instructor Assessments ---")
    assess_res = requests.get(f"{BASE_URL}/api/assessments", headers=inst_headers)
    print("Existing assessments count:", len(assess_res.json()) if assess_res.ok else assess_res.text)

    # 8. Admin User Search, Role Management, Activation Toggle
    print("\n--- 8. Admin User Governance ---")
    users_res = requests.get(f"{BASE_URL}/api/users", headers=adm_headers)
    print("Users count:", len(users_res.json()) if users_res.ok else users_res.text)

    # Admin Assignments
    assign_res = requests.get(f"{BASE_URL}/api/admin/assignments", headers=adm_headers)
    print("Assignments count:", len(assign_res.json().get('assignments', [])) if assign_res.ok and isinstance(assign_res.json(), dict) else (len(assign_res.json()) if isinstance(assign_res.json(), list) else assign_res.status_code))

    # Admin Models
    models_res = requests.get(f"{BASE_URL}/api/admin/models", headers=adm_headers)
    print("Models diagnostics:", models_res.status_code, "Active baseline:", models_res.json().get('active_model', {}).get('version') if models_res.ok else models_res.text)

    # Admin Datasets
    data_res = requests.get(f"{BASE_URL}/api/admin/datasets", headers=adm_headers)
    print("Datasets:", data_res.status_code, "Files:", data_res.json().get('datasets', []) if data_res.ok else data_res.text)

    print("\n=== BACKEND CHECKS FINISHED ===")

if __name__ == '__main__':
    test_api_workflows()

