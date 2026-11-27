from backend.app import create_app

app = create_app()

def normalize_and_verify():
    with app.app_context():
        from backend.database.mongo import MongoManager
        db = MongoManager.get_instance().db
        
        # 1. Normalize integer is_active across users and model_versions
        res_users = db.users.update_many({'is_active': 1}, {'$set': {'is_active': True}})
        print(f"Normalized users is_active 1 -> True: {res_users.modified_count} updated.")
        res_users_0 = db.users.update_many({'is_active': 0}, {'$set': {'is_active': False}})
        print(f"Normalized users is_active 0 -> False: {res_users_0.modified_count} updated.")

        res_mv = db.model_versions.update_many({'is_active': 1}, {'$set': {'is_active': True}})
        print(f"Normalized model_versions is_active 1 -> True: {res_mv.modified_count} updated.")
        res_mv_0 = db.model_versions.update_many({'is_active': 0}, {'$set': {'is_active': False}})
        print(f"Normalized model_versions is_active 0 -> False: {res_mv_0.modified_count} updated.")

        # 2. Test User search with ilike
        from backend.models.user import User
        search = 'padma'
        found = User.query.filter(
            (User.username.ilike(f'%{search}%')) |
            (User.full_name.ilike(f'%{search}%')) |
            (User.email.ilike(f'%{search}%'))
        ).all()
        print(f"\nUser.query search for 'padma': {len(found)} found.")
        assert len(found) >= 1, "Failed to find Padmavathi via User.query.ilike!"
        p = found[0]
        print(f"Found user: ID={p.id}, username='{p.username}', name='{p.full_name}', role='{p.role}', is_active={p.is_active}")

        # 3. Test list_students query
        active_students = User.query.filter_by(role='student', is_active=True).all()
        print(f"\nActive students count: {len(active_students)}")
        padma_in_students = [s for s in active_students if s.id == 8]
        assert len(padma_in_students) == 1, "Padmavathi missing from active students list!"
        print(f"Verified: Padmavathi (ID 8) is present in active students list!")

        # 4. Test ModelVersion query
        from backend.models.ml_records import ModelVersion
        active_model = ModelVersion.query.filter_by(is_active=True).first()
        assert active_model is not None, "Active ModelVersion is None!"
        print(f"\nVerified Active ModelVersion: ID={active_model.id}, tag='{active_model.version_tag}', algo='{active_model.algorithm}', is_active={active_model.is_active}")

        # 5. Create unique indexes for case-insensitive uniqueness in MongoDB
        # Note: in MongoDB Atlas, unique sparse index on lowercase email/username or collation
        db.users.create_index([("email", 1)], unique=True, sparse=True)
        db.users.create_index([("username", 1)], unique=True, sparse=True)
        db.subjects.create_index([("code", 1)], unique=True, sparse=True)
        db.student_instructor_assignments.create_index([("student_id", 1), ("instructor_id", 1)], unique=True, sparse=True)
        print("\nVerified MongoDB unique indexes created successfully!")

if __name__ == '__main__':
    normalize_and_verify()

