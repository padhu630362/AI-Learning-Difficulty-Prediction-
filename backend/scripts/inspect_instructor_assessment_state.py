import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from backend.app import create_app
from backend.models.user import User
from backend.models.academic import Subject, Topic, Assessment, StudentAssessmentResult, StudentInstructorAssignment

app = create_app()
with app.app_context():
    print("=== INSTRUCTORS ===")
    instructors = User.query.filter_by(role='instructor').all()
    for inst in instructors:
        print(f"Instructor ID={inst.id} | Email={inst.email} | Name={inst.full_name} | Username={inst.username}")

    print("\n=== ASSIGNMENTS ===")
    assignments = StudentInstructorAssignment.query.all()
    print(f"Total Student-Instructor Assignments: {len(assignments)}")
    for a in assignments:
        print(f"Assignment ID={a.id} | Student={a.student_id} ({a.student.full_name if a.student else 'Unknown'}) -> Instructor={a.instructor_id} ({a.instructor.full_name if a.instructor else 'Unknown'})")

    print("\n=== SUBJECTS ===")
    subjects = Subject.query.all()
    print(f"Total Subjects: {len(subjects)}")
    for s in subjects:
        topics = s.topics
        print(f"Subject ID={s.id} | Code={s.code} | Name={s.name} | InstID={s.instructor_id} | StudID={s.student_id} | TopicsCount={len(topics)}")

    print("\n=== ASSESSMENTS ===")
    assessments = Assessment.query.all()
    print(f"Total Assessments: {len(assessments)}")
    for a in assessments:
        subs = a.results
        print(f"Assessment ID={a.id} | Title='{a.title}' | Type={a.assessment_type} | SubjID={a.subject_id} | TopicID={a.topic_id} | CreatedBy={a.created_by} | Submissions={len(subs)}")
        for sub in subs:
            print(f"   -> Result ID={sub.id} | StudentID={sub.student_id} | Marks={sub.marks_obtained}/{a.max_marks} | Status={sub.completion_status}")

