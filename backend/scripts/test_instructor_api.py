import requests

s = requests.Session()
r = s.post('http://127.0.0.1:5000/api/auth/login', json={'identifier':'sarah.smith@university.edu','password':'InstructorPass123!'})
tok = r.json()['token']
h = {'Authorization': f'Bearer {tok}'}

subs_res = s.get('http://127.0.0.1:5000/api/subjects', headers=h)
print(f"GET /subjects status: {subs_res.status_code}")
subs = subs_res.json().get('subjects', [])
print(f"SUBJECTS count: {len(subs)}")
for sub in subs:
    print(f"  ID={sub.get('id')} | Code={sub.get('code')} | Name={sub.get('name')} | StudentID={sub.get('student_id')} | StudentName={sub.get('student_name')}")

if subs:
    first_id = subs[0]['id']
    top_res = s.get(f'http://127.0.0.1:5000/api/subjects/{first_id}/topics', headers=h)
    print(f"\nGET /subjects/{first_id}/topics status: {top_res.status_code}")
    topics = top_res.json().get('topics', [])
    print(f"Topics count: {len(topics)}")
    for t in topics:
        print(f"  Topic ID={t.get('id')} | Name={t.get('name')}")

studs_res = s.get('http://127.0.0.1:5000/api/users/students', headers=h)
print(f"\nGET /users/students status: {studs_res.status_code}")
studs = studs_res.json().get('students', [])
print(f"Students count: {len(studs)}")
for st in studs:
    print(f"  StudentID={st.get('id')} | Email={st.get('email')} | Name={st.get('full_name')}")

ass_res = s.get('http://127.0.0.1:5000/api/assessments', headers=h)
print(f"\nGET /assessments status: {ass_res.status_code}")
assessments = ass_res.json().get('assessments', [])
print(f"Assessments count: {len(assessments)}")
for a in assessments:
    print(f"  Assessment ID={a.get('id')} | Title='{a.get('title')}' | SubjID={a.get('subject_id')} | TopicID={a.get('topic_id')} | CreatedBy={a.get('created_by')}")

