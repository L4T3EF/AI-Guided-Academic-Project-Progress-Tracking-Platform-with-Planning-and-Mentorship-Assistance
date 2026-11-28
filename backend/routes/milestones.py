import math
from datetime import datetime
from flask import Blueprint, request, jsonify, g
from backend.models import db, Project, Milestone, ActivityLog
from backend.routes.auth_helpers import can_access_project, jwt_required
from backend.services.risk_engine import recalculate_project_health

milestones_bp = Blueprint('milestones', __name__, url_prefix='/api/milestones')
VALID_PRIORITIES = {'Low', 'Medium', 'High', 'Urgent'}


def _json_object():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else None


def _number(data, field, default, minimum, maximum):
    value = data.get(field, default)
    if isinstance(value, bool):
        raise ValueError(f'{field} must be a number between {minimum} and {maximum}')
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError(f'{field} must be a number between {minimum} and {maximum}')
    if not math.isfinite(number) or not minimum <= number <= maximum:
        raise ValueError(f'{field} must be a number between {minimum} and {maximum}')
    return number


def _positive_id(value, field):
    if isinstance(value, bool):
        raise ValueError(f'{field} must be a positive integer')
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        raise ValueError(f'{field} must be a positive integer')
    if parsed <= 0 or str(parsed) != str(value).strip():
        raise ValueError(f'{field} must be a positive integer')
    return parsed


def _owner_can_manage(user, project):
    return user.role == 'student' and project.student_id == user.id


def _date(value):
    if not isinstance(value, str):
        raise ValueError('deadline must use YYYY-MM-DD format')
    try:
        return datetime.strptime(value, '%Y-%m-%d').date()
    except ValueError:
        raise ValueError('deadline must use YYYY-MM-DD format')

@milestones_bp.route('', methods=['GET'])
@jwt_required
def get_milestones():
    try:
        project_id = _positive_id(request.args.get('project_id'), 'project_id')
    except ValueError as error:
        return jsonify({'error': str(error)}), 400
    if not project_id:
        return jsonify({'error': 'project_id query param is required'}), 400

    project = Project.query.get_or_404(project_id)
    if not can_access_project(g.current_user, project):
        return jsonify({'error': 'Unauthorized to view this project'}), 403
    milestones = Milestone.query.filter_by(project_id=project_id).order_by(Milestone.order_index, Milestone.deadline).all()
    return jsonify({'milestones': [m.to_dict() for m in milestones]}), 200


@milestones_bp.route('', methods=['POST'])
@jwt_required
def create_milestone():
    user = g.current_user
    data = _json_object()
    if data is None:
        return jsonify({'error': 'A JSON object is required'}), 400

    project_id = data.get('project_id')
    title = data.get('title', '')
    description = data.get('description', '')
    deadline_str = data.get('deadline')
    priority = data.get('priority', 'Medium')

    if not project_id or not title or not deadline_str:
        return jsonify({'error': 'project_id, title, and deadline are required'}), 400
    if not isinstance(title, str) or not isinstance(description, str):
        return jsonify({'error': 'title and description must be text'}), 400
    title = title.strip()
    description = description.strip()
    if not title:
        return jsonify({'error': 'title cannot be empty'}), 400
    if not isinstance(priority, str) or priority not in VALID_PRIORITIES:
        return jsonify({'error': 'priority must be Low, Medium, High, or Urgent'}), 400

    try:
        project_id = _positive_id(project_id, 'project_id')
        deadline = _date(deadline_str)
        weight = _number(data, 'weight', 1.0, 0.1, 10.0)
        completion_percentage = _number(data, 'completion_percentage', 0.0, 0.0, 100.0)
    except ValueError as error:
        return jsonify({'error': str(error)}), 400

    project = Project.query.get_or_404(project_id)
    if not _owner_can_manage(user, project):
        return jsonify({'error': 'Only the student project owner can add milestones'}), 403

    max_order = db.session.query(db.func.max(Milestone.order_index)).filter_by(project_id=project.id).scalar() or 0

    milestone = Milestone(
        project_id=project.id,
        title=title,
        description=description,
        deadline=deadline,
        priority=priority,
        weight=weight,
        completion_percentage=completion_percentage,
        order_index=max_order + 1
    )
    db.session.add(milestone)
    db.session.flush()

    # Log activity
    log = ActivityLog(
        user_id=user.id,
        project_id=project.id,
        action='Added Milestone',
        details=f"Milestone '{title}' was added by {user.name}."
    )
    db.session.add(log)
    db.session.commit()

    # Recalculate health
    recalculate_project_health(project.id)

    return jsonify({
        'message': 'Milestone created successfully',
        'milestone': milestone.to_dict(),
        'project_progress': project.progress,
        'project_risk': project.risk_level
    }), 201


