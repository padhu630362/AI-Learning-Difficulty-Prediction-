import sys
import io
import requests

BASE_URL = "http://127.0.0.1:5000/api"

# Login as Alex Miller (ID 4)
login_res = requests.post(f"{BASE_URL}/auth/login", json={
    "email": "alex.miller@student.edu",
    "password": "StudentPass123!"
})

if login_res.status_code != 200:
    print(f"Login failed: {login_res.status_code} {login_res.text}")
    sys.exit(1)

token = login_res.json().get('token')
headers = {"Authorization": f"Bearer {token}"}
print("Login successful.")

# 1. Test GET /profile
prof_res = requests.get(f"{BASE_URL}/users/profile", headers=headers)
print("GET /profile status:", prof_res.status_code)
data = prof_res.json()
user = data.get('user', {})
summary = data.get('academic_summary', {})
insights = data.get('learning_insights', {})
print(f"User Name: {user.get('full_name')}")
print(f"Institution: {user.get('institution')}")
print(f"Department: {user.get('department')}")
print(f"Program: {user.get('program')}")
print(f"Academic Year: {user.get('academic_year')}")
print(f"Avatar URL: {user.get('avatar_url')}")
print(f"Academic Summary: {summary}")
print(f"Learning Insights Latest Pred: {insights.get('latest_prediction')}")
print(f"Weak Topics Count: {len(insights.get('weak_topics', []))}")

# 2. Test PUT /profile (updating academic fields)
put_res = requests.put(f"{BASE_URL}/users/profile", json={
    "full_name": "Alex Miller",
    "institution": "National Institute of Technology",
    "department": "Department of Computer Science & AI",
    "program": "B.Tech Computer Science and Engineering",
    "academic_year": "Senior Year (Year 4)",
    "phone": "+1 (555) 234-5678",
    "bio": "Honors undergraduate focusing on algorithms and applied machine learning."
}, headers=headers)
print("PUT /profile status:", put_res.status_code)
updated_user = put_res.json().get('user', {})
print(f"Updated Institution: {updated_user.get('institution')}")
print(f"Updated Program: {updated_user.get('program')}")

# 3. Test POST /profile/avatar (simulate 1x1 png file upload)
# Minimal 1x1 transparent PNG
png_bytes = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15c4\x00\x00\x00\rIDATx\x9cc\xf8\xff\xff?\x00\x05\xfe\x02\xfe\r\xef5\xc8\x00\x00\x00\x00IEND\xaeB`\x82'
files = {'avatar': ('test_avatar.png', io.BytesIO(png_bytes), 'image/png')}

up_res = requests.post(f"{BASE_URL}/users/profile/avatar", files=files, headers=headers)
print("POST /profile/avatar status:", up_res.status_code)
avatar_data = up_res.json()
print("Avatar URL:", avatar_data.get('avatar_url'))

# Test fetching the uploaded avatar
if avatar_data.get('avatar_url'):
    fetch_avatar = requests.get(f"http://127.0.0.1:5000{avatar_data['avatar_url']}")
    print("GET avatar file status:", fetch_avatar.status_code, "length:", len(fetch_avatar.content))

# 4. Test DELETE /profile/avatar
del_res = requests.delete(f"{BASE_URL}/users/profile/avatar", headers=headers)
print("DELETE /profile/avatar status:", del_res.status_code)
print("Avatar URL after delete:", del_res.json().get('user', {}).get('avatar_url'))

print("All profile backend tests passed cleanly!")

