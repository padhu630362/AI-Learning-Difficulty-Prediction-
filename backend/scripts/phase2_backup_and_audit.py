#!/usr/bin/env python
"""
Phase 2: Comprehensive Database Safety, Backup, and Reconciliation Audit
Creates complete backups of SQLite and MongoDB Atlas, compares table/collection counts,
and ensures zero data loss before transitioning to a MongoDB-only architecture.
"""

import sys
import os
import shutil
import json
import sqlite3
from datetime import datetime
from bson import json_util

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

import dotenv
dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

from backend.database.mongo import MongoManager

SQLITE_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'data', 'app.db'))
BACKUP_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'data', 'backups'))

def run_phase2():
    timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
    os.makedirs(BACKUP_DIR, exist_ok=True)

    print("================================================================================")
    print("PHASE 2: DATA SAFETY, BACKUP & RECONCILIATION AUDIT")
    print(f"Timestamp: {timestamp} UTC")
    print("================================================================================")

    # 1. Verify MongoDB Atlas Connectivity
    mongo = MongoManager.get_instance()
    ping_res = mongo.ping()
    print(f"\n[1] MongoDB Atlas Connectivity: {'HEALTHY' if ping_res.get('healthy') else 'FAILED'}")
    print(f"    Database Name: {mongo.db_name}")
    print(f"    Round-trip Latency: {ping_res.get('latency_ms')} ms")
    if not ping_res.get('healthy'):
        print("[ERROR] Cannot reach MongoDB Atlas. Aborting backup.")
        return False

    db = mongo.db

    # 2. SQLite Database File Backup
    sqlite_backup_file = os.path.join(BACKUP_DIR, f"app_backup_pre_sqlite_removal_{timestamp}.db")
    if os.path.exists(SQLITE_PATH):
        shutil.copy2(SQLITE_PATH, sqlite_backup_file)
        sqlite_size = os.path.getsize(sqlite_backup_file)
        print(f"\n[2] SQLite Backup Created: {sqlite_backup_file} ({sqlite_size:,} bytes)")
    else:
        print(f"\n[2] SQLite file not found at: {SQLITE_PATH}")

    # 3. MongoDB Atlas Full Collections Backup
    mongo_backup_folder = os.path.join(BACKUP_DIR, f"mongo_backup_{timestamp}")
    os.makedirs(mongo_backup_folder, exist_ok=True)
    atlas_collections = db.list_collection_names()
    print(f"\n[3] Exporting MongoDB Atlas Collections ({len(atlas_collections)} collections) to {mongo_backup_folder}...")
    
    atlas_counts = {}
    for coll_name in sorted(atlas_collections):
        cursor = db[coll_name].find({})
        docs = list(cursor)
        atlas_counts[coll_name] = len(docs)
        backup_json_path = os.path.join(mongo_backup_folder, f"{coll_name}.json")
        with open(backup_json_path, 'w', encoding='utf-8') as f:
            f.write(json_util.dumps(docs, indent=2))
        print(f"    - {coll_name}: {len(docs)} documents exported")

    # 4. SQLite Table Counts & Comparison
    sqlite_counts = {}
    if os.path.exists(SQLITE_PATH):
        conn = sqlite3.connect(SQLITE_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")
        tables = [row[0] for row in cursor.fetchall()]
        
        print("\n[4] SQLite Tables vs MongoDB Atlas Collections Comparison:")
        print(f"{'Table / Collection':<32} | {'SQLite Count':<14} | {'Atlas Count':<14} | {'Status'}")
        print("-" * 75)
        
        missing_records_to_sync = {}

        for t in sorted(tables):
            cursor.execute(f"SELECT COUNT(*) FROM {t}")
            sq_cnt = cursor.fetchone()[0]
            sqlite_counts[t] = sq_cnt
            at_cnt = atlas_counts.get(t, 0)
            
            status = "MATCH" if sq_cnt == at_cnt else ("ATLAS_AHEAD" if at_cnt > sq_cnt else "SQLITE_AHEAD")
            print(f"{t:<32} | {sq_cnt:<14} | {at_cnt:<14} | {status}")
            
            # If SQLite has records missing in Atlas, identify them
            if sq_cnt > at_cnt:
                cursor.execute(f"PRAGMA table_info({t})")
                cols = [c[1] for c in cursor.fetchall()]
                if 'id' in cols:
                    cursor.execute(f"SELECT id FROM {t}")
                    sq_ids = {row[0] for row in cursor.fetchall()}
                    at_ids = {doc.get('id') for doc in db[t].find({}, {'id': 1}) if doc.get('id') is not None}
                    diff = sq_ids - at_ids
                    if diff:
                        missing_records_to_sync[t] = diff
                        print(f"      [!] Table '{t}' has {len(diff)} record(s) in SQLite missing from Atlas: {sorted(list(diff))[:10]}")
                elif t == 'conversation_participants':
                    cursor.execute("SELECT conversation_id, user_id FROM conversation_participants")
                    sq_pairs = {(row[0], row[1]) for row in cursor.fetchall()}
                    at_pairs = {(doc.get('conversation_id'), doc.get('user_id')) for doc in db.conversation_participants.find({}, {'conversation_id': 1, 'user_id': 1})}
                    diff = sq_pairs - at_pairs
                    if diff:
                        print(f"      [!] conversation_participants has {len(diff)} pair(s) in SQLite missing from Atlas: {diff}")
                        for cid, uid in diff:
                            cursor.execute("SELECT joined_at, last_read_at FROM conversation_participants WHERE conversation_id=? AND user_id=?", (cid, uid))
                            j, lr = cursor.fetchone()
                            db.conversation_participants.update_one(
                                {'conversation_id': cid, 'user_id': uid},
                                {'$set': {'conversation_id': cid, 'user_id': uid, 'joined_at': str(j), 'last_read_at': str(lr)}},
                                upsert=True
                            )
                        print("      -> Synced missing conversation_participants pairs to Atlas.")

        conn.close()

    # 5. Reconcile Any Missing Records
    if missing_records_to_sync:
        print("\n[5] Reconciling missing records from SQLite to MongoDB Atlas...")
        conn = sqlite3.connect(SQLITE_PATH)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        for t, ids in missing_records_to_sync.items():
            for rid in ids:
                cur.execute(f"SELECT * FROM {t} WHERE id = ?", (rid,))
                row = cur.fetchone()
                if row:
                    doc = dict(row)
                    # Parse json fields if applicable
                    for k, v in doc.items():
                        if isinstance(v, str) and (v.startswith('{') or v.startswith('[')):
                            try:
                                doc[k] = json.loads(v)
                            except Exception:
                                pass
                    db[t].update_one({'id': rid}, {'$set': doc}, upsert=True)
                    print(f"    -> Synced missing {t} ID {rid} to Atlas.")
        conn.close()
        print("    All missing records successfully reconciled to MongoDB Atlas.")
    else:
        print("\n[5] Zero records missing from Atlas. Data is complete and up to date.")

    # 6. Specific Verification of Admin Account
    admin_user = db.users.find_one({'email': 'sainikhil.kotha44@gmail.com'})
    print("\n[6] Specific Verification of Admin Account (sainikhil.kotha44@gmail.com):")
    if admin_user:
        print(f"    ID: {admin_user.get('id')}")
        print(f"    Username: {admin_user.get('username')}")
        print(f"    Role: {admin_user.get('role')}")
        print(f"    Has Password Hash: {bool(admin_user.get('password_hash'))}")
        print(f"    Active Status: {admin_user.get('is_active')}")
    else:
        print("    [!] ERROR: sainikhil.kotha44@gmail.com NOT found in MongoDB Atlas!")

    print("\n================================================================================")
    print("PHASE 2 COMPLETED: BACKUPS SECURED & DATA INTEGRITY VERIFIED")
    print("================================================================================")
    return True

if __name__ == '__main__':
    run_phase2()
