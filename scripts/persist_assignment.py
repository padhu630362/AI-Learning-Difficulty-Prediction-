import requests
import json

BASE_URL = 'http://127.0.0.1:5000'

def test_and_persist_assignment():
    # Admin login
    adm_res = requests.post(f"{BASE_URL}/api/auth/login", json={
        "username": "admin@university.edu",
        "password": "AdminPass123!"
    })
    adm_token = adm_res.json().get('token')
    adm_headers = {"Authorization": f"Bearer {adm_token}"}

    # Check if assignment already exists
    get_res = requests.get(f"{BASE_URL}/api/admin/assignments", headers=adm_headers)
    assignments = get_res.json().get('assignments', [])
    found = False
    for a in assignments:
        if a.get('student_id') == 4 and a.get('instructor_id') == 2:
            found = True
            print(f"Assignment already exists: ID {a.get('id')}")
            break

    if not found:
        create_res = requests.post(
            f"{BASE_URL}/api/admin/assignments",
            headers=adm_headers,
            json={
                "student_id": 4,
                "instructor_id": 2,
                "notes": "Primary Academic Mentor & Advisor for Data Structures & Algorithms"
            }
        )
        print("Create assignment response:", create_res.status_code, create_res.json().get('message'))

    # Verify again
    get_res2 = requests.get(f"{BASE_URL}/api/admin/assignments", headers=adm_headers)
    assign_list = get_res2.json().get('assignments', [])
    print(f"Total active assignments: {len(assign_list)}")
    for a in assign_list:
        print(f"  Assignment {a.get('id')}: {a.get('student_name')} ({a.get('student_email')}) -> {a.get('instructor_name')} ({a.get('instructor_email')})")

    # Verify for Instructor Dr. Sarah Smith (ID 2)
    inst_res = requests.post(f"{BASE_URL}/api/auth/login", json={
        "username": "sarah.smith@university.edu",
        "password": "InstructorPass123!"
    })
    inst_token = inst_res.json().get('token')
    inst_headers = {"Authorization": f"Bearer {inst_token}"}
    
    inst_studs = requests.get(f"{BASE_URL}/api/users/students", headers=inst_headers)
    print(f"Instructor Sarah Smith assigned students: {len(inst_studs.json().get('students', []))}")
    for s in inst_studs.json().get('students', []):
        print(f"  - Student: {s.get('full_name')} ({s.get('email')})")

    # Verify for Student Alex Miller (ID 4)
    stu_res = requests.post(f"{BASE_URL}/api/auth/login", json={
        "username": "alex.miller@student.edu",
        "password": "StudentPass123!"
    })
    stu_token = stu_res.json().get('token')
    stu_headers = {"Authorization": f"Bearer {stu_token}"}

    stu_insts = requests.get(f"{BASE_URL}/api/student/instructors", headers=stu_headers)
    print(f"Student Alex Miller assigned instructors: {len(stu_insts.json().get('instructors', []))}")
    for i in stu_insts.json().get('instructors', []):
        print(f"  - Instructor: {i.get('full_name')} ({i.get('email')})")

if __name__ == '__main__':
    test_and_persist_assignment()

