from flask_cors import CORS
from flask_socketio import SocketIO
from backend.database.mongo_engine import MongoDatabaseAdapter

# Centralized MongoDB Atlas Database Adapter (SQLite and SQLAlchemy removed)
db = MongoDatabaseAdapter()
cors = CORS()
socketio = SocketIO(cors_allowed_origins="*", async_mode='threading', manage_session=False)
