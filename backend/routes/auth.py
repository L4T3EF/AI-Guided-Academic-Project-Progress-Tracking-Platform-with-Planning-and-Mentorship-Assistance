from flask import Blueprint, request, jsonify, g
from backend.models import db, User, ActivityLog
from backend.routes.auth_helpers import generate_token, jwt_required

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')

@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'A JSON object is required'}), 400

    name = data.get('name')
    email = data.get('email')
    password = data.get('password')
    role = data.get('role', 'student')
    department = data.get('department', '')

    if not all(isinstance(value, str) for value in (name, email, password, role, department)):
        return jsonify({'error': 'Name, email, password, role, and department must be text'}), 400

    name = name.strip()
    email = email.strip().lower()
    password = password
    role = role.strip().lower()
    department = department.strip()

    if not name or not email or not password:
        return jsonify({'error': 'Name, email, and password are required'}), 400
    if len(password) < 8:
        return jsonify({'error': 'Password must be at least 8 characters'}), 400
    if '@' not in email or any(character.isspace() for character in email):
        return jsonify({'error': 'A valid email address is required'}), 400

    if role not in ['student', 'mentor']:
        return jsonify({'error': 'Role must be student or mentor'}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({'error': 'An account with this email already exists'}), 400

    user = User(
        name=name,
        email=email,
        role=role,
        department=department or 'Computer Science & Engineering'
    )
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    token = generate_token(user)
    return jsonify({
        'message': 'Registration successful',
        'token': token,
        'user': user.to_dict()
    }), 201


@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'A JSON object is required'}), 400
    email = data.get('email')
    password = data.get('password')

    if not isinstance(email, str) or not isinstance(password, str):
        return jsonify({'error': 'Email and password must be text'}), 400
    email = email.strip().lower()

    if not email or not password:
        return jsonify({'error': 'Email and password are required'}), 400

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return jsonify({'error': 'Invalid email or password'}), 401

    token = generate_token(user)
    return jsonify({
        'message': 'Login successful',
        'token': token,
        'user': user.to_dict()
    }), 200


@auth_bp.route('/me', methods=['GET'])
@jwt_required
def get_me():
    return jsonify({'user': g.current_user.to_dict()}), 200


@auth_bp.route('/profile', methods=['PUT'])
@jwt_required
def update_profile():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'A JSON object is required'}), 400
    user = g.current_user

    for field in ('name', 'department', 'bio', 'avatar_url'):
        if field in data and not isinstance(data[field], str):
            return jsonify({'error': f'{field} must be text'}), 400
    if 'name' in data:
        name = data['name'].strip()
        if not name:
            return jsonify({'error': 'Name cannot be empty'}), 400
        user.name = name
    if 'department' in data:
        user.department = data['department'].strip()
    if 'bio' in data:
        user.bio = data['bio'].strip()
    if 'avatar_url' in data:
        user.avatar_url = data['avatar_url'].strip()

    db.session.commit()
    return jsonify({'message': 'Profile updated successfully', 'user': user.to_dict()}), 200


@auth_bp.route('/change-password', methods=['PUT'])
@jwt_required
def change_password():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'A JSON object is required'}), 400
    old_password = data.get('old_password')
    new_password = data.get('new_password')

    if not isinstance(old_password, str) or not isinstance(new_password, str):
        return jsonify({'error': 'Both passwords must be text'}), 400

    if not old_password or not new_password:
        return jsonify({'error': 'Both old and new passwords are required'}), 400

    if not g.current_user.check_password(old_password):
        return jsonify({'error': 'Incorrect current password'}), 400

    if len(new_password) < 8:
        return jsonify({'error': 'New password must be at least 8 characters'}), 400

    g.current_user.set_password(new_password)
    db.session.commit()
    return jsonify({'message': 'Password changed successfully'}), 200


@auth_bp.route('/mentors', methods=['GET'])
@jwt_required
def list_mentors():
    """Returns list of all mentors for students to choose when creating projects."""
    mentors = User.query.filter_by(role='mentor').all()
    return jsonify({'mentors': [m.to_dict() for m in mentors]}), 200
