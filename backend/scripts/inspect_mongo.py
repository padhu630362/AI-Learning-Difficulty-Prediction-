import os, sys
sys.path.insert(0, os.path.abspath('.'))

from dotenv import load_dotenv
load_dotenv('backend/.env')

from backend.database.mongo import MongoManager

manager = MongoManager.get_instance()
connected = manager.connect()
print(f"Connected: {connected}")
if connected:
    db = manager.db
    print(f"Database name: {manager.db_name}")
    for col in sorted(db.list_collection_names()):
        print(f"  {col}: {db[col].count_documents({})}")
else:
    print("Failed to connect.")
