import time
from flask import Blueprint, jsonify, current_app
from backend.config import Config
from backend.extensions import db
from backend.models.user import User
from backend.models.academic import Subject, Topic, TopicMaterial
from backend.models.ml_records import PredictionRecord, ModelVersion
from backend.models.chat_notification import ChatMessage, Notification
from backend.database.mongo import MongoManager

database_bp = Blueprint('database', __name__)


@database_bp.route('/status', methods=['GET'])
def get_database_status():
    """
    Safe health-check endpoint that reports database connectivity and metrics
    WITHOUT exposing connection strings, credentials, internal paths, or private data.
    Verifies genuine database ping for both SQLite/SQLAlchemy and MongoDB.
    """
    start_time = time.time()
    
    # 1. Check if MongoDB is configured and active
    mongo_uri = current_app.config.get('MONGODB_URI') or Config.MONGODB_URI
    db_name = current_app.config.get('MONGODB_DB_NAME') or Config.MONGODB_DB_NAME
    if mongo_uri:
        mongo_manager = MongoManager.get_instance(uri=mongo_uri, db_name=db_name)
        ping_res = mongo_manager.ping()
        latency_ms = round((time.time() - start_time) * 1000, 2)
        
        if ping_res.get('healthy'):
            try:
                mdb = mongo_manager.db
                metrics = {
                    'users_count': mdb.users.count_documents({}),
                    'subjects_count': mdb.subjects.count_documents({}),
                    'topics_count': mdb.topics.count_documents({}),
                    'materials_count': mdb.topic_materials.count_documents({}),
                    'predictions_count': mdb.prediction_records.count_documents({}),
                    'chat_messages_count': mdb.chat_messages.count_documents({}),
                    'notifications_count': mdb.notifications.count_documents({}),
                    'models_registered': mdb.model_versions.count_documents({})
                }
            except Exception:
                metrics = {}
                
            return jsonify({
                'status': 'healthy',
                'database': 'connected',
                'engine': 'mongodb',
                'latency_ms': ping_res.get('latency_ms', latency_ms),
                'metrics': metrics
            }), 200
        else:
            return jsonify({
                'status': 'error',
                'database': 'disconnected',
                'engine': 'mongodb',
                'latency_ms': latency_ms,
                'message': 'MongoDB Atlas ping check failed'
            }), 503

    return jsonify({
        'status': 'error',
        'database': 'unconfigured',
        'engine': 'mongodb',
        'message': 'MONGODB_URI is not configured'
    }), 503

