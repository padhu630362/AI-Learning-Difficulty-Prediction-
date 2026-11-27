from backend.app import create_app
app = create_app()

with app.app_context():
    from backend.models.user import User
    search = 'padma'
    c1 = User.username.ilike(f'%{search}%')
    c2 = User.full_name.ilike(f'%{search}%')
    c3 = User.email.ilike(f'%{search}%')
    crit = c1 | c2 | c3
    print("crit to_mongo:", crit.to_mongo())
    q = User.query.filter(crit)
    print("q filter_dict:", q._filter_dict)

    from backend.database.mongo import MongoManager
    db = MongoManager.get_instance().db
    res = list(db.users.find(q._filter_dict))
    print(f"Direct mongo find count: {len(res)}")
    for r in res:
        print(r['id'], r['full_name'], r['email'])

