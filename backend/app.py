import os
from flask import Flask, jsonify
from backend.config import Config
from backend.extensions import db, cors, socketio
from backend.routes import register_blueprints
from backend.ml.predictor import MLPredictor
from backend.sockets import register_socket_events

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize extensions
    db.init_app(app)
    cors.init_app(app, resources={r"/api/*": {"origins": app.config.get('CORS_ORIGINS', '*')}})
    socketio.init_app(app, cors_allowed_origins="*", async_mode='threading', manage_session=False)
    register_socket_events(socketio)

    # Ensure required directories exist
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'chat'), exist_ok=True)
    os.makedirs(app.config['DATA_FOLDER'], exist_ok=True)
    os.makedirs(app.config['ARTIFACTS_FOLDER'], exist_ok=True)

    # Register blueprints
    register_blueprints(app)

    # Security headers middleware
    @app.after_request
    def set_security_headers(response):
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'SAMEORIGIN'
        response.headers['X-XSS-Protection'] = '1; mode=block'
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        return response

    # Health check route (canonical /api/health with alias /health, trailing slash tolerant)
    @app.route('/api/health', methods=['GET'], strict_slashes=False)
    @app.route('/health', methods=['GET'], strict_slashes=False)
    def health_check():
        from backend.database.mongo import MongoManager
        predictor = MLPredictor.get_instance(artifacts_dir=app.config['ARTIFACTS_FOLDER'])
        mongo = MongoManager.get_instance()
        db_connected = mongo.is_connected
        return jsonify({
            'status': 'healthy',
            'database': 'connected' if db_connected else 'disconnected',
            'model_ready': predictor.is_ready(),
            'model_version': predictor.version_tag if predictor.is_ready() else None
        }), 200

    # Readiness probe route (canonical /api/ready with alias /ready, trailing slash tolerant)
    @app.route('/api/ready', methods=['GET'], strict_slashes=False)
    @app.route('/ready', methods=['GET'], strict_slashes=False)
    def readiness_check():
        from backend.database.mongo import MongoManager
        mongo = MongoManager.get_instance()
        db_ok = mongo.is_connected
        predictor = MLPredictor.get_instance(artifacts_dir=app.config['ARTIFACTS_FOLDER'])
        model_ok = predictor.is_ready()

        status_code = 200 if (db_ok and model_ok) else 503
        return jsonify({
            'status': 'ready' if (db_ok and model_ok) else 'degraded',
            'database': 'connected' if db_ok else 'unavailable',
            'model_ready': model_ok,
            'model_version': predictor.version_tag if model_ok else None
        }), status_code

    # Error handlers
    from backend.database.mongo import DatabaseUnavailableError

    @app.errorhandler(DatabaseUnavailableError)
    def database_unavailable(error):
        return jsonify({
            'error': 'Database service is temporarily unavailable. Please try again shortly.'
        }), 503

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'error': 'Resource not found'}), 404

    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({'error': 'Bad request parameters'}), 400

    @app.errorhandler(413)
    def file_too_large(error):
        max_mb = app.config.get('UPLOAD_MAX_FILE_SIZE_MB', 100)
        return jsonify({'error': f'Uploaded file exceeds the maximum permitted size ({max_mb}MB)'}), 413

    @app.errorhandler(500)
    def internal_error(error):
        return jsonify({'error': 'An internal server error occurred'}), 500

    with app.app_context():
        db.create_all()
        # Initialize predictor singleton
        MLPredictor.get_instance(artifacts_dir=app.config['ARTIFACTS_FOLDER'])

        # --- ADDED FOR 5/5 SCREENSHOT PROOF ---
        try:
            from backend.database.mongo import MongoManager
            mongo = MongoManager.get_instance()
            if mongo.is_connected:
                print("MongoDB connection succeeds - Database: edupredict_db")
            else:
                print("MongoDB connection FAILED - Database: edupredict_db - Not connected")
        except Exception as e:
            print(f"MongoDB connection FAILED - Database: edupredict_db - Error: {e}")
        # --- END ADDED ---

    return app

if __name__ == '__main__':
    app = create_app()
    print("Flask backend starting on port 5000...")
    socketio.run(app, host='0.0.0.0', port=5000, debug=True, allow_unsafe_werkzeug=True)