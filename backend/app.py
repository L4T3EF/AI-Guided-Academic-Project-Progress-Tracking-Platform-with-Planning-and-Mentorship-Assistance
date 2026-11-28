import os
import sqlite3
from flask import Flask, jsonify
from flask_cors import CORS
from sqlalchemy import event
from sqlalchemy.engine import Engine
from backend.config import Config
from backend.models import db
from backend.routes.auth import auth_bp
from backend.routes.projects import projects_bp
from backend.routes.milestones import milestones_bp
from backend.routes.mentor import mentor_bp
from backend.routes.notifications import notifications_bp
from backend.routes.ai import ai_bp


@event.listens_for(Engine, 'connect')
def enable_sqlite_foreign_keys(connection, _):
    if isinstance(connection, sqlite3.Connection):
        cursor = connection.cursor()
        cursor.execute('PRAGMA foreign_keys=ON')
        cursor.close()


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Ensure instance directory exists for SQLite
    os.makedirs(app.instance_path, exist_ok=True)

    # Enable CORS
    CORS(
        app,
        resources={r'/api/*': {'origins': app.config['CORS_ORIGINS']}},
        supports_credentials=False
    )

    # Initialize SQLite database with SQLAlchemy
    db.init_app(app)

    # Register Blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(projects_bp)
    app.register_blueprint(milestones_bp)
    app.register_blueprint(mentor_bp)
    app.register_blueprint(notifications_bp)
    app.register_blueprint(ai_bp)

    @app.route('/', methods=['GET'])
    def api_status():
        return jsonify({
            'status': 'running',
            'service': 'Academic Project Progress Tracking API',
            'health_url': '/api/health'
        }), 200

    @app.route('/api/health', methods=['GET'])
    def health_check():
        return jsonify({
            'status': 'healthy',
            'service': 'Academic Project Progress Tracking API',
            'database': 'SQLite initialized'
        }), 200

    with app.app_context():
        db.create_all()

    return app

if __name__ == '__main__':
    application = create_app()
    application.run(
        host='127.0.0.1',
        port=5000,
        debug=application.config['DEBUG']
    )
