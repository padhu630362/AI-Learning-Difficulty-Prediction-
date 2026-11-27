import os
import sys
from backend.app import create_app

app = create_app()

def run_audit():
    with app.app_context():
        from backend.database.mongo import MongoManager
        mongo = MongoManager.get_instance()
        db = mongo.db
        
        print("=== DATABASE AUDIT ===")
        print("Collections in DB:", db.list_collection_names())
        
        from backend.models.user import User
        users = User.query.all()
        print(f"\nTotal users in User model: {len(users)}")
        for u in users:
            print(f"ID: {u.id} | Username: {u.username} | Email: {u.email} | Name: {u.full_name} | Role: {u.role} | Active: {getattr(u, 'is_active', True)}")
            
        print("\n=== SEARCHING FOR PADMAVATHI & JAYA ===")
        padma_matches = [u for u in users if 'padma' in str(u.full_name).lower() or 'padma' in str(u.username).lower() or 'padma' in str(u.email).lower()]
        print(f"Padmavathi matches ({len(padma_matches)}):")
        for p in padma_matches:
            print(p.to_dict())
            
        jaya_matches = [u for u in users if 'jaya' in str(u.full_name).lower() or 'jaya' in str(u.username).lower() or 'jaya' in str(u.email).lower()]
        print(f"\nJaya matches ({len(jaya_matches)}):")
        for j in jaya_matches:
            print(j.to_dict())
            
        from backend.models.academic import Subject, Topic, SubjectEnrollment
        print("\n=== SUBJECTS IN DB ===")
        subjects = Subject.query.all()
        print(f"Total subjects: {len(subjects)}")
        for s in subjects:
            print(f"ID: {s.id} | Code: {s.code} | Name: {s.name} | Instructor ID: {s.instructor_id} | Student ID: {s.student_id}")

        print("\n=== ENROLLMENTS IN DB ===")
        enrollments = SubjectEnrollment.query.all()
        print(f"Total SubjectEnrollments: {len(enrollments)}")
        for e in enrollments:
            print(f"Enrollment ID: {e.id} | Subject ID: {e.subject_id} | Student ID: {e.student_id} | Status: {getattr(e, 'status', 'active')}")

        print("\n=== ASSIGNMENTS IN DB (Raw Collections check) ===")
        for coll_name in ['user_assignments', 'mentor_assignments', 'instructor_assignments', 'student_assignments']:
            if coll_name in db.list_collection_names():
                docs = list(db[coll_name].find())
                print(f"Collection '{coll_name}' has {len(docs)} documents: {docs}")

if __name__ == '__main__':
    run_audit()
