import re
from backend.app import create_app
app = create_app()

with app.app_context():
    from backend.database.mongo import MongoManager
    db = MongoManager.get_instance().db
    
    # 1. Test regex search with fixed regex
    search = 'padma'
    regex = re.escape(search)
    found = list(db.users.find({
        '$or': [
            {'username': {'$regex': regex, '$options': 'i'}},
            {'full_name': {'$regex': regex, '$options': 'i'}},
            {'email': {'$regex': regex, '$options': 'i'}}
        ]
    }))
    print("Direct Mongo search for 'padma' with fixed regex:", len(found))
    for u in found:
        print(u['id'], u['username'], u['full_name'], u['role'], u.get('is_active'))

    # 2. Test is_active check with $in: [True, 1]
    students = list(db.users.find({
        'role': 'student',
        'is_active': {'$in': [True, 1]}
    }))
    print("\nAll active students with $in: [True, 1]:", len(students))
    for s in students:
        if s['id'] == 8 or 'padma' in s.get('full_name', '').lower():
            print("Found Padmavathi:", s['id'], s['full_name'], s['role'], s['is_active'])

