import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from backend.app import create_app
from backend.models.user import User
from backend.models.academic import Subject, Topic, Assessment, StudentAssessmentResult, StudentInstructorAssignment, PracticeQuizAttempt

app = create_app()
with app.app_context():
    print("=== USERS ===")
    for u in User.query.all():
        print(f"User ID {u.id}: {u.full_name} ({u.email}), role={u.role}")
    
    print("\n=== INSTRUCTOR-STUDENT ASSIGNMENTS ===")
    assignments = StudentInstructorAssignment.query.all()
    print(f"Total assignments: {len(assignments)}")
    for a in assignments:
        print(f"Assignment ID {a.id}: student_id={a.student_id}, instructor_id={a.instructor_id}")
        
    print("\n=== SUBJECTS ===")
    subjects = Subject.query.all()
    print(f"Total subjects: {len(subjects)}")
    for s in subjects:
        print(f"Subject ID {s.id}: {s.name} ({s.code}), student_id={s.student_id}, instructor_id={s.instructor_id}")
        
    print("\n=== ASSESSMENTS ===")
    assessments = Assessment.query.all()
    print(f"Total assessments: {len(assessments)}")
    for ass in assessments:
        target = getattr(ass, 'target_student_id', None)
        print(f"Assessment ID {ass.id}: '{ass.title}', subject_id={ass.subject_id}, topic_id={ass.topic_id}, type={ass.assessment_type}, created_by={ass.created_by}, target_student={target}")
        
    print("\n=== STUDENT ASSESSMENT RESULTS ===")
    results = StudentAssessmentResult.query.all()
    print(f"Total results: {len(results)}")
    for r in results:
        print(f"Result ID {r.id}: student_id={r.student_id}, assessment_id={r.assessment_id}, score={r.marks_obtained}, status={r.completion_status}")
        
    print("\n=== PRACTICE QUIZ ATTEMPTS ===")
    pq_attempts = PracticeQuizAttempt.query.all()
    print(f"Total practice attempts: {len(pq_attempts)}")
    for pq in pq_attempts:
        print(f"Practice Attempt ID {pq.id}: student_id={pq.student_id}, topic_id={pq.topic_id}, score={pq.score}/{pq.max_marks}")

