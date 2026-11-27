import logging
import os
import re
import time
import threading
from typing import Optional, Dict, Any, List
from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.database import Database
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError

# Ensure DNS resolution is reliable across local routers for Atlas mongodb+srv URIs
try:
    import dns.resolver
    _custom_resolver = dns.resolver.Resolver(configure=False)
    _custom_resolver.nameservers = ['8.8.8.8', '1.1.1.1', '8.8.4.4']
    dns.resolver.default_resolver = _custom_resolver
except Exception:
    pass

logger = logging.getLogger(__name__)


class DatabaseUnavailableError(Exception):
    """Raised when an operation requires MongoDB Atlas but the database is unreachable."""
    def __init__(self, message="Database service is temporarily unavailable. Please try again shortly."):
        super().__init__(message)
        self.message = message


def sanitize_mongo_uri(uri: Optional[str]) -> str:
    """Mask credentials in MongoDB connection string for safe diagnostic logging."""
    if not uri:
        return "<not-configured>"
    return re.sub(r'//([^:]+):([^@]+)@', r'//\1:***@', uri)


class MongoManager:
    """
    Centralized MongoDB Connection and Collection Manager.
    Manages MongoClient singleton, connection health checks, index creation,
    and sanitized data access with thread-safety and reconnect throttling.
    """
    _instance: Optional['MongoManager'] = None
    _lock = threading.Lock()
    _client: Optional[MongoClient] = None
    _db: Optional[Database] = None
    _last_failure_time: float = 0.0
    _RECONNECT_COOLDOWN: float = 4.0

    def __init__(self, uri: Optional[str] = None, db_name: Optional[str] = None):
        self.uri = uri or os.environ.get('MONGODB_URI')
        self.db_name = db_name or os.environ.get('MONGODB_DB_NAME') or 'edupredict_db'

    @classmethod
    def get_instance(cls, uri: Optional[str] = None, db_name: Optional[str] = None) -> 'MongoManager':
        with cls._lock:
            if cls._instance is None:
                cls._instance = cls(uri=uri, db_name=db_name)
            elif (uri and cls._instance.uri != uri) or (db_name and cls._instance.db_name != db_name):
                cls._instance.close()
                cls._instance = cls(uri=uri or cls._instance.uri, db_name=db_name or cls._instance.db_name)
            return cls._instance

    def connect(self, timeout_ms: int = 4000) -> bool:
        """Establishes MongoDB client connection and runs ping command with throttled retry."""
        if not self.uri:
            logger.warning("MongoDB connection aborted: MONGODB_URI is not set.")
            return False

        if self.uri and self.uri.startswith(('mock://', 'memory://')):
            from backend.database.mock_mongo import MockMongoClient
            with self._lock:
                self._client = MockMongoClient()
                self._db = self._client[self.db_name]
                self._last_failure_time = 0.0
                logger.info("Connected to in-memory Mock MongoDB (%s)", self.db_name)
                return True

        # Throttled reconnect: prevent worker thread starvation when cluster is offline
        now = time.time()
        if (now - self._last_failure_time) < self._RECONNECT_COOLDOWN:
            return False

        with self._lock:
            # Double-check if already connected by another thread
            if self._client is not None and self._db is not None:
                return True

            try:
                self._client = MongoClient(
                    self.uri,
                    serverSelectionTimeoutMS=timeout_ms,
                    connectTimeoutMS=timeout_ms,
                    socketTimeoutMS=timeout_ms,
                    maxPoolSize=50,
                    minPoolSize=5,
                    retryWrites=True
                )
                # Run genuine database ping to verify primary reachability
                self._client.admin.command('ping')
                self._db = self._client[self.db_name]
                self._last_failure_time = 0.0
                logger.info("Successfully connected to MongoDB (%s)", self.db_name)
                return True
            except (ConnectionFailure, ServerSelectionTimeoutError) as exc:
                self._last_failure_time = time.time()
                logger.error("Failed to connect to MongoDB (%s): %s", sanitize_mongo_uri(self.uri), exc)
                self.close()
                return False
            except Exception as exc:
                self._last_failure_time = time.time()
                logger.error("Unexpected error connecting to MongoDB (%s): %s", sanitize_mongo_uri(self.uri), exc)
                self.close()
                return False

    def close(self):
        """Safely close client connection and reset database handle."""
        if self._client:
            try:
                self._client.close()
            except Exception:
                pass
        self._client = None
        self._db = None

    @property
    def is_connected(self) -> bool:
        if self._client is None or self._db is None:
            return False
        try:
            self._client.admin.command('ping')
            return True
        except Exception:
            return False

    @property
    def db(self) -> Optional[Database]:
        if self._db is None:
            self.connect()
        return self._db

    def get_db_or_raise(self) -> Database:
        """Returns active Database instance or raises DatabaseUnavailableError."""
        database = self.db
        if database is None:
            raise DatabaseUnavailableError("Database service is temporarily unavailable. Please try again shortly.")
        return database

    def ping(self) -> Dict[str, Any]:
        """Runs a ping command against MongoDB and measures round-trip latency."""
        if not self.uri:
            return {'healthy': False, 'error': 'MONGODB_URI is not configured in environment'}
        if self._client is None:
            if not self.connect():
                return {'healthy': False, 'error': 'Could not establish connection to MongoDB'}

        start = time.perf_counter()
        try:
            res = self._client.admin.command('ping')
            latency_ms = (time.perf_counter() - start) * 1000.0
            return {
                'healthy': bool(res.get('ok') == 1.0),
                'latency_ms': round(latency_ms, 2),
                'db_name': self.db_name
            }
        except Exception as e:
            return {'healthy': False, 'error': str(e)}

    def create_indexes(self):
        """Creates unique constraints, compound indexes, and performance indexes."""
        if self.db is None:
            return

        db = self.db
        logger.info("Creating MongoDB indexes across collections...")

        # 1. users
        db.users.create_index([("id", ASCENDING)], unique=True)
        db.users.create_index([("username", ASCENDING)], unique=True)
        db.users.create_index([("email", ASCENDING)], unique=True)
        db.users.create_index(
            [("google_id", ASCENDING)],
            unique=True,
            partialFilterExpression={"google_id": {"$type": "string"}}
        )
        db.users.create_index([("role", ASCENDING)])

        # 2. password_reset_otps
        db.password_reset_otps.create_index([("id", ASCENDING)], unique=True)
        db.password_reset_otps.create_index([("email", ASCENDING)])
        db.password_reset_otps.create_index([("expires_at", ASCENDING)], expireAfterSeconds=0)

        # 3. subjects
        db.subjects.create_index([("id", ASCENDING)], unique=True)
        db.subjects.create_index([("code", ASCENDING)], unique=True)
        db.subjects.create_index([("instructor_id", ASCENDING)])
        db.subjects.create_index([("student_id", ASCENDING)])

        # 4. topics
        db.topics.create_index([("id", ASCENDING)], unique=True)
        db.topics.create_index([("subject_id", ASCENDING), ("order_index", ASCENDING)])

        # 5. assessments
        db.assessments.create_index([("id", ASCENDING)], unique=True)
        db.assessments.create_index([("subject_id", ASCENDING)])
        db.assessments.create_index([("topic_id", ASCENDING)])

        # 6. student_assessment_results
        db.student_assessment_results.create_index([("id", ASCENDING)], unique=True)
        db.student_assessment_results.create_index([("student_id", ASCENDING), ("assessment_id", ASCENDING)])
        db.student_assessment_results.create_index([("submission_date", DESCENDING)])

        # 7. topic_materials
        db.topic_materials.create_index([("id", ASCENDING)], unique=True)
        db.topic_materials.create_index([("topic_id", ASCENDING)])
        db.topic_materials.create_index([("user_id", ASCENDING)])

        # 8. prediction_records
        db.prediction_records.create_index([("id", ASCENDING)], unique=True)
        db.prediction_records.create_index([("student_id", ASCENDING), ("topic_id", ASCENDING)])
        db.prediction_records.create_index([("created_at", DESCENDING)])

        # 9. model_versions
        db.model_versions.create_index([("id", ASCENDING)], unique=True)
        db.model_versions.create_index([("version_tag", ASCENDING)], unique=True)
        db.model_versions.create_index([("is_active", ASCENDING)])

        # 10. dataset_records
        db.dataset_records.create_index([("id", ASCENDING)], unique=True)
        db.dataset_records.create_index([("is_active_training_set", ASCENDING)])

        # 11. study_recommendations
        db.study_recommendations.create_index([("id", ASCENDING)], unique=True)
        db.study_recommendations.create_index([("student_id", ASCENDING), ("is_completed", ASCENDING)])

        # 12. instructor_alerts
        db.instructor_alerts.create_index([("id", ASCENDING)], unique=True)
        db.instructor_alerts.create_index([("student_id", ASCENDING), ("is_reviewed", ASCENDING)])
        db.instructor_alerts.create_index([("instructor_id", ASCENDING)])

        # 13. conversations
        db.conversations.create_index([("id", ASCENDING)], unique=True)
        db.conversations.create_index([("updated_at", DESCENDING)])

        # 14. conversation_participants
        db.conversation_participants.create_index([("conversation_id", ASCENDING), ("user_id", ASCENDING)], unique=True)
        db.conversation_participants.create_index([("user_id", ASCENDING)])

        # 15. chat_messages
        db.chat_messages.create_index([("id", ASCENDING)], unique=True)
        db.chat_messages.create_index([("conversation_id", ASCENDING), ("created_at", ASCENDING)])
        db.chat_messages.create_index([("sender_id", ASCENDING)])

        # 16. notifications
        db.notifications.create_index([("id", ASCENDING)], unique=True)
        db.notifications.create_index([("user_id", ASCENDING), ("is_read", ASCENDING), ("created_at", DESCENDING)])

        logger.info("All MongoDB indexes successfully ensured.")

    def close(self):
        if self._client:
            self._client.close()
            self._client = None
            self._db = None

# Singleton accessor
def get_mongo_db() -> Optional[Database]:
    manager = MongoManager.get_instance()
    return manager.db
