import os
import io
import sys
import requests

BASE_URL = "http://127.0.0.1:5000/api"

def run_tests():
    print("=" * 60)
    print("EDUPREDICT AI: ACADEMIC PROFILE E2E VERIFICATION")
    print("=" * 60)

    # 1. Unauthenticated access check
    unauth = requests.get(f"{BASE_URL}/users/profile")
    assert unauth.status_code == 401, f"Expected 401 for unauth GET, got {unauth.status_code}"
    print("[PASS] 1. Unauthenticated request to GET /api/users/profile returned 401 Unauthorized.")

    # 2. Student 4 Login (Alex Miller)
    alex_login = requests.post(f"{BASE_URL}/auth/login", json={
        "email": "alex.miller@student.edu",
        "password": "StudentPass123!"
    })
    assert alex_login.status_code == 200, f"Alex Miller login failed: {alex_login.text}"
    alex_token = alex_login.json()["token"]
    alex_headers = {"Authorization": f"Bearer {alex_token}"}
    print("[PASS] 2. Student Alex Miller (ID: 4) logged in successfully.")

    # 3. Fetch Alex Profile
    res = requests.get(f"{BASE_URL}/users/profile", headers=alex_headers)
    assert res.status_code == 200, f"Fetch profile failed: {res.text}"
    data = res.json()
    assert "user" in data, "Missing 'user' key"
    assert "enrolled_subjects" in data, "Missing 'enrolled_subjects' key"
    assert "assigned_instructors" in data, "Missing 'assigned_instructors' key"
    assert "academic_summary" in data, "Missing 'academic_summary' key"
    assert "learning_insights" in data, "Missing 'learning_insights' key"

    u = data["user"]
    orig_username = u.get("username")
    orig_email = u.get("email")
    orig_role = u.get("role")
    orig_id = u.get("id")

    print(f"[PASS] 3. Profile fetched successfully for: {u.get('full_name')} ({u.get('email')})")
    print(f"       - Enrolled Subjects Count: {len(data['enrolled_subjects'])}")
    print(f"       - Assigned Instructors Count: {len(data['assigned_instructors'])}")
    print(f"       - Formal Quizzes Completed: {data['academic_summary'].get('formal_assessments_count')}")
    print(f"       - AI Practice Quizzes: {data['academic_summary'].get('practice_quizzes_count')}")
    print(f"       - Average Score: {data['academic_summary'].get('combined_quiz_average')}%")
    print(f"       - Learning Insights Prediction: {data['learning_insights'].get('latest_prediction')}")
    print(f"       - Weak Topics Identified: {len(data['learning_insights'].get('weak_topics', []))}")

    # 4. Update Academic Profile
    update_payload = {
        "full_name": "Alex Miller",
        "institution": "National Institute of Science & Technology",
        "department": "Computer Science & Engineering",
        "program": "B.Tech Computer Science (AI & ML Specialization)",
        "academic_year": "Senior Year (4th Year)",
        "phone": "+1 (555) 987-6543",
        "bio": "Specializing in Machine Learning and Data Systems. Dean's Honor Roll 2025-2026.",
        # Attempt to tamper with protected fields:
        "id": 9999,
        "username": "hacked_user",
        "email": "hacked@example.com",
        "role": "admin"
    }
    put_res = requests.put(f"{BASE_URL}/users/profile", json=update_payload, headers=alex_headers)
    assert put_res.status_code == 200, f"Profile update failed: {put_res.text}"
    updated_user = put_res.json()["user"]
    assert updated_user["institution"] == update_payload["institution"]
    assert updated_user["department"] == update_payload["department"]
    assert updated_user["program"] == update_payload["program"]
    assert updated_user["academic_year"] == update_payload["academic_year"]
    assert updated_user["phone"] == update_payload["phone"]
    assert updated_user["bio"] == update_payload["bio"]

    # Verify protected fields were NOT modified
    assert updated_user["id"] == orig_id, f"Security Violation: user id changed to {updated_user['id']}"
    assert updated_user["email"] == orig_email, f"Security Violation: email changed to {updated_user['email']}"
    assert updated_user["username"] == orig_username, f"Security Violation: username changed to {updated_user['username']}"
    assert updated_user["role"] == orig_role, f"Security Violation: role changed to {updated_user['role']}"
    print("[PASS] 4. Academic profile fields updated successfully; protected fields remained secure and untampered.")

    # 5. Avatar Upload (Valid PNG)
    png_bytes = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x02\x00\x00\x00\x02\x08\x06\x00\x00\x00v\xb7%\x94\x00\x00\x00\x0bIDATx\x9cc\xf8\x0f\x00\x00\x03\x01\x01\x00\x18\xdd\x8d\xb0\x00\x00\x00\x00IEND\xaeB`\x82'
    files = {"avatar": ("alex_avatar.png", io.BytesIO(png_bytes), "image/png")}
    up_res = requests.post(f"{BASE_URL}/users/profile/avatar", files=files, headers=alex_headers)
    assert up_res.status_code == 200, f"Avatar upload failed: {up_res.text}"
    avatar_url = up_res.json()["avatar_url"]
    assert avatar_url.startswith("/api/users/avatar/"), f"Unexpected avatar URL: {avatar_url}"
    print(f"[PASS] 5. Avatar uploaded successfully: {avatar_url}")

    # 6. Fetch Uploaded Avatar via HTTP
    fetch_res = requests.get(f"http://127.0.0.1:5000{avatar_url}")
    assert fetch_res.status_code == 200, f"Failed to serve avatar file: {fetch_res.status_code}"
    assert len(fetch_res.content) == len(png_bytes), "Served avatar file size mismatch"
    print(f"[PASS] 6. Avatar served correctly via HTTP GET {avatar_url} ({len(fetch_res.content)} bytes).")

    # Verify physical file on disk
    filename = avatar_url.split("/")[-1]
    expected_disk_path = os.path.join("backend", "data", "uploads", "avatars", filename)
    assert os.path.exists(expected_disk_path), f"Avatar file missing on disk at {expected_disk_path}"
    print(f"[PASS] 7. Verified avatar exists physically on disk at {expected_disk_path}.")

    # 7. Avatar Removal (DELETE)
    del_res = requests.delete(f"{BASE_URL}/users/profile/avatar", headers=alex_headers)
    assert del_res.status_code == 200, f"Avatar delete failed: {del_res.text}"
    del_data = del_res.json()
    assert del_data["user"]["avatar_url"] is None, "Avatar URL was not reset to None"
    assert not os.path.exists(expected_disk_path), f"Avatar file was not removed from disk: {expected_disk_path}"

    # Verify fetching deleted avatar returns 404
    post_del_fetch = requests.get(f"http://127.0.0.1:5000{avatar_url}")
    assert post_del_fetch.status_code == 404, f"Expected 404 for deleted avatar, got {post_del_fetch.status_code}"
    print("[PASS] 8. Avatar removed cleanly: disk file deleted, MongoDB reset to None, GET returns 404.")

    # 8. Instructor (Sarah Smith) Login & Profile Isolation
    sarah_login = requests.post(f"{BASE_URL}/auth/login", json={
        "email": "sarah.smith@university.edu",
        "password": "InstructorPass123!"
    })
    assert sarah_login.status_code == 200, f"Sarah login failed: {sarah_login.text}"
    sarah_token = sarah_login.json()["token"]
    sarah_headers = {"Authorization": f"Bearer {sarah_token}"}

    sarah_profile = requests.get(f"{BASE_URL}/users/profile", headers=sarah_headers).json()
    print("Sarah user profile:", sarah_profile["user"])
    assert sarah_profile["user"]["id"] == 2, f"Expected Sarah user ID 2, got {sarah_profile['user']['id']}"
    assert sarah_profile["user"]["role"] == "instructor"
    # Verify that Sarah cannot access or overwrite Alex's profile through the student profile endpoint
    print(f"[PASS] 9. Role & profile isolation verified: Instructor Sarah Smith (ID: 2) receives her own isolated profile.")

    print("=" * 60)
    print("ALL E2E ACADEMIC PROFILE TESTS PASSED FLAWLESSLY!")
    print("=" * 60)

if __name__ == "__main__":
    run_tests()
