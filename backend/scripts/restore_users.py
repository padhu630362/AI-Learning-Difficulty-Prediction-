import os, sys
sys.path.insert(0, os.path.abspath('.'))

from dotenv import load_dotenv
load_dotenv('backend/.env')

from bson import json_util
from backend.database.mongo import MongoManager
from backend.database.mongo_engine import SequenceManager

manager = MongoManager.get_instance()
if not manager.connect():
    print("Failed to connect to MongoDB Atlas.")
    sys.exit(1)

db = manager.db
backup_path = os.path.join('backend', 'data', 'backups', 'mongo_backup_20261029_090715', 'users.json')

with open(backup_path, 'r', encoding='utf-8') as f:
    users_data = json_util.loads(f.read())

print(f"Loaded {len(users_data)} users from backup.")

# Insert users if collection is empty
existing_count = db.users.count_documents({})
print(f"Current users count in {manager.db_name}: {existing_count}")

if existing_count == 0:
    db.users.insert_many(users_data)
    print(f"Successfully restored {len(users_data)} users into db.users.")
else:
    # Upsert by id
    for u in users_data:
        db.users.replace_one({'id': u['id']}, u, upsert=True)
    print(f"Upserted users from backup.")

SequenceManager.init_counters(db)
final_count = db.users.count_documents({})
print(f"Final users count: {final_count}")

# Verify admin account
admin = db.users.find_one({'email': 'sainikhil.kotha44@gmail.com'})
print(f"Admin found: {admin['full_name']} | Role: {admin['role']} | Email: {admin['email']}")
