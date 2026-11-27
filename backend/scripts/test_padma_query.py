from backend.app import create_app
app = create_app()

with app.app_context():
    from backend.database.mongo import MongoManager
    db = MongoManager.get_instance().db
    padma_raw = db.users.find_one({'id': 8})
    print("PADMA RAW IN MONGO:")
    print(padma_raw)

    # Let's test User.query.filter_by(role='student', is_active=True).all()
    from backend.models.user import User
    students = User.query.filter_by(role='student', is_active=True).all()
    print(f"\nStudents returned by filter_by(role='student', is_active=True): {len(students)}")
    print([s.username for s in students if s.id == 8])

    # Let's test search with 'padma'
    search = 'padma'
    query = User.query.filter(
        (User.username.ilike(f'%{search}%')) |
        (User.full_name.ilike(f'%{search}%')) |
        (User.email.ilike(f'%{search}%'))
    )
    search_results = query.all()
    print(f"\nSearch results for 'padma': {len(search_results)}")
    for r in search_results:
        print(r.to_dict())

    # Let's test Admin list_users with search='padma'
    print("\nSearch with pagination:")
    p = query.order_by(User.created_at.desc()).paginate(page=1, per_page=20)
    print("Paginated items:", [u.full_name for u in p.items])