@milestones_bp.route('/<int:milestone_id>', methods=['PUT'])
@jwt_required
def update_milestone(milestone_id):
    milestone = Milestone.query.get_or_404(milestone_id)
    project = milestone.project
    user = g.current_user

    if not _owner_can_manage(user, project):
        return jsonify({'error': 'Only the student project owner can modify milestones'}), 403

    data = _json_object()
    if data is None:
        return jsonify({'error': 'A JSON object is required'}), 400
    if 'status' in data:
        return jsonify({'error': 'Milestone status is derived from completion and deadline'}), 400
    if 'title' in data:
        if not isinstance(data['title'], str) or not data['title'].strip():
            return jsonify({'error': 'title cannot be empty'}), 400
    if 'description' in data and not isinstance(data['description'], str):
        return jsonify({'error': 'description must be text'}), 400
    if 'priority' in data and (
        not isinstance(data['priority'], str) or data['priority'] not in VALID_PRIORITIES
    ):
        return jsonify({'error': 'priority must be Low, Medium, High, or Urgent'}), 400
    try:
        deadline = _date(data['deadline']) if data.get('deadline') else None
        weight = _number(data, 'weight', milestone.weight, 0.1, 10.0) if 'weight' in data else None
        completion = _number(data, 'completion_percentage', milestone.completion_percentage, 0.0, 100.0) if 'completion_percentage' in data else None
        order_index = _positive_id(data['order_index'], 'order_index') if 'order_index' in data else None
    except ValueError as error:
        return jsonify({'error': str(error)}), 400

    if 'title' in data:
        milestone.title = data['title'].strip()
    if 'description' in data:
        milestone.description = data['description'].strip()
    if deadline:
        milestone.deadline = deadline
    if 'priority' in data:
        milestone.priority = data['priority']
    if weight is not None:
        milestone.weight = weight
    if completion is not None:
        milestone.completion_percentage = completion
    if order_index is not None:
        milestone.order_index = order_index

    log = ActivityLog(
        user_id=user.id,
        project_id=project.id,
        action='Updated Milestone',
        details=f"Milestone '{milestone.title}' details updated."
    )
    db.session.add(log)
    db.session.commit()

    recalculate_project_health(project.id)

    return jsonify({
        'message': 'Milestone updated successfully',
        'milestone': milestone.to_dict(),
        'project_progress': project.progress,
        'project_risk': project.risk_level
    }), 200


@milestones_bp.route('/<int:milestone_id>/progress', methods=['PATCH'])
@jwt_required
def update_milestone_progress(milestone_id):
    milestone = Milestone.query.get_or_404(milestone_id)
    project = milestone.project
    user = g.current_user

    if not _owner_can_manage(user, project):
        return jsonify({'error': 'Only the student project owner can modify milestones'}), 403

    data = _json_object()
    if data is None or 'completion_percentage' not in data:
        return jsonify({'error': 'completion_percentage is required'}), 400

    try:
        new_completion = _number(data, 'completion_percentage', None, 0.0, 100.0)
    except ValueError as error:
        return jsonify({'error': str(error)}), 400
    old_completion = milestone.completion_percentage
    milestone.completion_percentage = new_completion

    log = ActivityLog(
        user_id=user.id,
        project_id=project.id,
        action='Updated Milestone Progress',
        details=f"Progress for '{milestone.title}' adjusted from {old_completion}% to {new_completion}%."
    )
    db.session.add(log)
    db.session.commit()

    recalculate_project_health(project.id)

    return jsonify({
        'message': 'Milestone progress updated',
        'milestone': milestone.to_dict(),
        'project_progress': project.progress,
        'project_risk': project.risk_level,
        'project_status': project.status
    }), 200


