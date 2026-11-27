import sys, os, json
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from backend.app import create_app
from backend.models.user import User
from backend.models.academic import Subject, Topic, Assessment, StudentAssessmentResult, StudentInstructorAssignment

app = create_app()
with app.app_context():
    assessments = Assessment.query.order_by(Assessment.id.asc()).all()
    print(f"TOTAL ASSESSMENTS: {len(assessments)}\n")

    for a in assessments:
        subj = a.subject
        top = a.topic
        creator = User.query.get(a.created_by) if a.created_by else None
        subs = a.results

        # Classification
        classification = "UNKNOWN"
        evidence = []
        if a.id in [8, 9]:
            classification = "AUTOMATED_TEST_DUPLICATE"
            evidence.append("Created during automated E2E script test on CS-301. Exact duplicate title.")
        elif a.subject_id == 2:  # MATH201
            classification = "GENUINE_BASELINE_ALAN_DAVIS"
            evidence.append("Belongs to MATH201 taught by Prof. Alan Davis (ID 3). Should NOT be visible to Dr. Sarah Smith.")
        elif a.subject_id == 1:  # CS101
            classification = "GENUINE_BASELINE_SARAH_SMITH"
            evidence.append("Belongs to CS101 taught by Dr. Sarah Smith (ID 2). Legacy curriculum baseline.")

        questions = []
        if a.questions_data:
            try:
                questions = json.loads(a.questions_data)
            except:
                pass

        print(f"ID: {a.id}")
        print(f"Title: {a.title}")
        print(f"Type: {a.assessment_type} | MaxMarks: {a.max_marks} | PassingMarks: {a.passing_marks}")
        print(f"Subject: ID={a.subject_id}, Code={subj.code if subj else 'None'}, Name='{subj.name if subj else 'None'}', InstID={subj.instructor_id if subj else 'None'}, StudID={subj.student_id if subj else 'None'}")
        print(f"Topic: ID={a.topic_id}, Name='{top.name if top else 'None'}'")
        print(f"Created By: ID={a.created_by}, Name='{creator.full_name if creator else 'Unknown'}', Role='{creator.role if creator else 'Unknown'}'")
        print(f"Questions Count: {len(questions)}")
        print(f"Submissions Count: {len(subs)}")
        for s in subs:
            st = s.student
            print(f"  - SubID={s.id} | Student='{st.full_name if st else 'Unknown'}' (ID={s.student_id}) | Marks={s.marks_obtained}/{a.max_marks} ({s.percentage}%) | Status={s.completion_status} | Date={s.created_at}")
        print(f"Classification: {classification}")
        print(f"Evidence: {'; '.join(evidence)}")
        print("-" * 60)

