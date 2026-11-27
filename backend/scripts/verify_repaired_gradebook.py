import requests
import json
import sys

BASE_URL = "http://127.0.0.1:5000"

def run_test():
    print("=" * 60)
    print("VERIFYING INSTRUCTOR ASSESSMENTS & GRADEBOOK REPAIR")
    print("=" * 60)
    
    # 1. Login as Dr. Sarah Smith (Instructor)
    print("\n[Step 1] Logging in as Dr. Sarah Smith...")
    res = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": "sarah.smith@university.edu",
        "password": "InstructorPass123!"
    })
    if res.status_code != 200:
        print(f"FAILED to login as Sarah Smith: {res.status_code} {res.text}")
        return False
    
    instructor_token = res.json().get('token') or res.json().get('access_token')
    headers_inst = {"Authorization": f"Bearer {instructor_token}"}
    print(" Instructor login successful.")

    # 2. Check assessment visibility scoping
    print("\n[Step 2] Verifying Dr. Sarah Smith sees ONLY authorized assessments...")
    res = requests.get(f"{BASE_URL}/api/assessments", headers=headers_inst)
    if res.status_code != 200:
        print(f"FAILED to fetch assessments: {res.status_code}")
        return False
    
    assessments_data = res.json()
    assessments = assessments_data.get('assessments', assessments_data) if isinstance(assessments_data, dict) else assessments_data
    print(f" Total assessments visible to Dr. Sarah Smith: {len(assessments)}")
    math_assessments = [a for a in assessments if "MATH" in a.get('subject_code', '') or "Subspaces" in a.get('title', '')]
    if math_assessments:
        print(f"FAILED: Prof. Alan Davis's MATH assessments leaked to Dr. Sarah Smith: {[a['title'] for a in math_assessments]}")
        return False
    print(" PASSED: Zero unauthorized cross-instructor assessments visible.")

    # 3. Verify Subject Selector API returns authorized subjects
    print("\n[Step 3] Verifying Subject Selector returns authorized subjects...")
    res = requests.get(f"{BASE_URL}/api/subjects", headers=headers_inst)
    if res.status_code != 200:
        print(f"FAILED to fetch subjects: {res.status_code}")
        return False
    
    subjects_data = res.json()
    subjects = subjects_data.get('subjects', subjects_data) if isinstance(subjects_data, dict) else subjects_data
    subject_codes = [s['code'] for s in subjects]
    print(f" Authorized subjects returned: {subject_codes}")
    if "MATH201" in subject_codes:
        print("FAILED: MATH201 leaked into Dr. Sarah Smith's subject list!")
        return False
    if "CS-301" not in subject_codes and "CS101" not in subject_codes:
        print("FAILED: Expected CS-301 or CS101 in Dr. Sarah Smith's subject list.")
        return False
    print(" PASSED: Subject selector displays only authorized subjects.")

    target_subject = next((s for s in subjects if s['code'] == 'CS-301'), subjects[0])
    target_subject_id = target_subject['id']
    print(f" Selected target subject: {target_subject['code']} (ID: {target_subject_id})")

    # 4. Verify Topic Selector API returns topics for selected subject
    print(f"\n[Step 4] Verifying Topic Selector for subject ID {target_subject_id}...")
    res = requests.get(f"{BASE_URL}/api/subjects/{target_subject_id}/topics", headers=headers_inst)
    if res.status_code != 200:
        print(f"FAILED to fetch topics: {res.status_code}")
        return False
    
    topics_data = res.json()
    topics = topics_data.get('topics', topics_data) if isinstance(topics_data, dict) else topics_data
    print(f" Topics found for {target_subject['code']}: {len(topics)} topics")
    for t in topics[:3]:
        print(f"   - Topic ID {t['id']}: {t.get('name', t.get('title'))}")
    
    selected_topic_id = topics[0]['id'] if topics else None

    # 5. Create a real custom assessment with manual questions (No sample / quick fill)
    print("\n[Step 5] Creating manual assessment with custom questions...")
    test_title = "Manual Verification Quiz: Algorithmic Complexity"
    payload = {
        "title": test_title,
        "assessment_type": "quiz",
        "subject_id": str(target_subject_id),  # Test stringified ID handling from React <select>
        "topic_id": str(selected_topic_id) if selected_topic_id else None,
        "assessment_date": "2026-11-15",
        "max_marks": 20,
        "passing_marks": 10,
        "weightage": 10,
        "instructions": "Answer all questions manually without quick fill.",
        "questions": [
            {
                "id": 1,
                "question": "What is the worst-case time complexity of QuickSort?",
                "options": ["O(N)", "O(N log N)", "O(N^2)", "O(1)"],
                "correct_option": "C",
                "marks": 10,
                "explanation": "QuickSort degrades to O(N^2) with worst-case pivot selection."
            },
            {
                "id": 2,
                "question": "Which data structure uses LIFO ordering?",
                "options": ["Queue", "Stack", "Priority Queue", "Array"],
                "correct_option": "B",
                "marks": 10,
                "explanation": "A stack operates on Last-In, First-Out (LIFO)."
            }
        ]
    }
    
    res = requests.post(f"{BASE_URL}/api/assessments", json=payload, headers=headers_inst)
    if res.status_code != 201:
        print(f"FAILED to create assessment: {res.status_code} {res.text}")
        return False
    
    resp_json = res.json()
    created_assessment = resp_json.get('assessment', resp_json)
    created_id = created_assessment['id']
    print(f" PASSED: Created assessment ID {created_id}: '{created_assessment['title']}' with {len(created_assessment.get('questions', []))} manual questions.")

    # 6. Student Alex Miller takes the assessment
    print("\n[Step 6] Student Alex Miller submits answers to the manual assessment...")
    res = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": "alex.miller@student.edu",
        "password": "StudentPass123!"
    })
    if res.status_code != 200:
        print(f"FAILED to login as Alex Miller: {res.status_code}")
        return False
    student_data = res.json()
    student_token = student_data.get('token') or student_data.get('access_token')
    student_id = student_data.get('user', {}).get('id', 3)
    student_headers = {"Authorization": f"Bearer {student_token}"}

    # Submit: 1 correct ("C" for Q1), 1 incorrect ("A" instead of "B" for Q2) -> Expected score: 10 / 20 = 50%
    submit_payload = {
        "answers": {"1": "C", "2": "A"},
        "time_spent": 180
    }
    res = requests.post(f"{BASE_URL}/api/assessments/{created_id}/submit", json=submit_payload, headers=student_headers)
    if res.status_code not in (200, 201):
        print(f"FAILED to submit assessment: {res.status_code} {res.text}")
        return False
    
    sub_data = res.json()
    sub_result = sub_data.get('result', sub_data)
    print(f" Student submission processed. Score: {sub_result.get('marks_obtained')} / 20 (Percentage: {sub_result.get('percentage')}%)")
    if sub_result.get('marks_obtained') != 10:
        print(f"FAILED: Expected marks_obtained 10, got {sub_result.get('marks_obtained')}")
        return False
    print(" PASSED: Auto-grading correctly scored 10/20.")

    # 7. Test Gradebook Protection Against Casual Overwrites
    print("\n[Step 7] Testing gradebook protection against casual manual overwriting...")
    # Attempt overwrite without remarks -> Expected 409 Conflict
    overwrite_payload_no_remarks = {
        "student_id": student_id,
        "marks_obtained": 18,
        "completion_status": "completed"
    }
    res = requests.post(f"{BASE_URL}/api/assessments/{created_id}/results", json=overwrite_payload_no_remarks, headers=headers_inst)
    if res.status_code != 409:
        print(f"FAILED: Expected 409 Conflict when overwriting auto-graded test without remarks, got {res.status_code} {res.text}")
        return False
    print(" PASSED: Backend rejected casual overwrite of auto-graded quiz with 409 Conflict.")

    # Attempt overwrite with explicit remarks -> Expected 200 OK
    overwrite_payload_with_remarks = {
        "student_id": student_id,
        "marks_obtained": 15,
        "completion_status": "completed",
        "remarks": "Instructor manual grade adjustment: granted partial credit for question 2."
    }
    res = requests.post(f"{BASE_URL}/api/assessments/{created_id}/results", json=overwrite_payload_with_remarks, headers=headers_inst)
    if res.status_code != 200:
        print(f"FAILED: Expected 200 OK for authorized score override with remarks, got {res.status_code} {res.text}")
        return False
    print(" PASSED: Authorized grade adjustment with justification remark succeeded.")

    # 8. Test CSV template returns real student emails
    print("\n[Step 8] Verifying CSV Template contains real students...")
    res = requests.get(f"{BASE_URL}/api/assessments/template.csv", headers=headers_inst)
    if res.status_code != 200:
        print(f"FAILED to fetch CSV template: {res.status_code}")
        return False
    csv_text = res.text
    if "alex.miller@student.edu" not in csv_text:
        print(f"FAILED: CSV template does not contain assigned student alex.miller@student.edu:\n{csv_text}")
        return False
    print(" PASSED: CSV template populated with real assigned student emails.")

    print("\n" + "=" * 60)
    print("ALL VERIFICATION CHECKS PASSED SUCCESSFULLY!")
    print("=" * 60)
    return True

if __name__ == '__main__':
    success = run_test()
    sys.exit(0 if success else 1)