@milestones_bp.route('/<int:milestone_id>', methods=['DELETE'])
@jwt_required
def delete_milestone(milestone_id):
    milestone = Milestone.query.get_or_404(milestone_id)
    project = milestone.project
    user = g.current_user

    if not _owner_can_manage(user, project):
        return jsonify({'error': 'Only the student project owner can delete milestones'}), 403

    project_id = project.id
    title = milestone.title
    db.session.delete(milestone)

    log = ActivityLog(
        user_id=user.id,
        project_id=project_id,
        action='Deleted Milestone',
        details=f"Milestone '{title}' was removed by {user.name}."
    )
    db.session.add(log)
    db.session.commit()

    recalculate_project_health(project_id)

    return jsonify({
        'message': 'Milestone deleted successfully',
        'project_progress': project.progress,
        'project_risk': project.risk_level
    }), 200


@milestones_bp.route('/batch', methods=['POST'])
@jwt_required
def batch_create_milestones():
    """Import multiple milestones at once (e.g. from AI recommendation)."""
    user = g.current_user
    data = _json_object()
    if data is None:
        return jsonify({'error': 'A JSON object is required'}), 400
    project_id = data.get('project_id')
    milestones_data = data.get('milestones', [])

    if not project_id or not isinstance(milestones_data, list):
        return jsonify({'error': 'project_id and milestones array required'}), 400

    if not milestones_data:
        return jsonify({'error': 'At least one milestone is required'}), 400
    try:
        project_id = _positive_id(project_id, 'project_id')
    except ValueError as error:
        return jsonify({'error': str(error)}), 400

    project = Project.query.get_or_404(project_id)
    if not _owner_can_manage(user, project):
        return jsonify({'error': 'Only the student project owner can add milestones'}), 403

    max_order = db.session.query(db.func.max(Milestone.order_index)).filter_by(project_id=project.id).scalar() or 0
    created = []

    for idx, item in enumerate(milestones_data):
        if not isinstance(item, dict):
            return jsonify({'error': f'milestones[{idx}] must be an object'}), 400
        title = item.get('title')
        description = item.get('description', '')
        priority = item.get('priority', 'Medium')
        if not isinstance(title, str) or not title.strip() or not isinstance(description, str):
            return jsonify({'error': f'milestones[{idx}] requires a title and text description'}), 400
        if not isinstance(priority, str) or priority not in VALID_PRIORITIES:
            return jsonify({'error': f'milestones[{idx}] has an invalid priority'}), 400
        try:
            deadline = _date(item.get('deadline'))
            weight = _number(item, 'weight', 1.0, 0.1, 10.0)
            completion = _number(item, 'completion_percentage', 0.0, 0.0, 100.0)
        except ValueError as error:
            return jsonify({'error': f'milestones[{idx}]: {error}'}), 400

        m = Milestone(
            project_id=project.id,
            title=title.strip(),
            description=description.strip(),
            deadline=deadline,
            priority=priority,
            weight=weight,
            completion_percentage=completion,
            order_index=max_order + idx + 1
        )
        created.append(m)

    db.session.add_all(created)
    log = ActivityLog(
        user_id=user.id,
        project_id=project.id,
        action='Imported Milestones',
        details=f"Imported {len(created)} milestones."
    )
    db.session.add(log)
    db.session.commit()

    recalculate_project_health(project.id)

    return jsonify({
        'message': f'Successfully created {len(created)} milestones',
        'milestones': [m.to_dict() for m in created],
        'project_progress': project.progress,
        'project_risk': project.risk_level
    }), 201
