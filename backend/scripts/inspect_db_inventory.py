import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

import dotenv
dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

from backend.database.mongo import MongoManager

def inspect():
    mongo = MongoManager.get_instance()
    if not mongo.is_connected:
        mongo.connect()
    
    db = mongo.db
    print("=== MONGODB ATLAS INVENTORY AUDIT ===")
    
    # 1. Users
    users = list(db.users.find({}, {'_id': 0, 'password_hash': 0}))
    print(f"\n[USERS] Total: {len(users)}")
    for u in users:
        print(f"  - ID: {u.get('id')}, Role: {u.get('role')}, Username: {u.get('username')}, Email: {u.get('email')}")
        
    # 2. Subjects
    subjects = list(db.subjects.find({}, {'_id': 0}))
    print(f"\n[SUBJECTS] Total: {len(subjects)}")
    for s in subjects:
        print(f"  - ID: {s.get('id')}, Name: '{s.get('name')}', Code: {s.get('code')}, student_id: {s.get('student_id')}, instructor_id: {s.get('instructor_id')}")
        
    # 3. Topics
    topics = list(db.topics.find({}, {'_id': 0}))
    print(f"\n[TOPICS] Total: {len(topics)}")
    for t in topics:
        print(f"  - ID: {t.get('id')}, SubjectID: {t.get('subject_id')}, Name: '{t.get('name')}'")
        
    # 4. Assessments
    assessments = list(db.assessments.find({}, {'_id': 0}))
    print(f"\n[ASSESSMENTS] Total: {len(assessments)}")
    for a in assessments:
        print(f"  - ID: {a.get('id')}, Title: '{a.get('title')}', Type: {a.get('assessment_type')}, SubjectID: {a.get('subject_id')}, TopicID: {a.get('topic_id')}, QuestionsCount: {len(a.get('questions', []))}")
        
    # 5. Instructor-Student Assignments
    enrollments = list(db.instructor_assignments.find({}, {'_id': 0})) if 'instructor_assignments' in db.list_collection_names() else []
    print(f"\n[INSTRUCTOR ASSIGNMENTS] Total: {len(enrollments)}")
    for ea in enrollments:
        print(f"  - {ea}")

if __name__ == '__main__':
    inspect()

