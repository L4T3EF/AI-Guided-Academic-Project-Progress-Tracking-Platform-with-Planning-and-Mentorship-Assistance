from functools import wraps
from datetime import datetime, timezone, timedelta
import jwt
from flask import request, jsonify, g, current_app
from backend.models import db, User

def generate_token(user):
    payload = {
        'user_id': user.id,
        'email': user.email,
        'role': user.role,
        'name': user.name,
        'exp': datetime.now(timezone.utc) + timedelta(
            days=current_app.config.get('JWT_ACCESS_TOKEN_EXPIRES_DAYS', 7)
        )
    }
    token = jwt.encode(payload, current_app.config['JWT_SECRET_KEY'], algorithm='HS256')
    return token


def jwt_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get('Authorization', None)
        if not auth_header:
            return jsonify({'error': 'Authorization header is missing'}), 401
            
        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != 'bearer':
            return jsonify({'error': 'Authorization header must be Bearer token'}), 401
            
        token = parts[1]
        try:
            payload = jwt.decode(token, current_app.config['JWT_SECRET_KEY'], algorithms=['HS256'])
        except jwt.ExpiredSignatureError:
            return jsonify({'error': 'Token has expired. Please log in again.'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'error': 'Invalid token'}), 401

        user_id = payload.get('user_id')
        if not isinstance(user_id, int):
            return jsonify({'error': 'Invalid token'}), 401
        user = db.session.get(User, user_id)
        if not user:
            return jsonify({'error': 'User no longer exists'}), 401
        g.current_user = user

        return f(*args, **kwargs)
    return decorated


def can_access_project(user, project):
    if project.student_id == user.id:
        return True
    assignment = project.mentor_assignment
    return (
        user.role == 'mentor'
        and assignment is not None
        and assignment.mentor_id == user.id
    )


def role_required(required_role):
    def decorator(f):
        @wraps(f)
        @jwt_required
        def decorated_function(*args, **kwargs):
            if g.current_user.role != required_role:
                return jsonify({'error': f'Access forbidden: requires {required_role} role'}), 403
            return f(*args, **kwargs)
        return decorated_function
    return decorator
