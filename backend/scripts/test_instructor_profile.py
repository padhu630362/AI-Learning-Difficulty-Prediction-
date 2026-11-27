from backend.app import create_app

app = create_app()

def test_instructor_profile():
    with app.test_client() as client:
        # Login as Dr. Sarah Smith (ID 2)
        login_res = client.post('/api/auth/login', json={
            'email': 'sarah.smith@university.edu',
            'password': 'InstructorPass123!'
        })
        assert login_res.status_code == 200, f"Login failed: {login_res.get_json()}"
        token = login_res.get_json()['token']
        headers = {'Authorization': f'Bearer {token}'}

        # 1. Fetch Instructor Profile
        res = client.get('/api/users/profile', headers=headers)
        assert res.status_code == 200, f"Profile fetch failed: {res.get_json()}"
        data = res.get_json()
        u = data.get('user', {})
        print("Instructor Profile Fetched:")
        print(f"  Name: {u.get('full_name')} ({u.get('email')})")
        print(f"  Designation: {u.get('designation')}")
        print(f"  Department: {u.get('department')}")
        print(f"  Institution: {u.get('institution')}")
        print(f"  Qualifications: {u.get('qualifications')}")
        print(f"  Experience: {u.get('experience_years')}")
        print(f"  Assigned Students count: {len(data.get('assigned_students', []))}")
        print(f"  Taught Subjects count: {len(data.get('taught_subjects', []))}")
        print(f"  Instructor Stats: {data.get('instructor_stats')}")

        # 2. Update Instructor Profile
        update_res = client.put('/api/users/profile', json={
            'full_name': 'Dr. Sarah Smith',
            'designation': 'Associate Professor of Computer Science',
            'institution': 'University Institute of Technology',
            'department': 'Department of Computer Science & AI',
            'specialization': 'Algorithms, Data Structures & Machine Learning',
            'qualifications': 'Ph.D. in Computer Science (MIT)',
            'experience_years': '12+ Years Academic & Research Experience',
            'phone': '+1 (555) 345-6789',
            'bio': 'Passionate academic researcher mentoring undergraduate and graduate students in data systems and algorithmic modeling.'
        }, headers=headers)
        assert update_res.status_code == 200, f"Profile update failed: {update_res.get_json()}"
        up_u = update_res.get_json().get('user', {})
        print("\nInstructor Profile Updated Successfully:")
        print(f"  Updated Designation: {up_u.get('designation')}")
        print(f"  Updated Qualifications: {up_u.get('qualifications')}")
        print(f"  Updated Experience: {up_u.get('experience_years')}")
        print("PASS: Instructor profile features verified cleanly!")

if __name__ == '__main__':
    test_instructor_profile()

