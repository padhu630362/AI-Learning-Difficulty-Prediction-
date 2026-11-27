from pymongo import MongoClient

client = MongoClient('mongodb://localhost:27017/')
db = client['edupredict_db']

print("=== SUBJECTS IN edupredict_db ===")
for s in db.subjects.find():
    print(f"ID: {s.get('id')} | Code: {s.get('code')} | Name: {s.get('name')} | Instructor ID: {s.get('instructor_id')}")

print("\n=== ASSIGNMENTS IN edupredict_db ===")
for a in db.student_instructor_assignments.find():
    print(f"ID: {a.get('id')} | Student ID: {a.get('student_id')} | Instructor ID: {a.get('instructor_id')} | Assigned By: {a.get('assigned_by_id')}")

