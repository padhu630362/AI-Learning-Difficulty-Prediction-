#!/usr/bin/env python
"""
Migration Utility: SQLite to MongoDB Atlas
Migrates all tables and documents from backend/data/app.db to MongoDB.
Preserves user credentials, password hashes, academic records, and model metadata.
"""
import os
import sys
import json
import sqlite3
import shutil
import logging
from datetime import datetime
from typing import Dict, Any, List

# Ensure project root is in python path
basedir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
if basedir not in sys.path:
    sys.path.insert(0, basedir)

from backend.config import Config
from backend.database.mongo import MongoManager

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')
logger = logging.getLogger('migration')

TABLE_COLLECTION_MAP = {
    'users': 'users',
    'password_reset_otps': 'password_reset_otps',
    'subjects': 'subjects',
    'topics': 'topics',
    'assessments': 'assessments',
    'student_assessment_results': 'student_assessment_results',
    'topic_materials': 'topic_materials',
    'prediction_records': 'prediction_records',
    'model_versions': 'model_versions',
    'dataset_records': 'dataset_records',
    'shadow_audit_records': 'shadow_audit_records',
    'outlier_telemetry_records': 'outlier_telemetry_records',
    'system_settings': 'system_settings',
    'study_recommendations': 'study_recommendations',
    'instructor_alerts': 'instructor_alerts',
    'alert_follow_ups': 'alert_follow_ups',
    'audit_events': 'audit_events',
    'conversations': 'conversations',
    'conversation_participants': 'conversation_participants',
    'chat_messages': 'chat_messages',
    'notifications': 'notifications'
}

JSON_FIELDS = {
    'prediction_records': ['contributing_factors'],
    'model_versions': ['confusion_matrix', 'classification_report', 'feature_importances', 'parameters'],
    'dataset_records': ['columns_list', 'validation_details'],
    'audit_events': ['details']
}

def parse_val(val: Any, field_name: str, table_name: str) -> Any:
    if val is None:
        return None
    if table_name in JSON_FIELDS and field_name in JSON_FIELDS[table_name]:
        if isinstance(val, (dict, list)):
            return val
        if isinstance(val, str) and val.strip():
            try:
                return json.loads(val)
            except Exception:
                return val
    return val

def run_migration(mongo_uri: str = None, db_name: str = None) -> Dict[str, Any]:
    sqlite_path = os.path.join(basedir, 'backend', 'data', 'app.db')
    if not os.path.exists(sqlite_path):
        raise FileNotFoundError(f"SQLite database not found at {sqlite_path}")

    # 1. Create a safe backup before migration
    backup_dir = os.path.join(basedir, 'backend', 'data', 'backups')
    os.makedirs(backup_dir, exist_ok=True)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_path = os.path.join(backup_dir, f'app_backup_pre_mongo_{timestamp}.db')
    shutil.copy2(sqlite_path, backup_path)
    logger.info("Created pre-migration backup at: %s", backup_path)

    # 2. Connect to MongoDB
    manager = MongoManager(uri=mongo_uri or Config.MONGODB_URI, db_name=db_name or Config.MONGODB_DB_NAME)
    if not manager.connect():
        raise ConnectionError(
            f"Could not connect to MongoDB with URI: {manager.uri or 'NOT SET'}. "
            "Verify MONGODB_URI and network access."
        )

    db = manager.db
    sqlite_conn = sqlite3.connect(sqlite_path)
    sqlite_conn.row_factory = sqlite3.Row
    sqlite_cursor = sqlite_conn.cursor()

    migration_report = {
        'status': 'success',
        'backup_path': backup_path,
        'timestamp': datetime.utcnow().isoformat(),
        'target_db': manager.db_name,
        'collections': {}
    }

    try:
        # 3. Migrate each table
        for table, coll_name in TABLE_COLLECTION_MAP.items():
            # Check if table exists in SQLite
            sqlite_cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,))
            if not sqlite_cursor.fetchone():
                continue

            sqlite_cursor.execute(f"SELECT * FROM \"{table}\"")
            rows = sqlite_cursor.fetchall()
            row_count = len(rows)

            coll = db[coll_name]
            coll.delete_many({})  # Clean start for idempotency

            inserted_count = 0
            if row_count > 0:
                docs = []
                for row in rows:
                    doc = {}
                    for key in row.keys():
                        val = row[key]
                        doc[key] = parse_val(val, key, table)
                    docs.append(doc)

                if docs:
                    res = coll.insert_many(docs)
                    inserted_count = len(res.inserted_ids)

            # Verification count
            mongo_count = coll.count_documents({})
            status_match = (row_count == mongo_count)

            migration_report['collections'][coll_name] = {
                'sqlite_rows': row_count,
                'mongo_documents': mongo_count,
                'verified': status_match
            }
            logger.info("Table '%s' -> Collection '%s': %d SQLite rows, %d MongoDB docs (Match: %s)",
                        table, coll_name, row_count, mongo_count, status_match)

        # 4. Ensure all indexes
        manager.create_indexes()

        # 5. Data integrity verification
        # Verify users collection
        user_doc = db.users.find_one({'username': 'admin'})
        if user_doc:
            logger.info("Verified 'admin' user document present in MongoDB: ID=%s, email=%s",
                        user_doc.get('id'), user_doc.get('email'))

        # Verify active model version
        active_model = db.model_versions.find_one({'is_active': 1})
        if active_model:
            logger.info("Verified active model version in MongoDB: %s (Accuracy: %s)",
                        active_model.get('version_tag'), active_model.get('accuracy'))

        migration_report['all_verified'] = all(c['verified'] for c in migration_report['collections'].values())
        return migration_report

    finally:
        sqlite_conn.close()

if __name__ == '__main__':
    uri = sys.argv[1] if len(sys.argv) > 1 else None
    db_name = sys.argv[2] if len(sys.argv) > 2 else None
    try:
        report = run_migration(mongo_uri=uri, db_name=db_name)
        print("\n" + "="*50)
        print("MIGRATION COMPLETED SUCCESSFULLY")
        print("="*50)
        print(json.dumps(report, indent=2))
    except Exception as e:
        logger.error("Migration failed: %s", e)
        sys.exit(1)

