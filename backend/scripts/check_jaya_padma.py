from backend.app import create_app

app = create_app()

with app.app_context():
    from backend.models.user import User
    from backend.models.academic import Subject, Topic, StudentInstructorAssignment

    padma = User.query.get(8)
    jaya = User.query.get(26)
    print("Padmavathi:", padma.id, padma.full_name, padma.email, padma.username)
    print("Jaya:", jaya.id, jaya.full_name, jaya.email, jaya.username)

    jaya_subs = Subject.query.filter_by(instructor_id=jaya.id).all()
    print(f"\nJaya's taught subjects ({len(jaya_subs)}):")
    for s in jaya_subs:
        print(f"  Subject ID: {s.id} | Code: {s.code} | Name: {s.name}")
        for t in s.topics:
            print(f"    Topic ID: {t.id} | Name: {t.name}")

    # Check any existing assignments
    existing_assign = StudentInstructorAssignment.query.filter_by(student_id=padma.id, instructor_id=jaya.id).first()
    print("\nExisting Assignment Jaya -> Padmavathi:", existing_assign.to_dict() if existing_assign else "None")

