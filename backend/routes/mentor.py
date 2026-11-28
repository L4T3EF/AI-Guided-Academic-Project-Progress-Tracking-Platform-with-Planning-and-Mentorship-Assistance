from flask import Blueprint, request, jsonify, g
from backend.models import db, User, Project, Milestone, MentorAssignment, Feedback, Notification, ActivityLog
from backend.routes.auth_helpers import jwt_required, role_required

mentor_bp = Blueprint('mentor', __name__, url_prefix='/api/mentor')


def _positive_id(value):
    if isinstance(value, bool):
        return None
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return None
    return parsed if parsed > 0 else None


@mentor_bp.route('/students', methods=['GET'])
@role_required('mentor')
def get_assigned_students():
    mentor_id = g.current_user.id
    assignments = MentorAssignment.query.filter_by(mentor_id=mentor_id).all()
    
    student_map = {}
    for a in assignments:
        project = a.project
        student = project.student if project else None
        if not student:
            continue

        if student.id not in student_map:
            student_map[student.id] = {
                'id': student.id,
                'name': student.name,
                'email': student.email,
                'department': student.department,
                'avatar_url': student.avatar_url,
                'projects': [],
                'high_risk_count': 0
            }

        p_info = {
            'id': project.id,
            'title': project.title,
            'status': project.status,
            'progress': project.progress,
            'risk_level': project.risk_level,
            'deadline': project.deadline.isoformat() if project.deadline else None
        }
        student_map[student.id]['projects'].append(p_info)
        if project.risk_level == 'HIGH':
            student_map[student.id]['high_risk_count'] += 1

    return jsonify({'students': list(student_map.values())}), 200


@mentor_bp.route('/projects', methods=['GET'])
@role_required('mentor')
def get_assigned_projects():
    mentor_id = g.current_user.id
    risk_filter = request.args.get('risk_level')
    status_filter = request.args.get('status')

    assignments = MentorAssignment.query.filter_by(mentor_id=mentor_id).all()
    project_ids = [a.project_id for a in assignments]

    query = Project.query.filter(Project.id.in_(project_ids))
    if risk_filter:
        query = query.filter(Project.risk_level == risk_filter)
    if status_filter:
        query = query.filter(Project.status == status_filter)

    projects = query.order_by(Project.created_at.desc()).all()
    return jsonify({'projects': [p.to_dict(include_milestones=True) for p in projects]}), 200


@mentor_bp.route('/feedback', methods=['POST'])
@role_required('mentor')
def post_feedback():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'A JSON object is required'}), 400
    project_id = data.get('project_id')
    milestone_id = data.get('milestone_id')
    comment = data.get('comment')
    rating = data.get('rating')

    project_id = _positive_id(project_id)
    if project_id is None or not isinstance(comment, str) or not comment.strip():
        return jsonify({'error': 'project_id and comment are required'}), 400
    if len(comment) > 10000:
        return jsonify({'error': 'comment cannot exceed 10000 characters'}), 400
    if milestone_id is not None:
        milestone_id = _positive_id(milestone_id)
        if milestone_id is None:
            return jsonify({'error': 'milestone_id must be a positive integer'}), 400
    if rating is not None and (
        isinstance(rating, bool)
        or not isinstance(rating, int)
        or not 1 <= rating <= 5
    ):
        return jsonify({'error': 'rating must be an integer from 1 to 5'}), 400

    project = Project.query.get_or_404(project_id)
    assignment = project.mentor_assignment
    if assignment is None or assignment.mentor_id != g.current_user.id:
        return jsonify({'error': 'You are not assigned to this project'}), 403
    if milestone_id is not None:
        milestone = db.session.get(Milestone, milestone_id)
        if not milestone or milestone.project_id != project.id:
            return jsonify({'error': 'Milestone does not belong to this project'}), 400

    student_id = project.student_id

    feedback = Feedback(
        project_id=project.id,
        milestone_id=milestone_id,
        mentor_id=g.current_user.id,
        student_id=student_id,
        comment=comment.strip(),
        rating=rating
    )
    db.session.add(feedback)

    # Create notification for student
    ms_text = ""
    if milestone_id:
        ms_text = f" on milestone '{milestone.title}'"

    notif = Notification(
        user_id=student_id,
        project_id=project.id,
        title=f"Mentor Feedback: {project.title}",
        message=f"{g.current_user.name} posted feedback{ms_text}: \"{comment[:80]}{'...' if len(comment) > 80 else ''}\"",
        type='feedback'
    )
    db.session.add(notif)

    # Activity log
    log = ActivityLog(
        user_id=g.current_user.id,
        project_id=project.id,
        action='Provided Feedback',
        details=f"Mentor {g.current_user.name} reviewed project '{project.title}'."
    )
    db.session.add(log)
    db.session.commit()

    return jsonify({'message': 'Feedback submitted successfully', 'feedback': feedback.to_dict()}), 201


@mentor_bp.route('/assign', methods=['POST'])
@jwt_required
def assign_mentor_to_project():
    if g.current_user.role != 'student':
        return jsonify({'error': 'Only the project owner can assign a mentor'}), 403
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'A JSON object is required'}), 400
    project_id = _positive_id(data.get('project_id'))
    mentor_id = _positive_id(data.get('mentor_id'))

    if project_id is None or mentor_id is None:
        return jsonify({'error': 'project_id and mentor_id are required'}), 400

    project = Project.query.get_or_404(project_id)
    if project.student_id != g.current_user.id:
        return jsonify({'error': 'Only the project owner can assign a mentor'}), 403
    mentor = User.query.filter_by(id=mentor_id, role='mentor').first_or_404()

    assignment = MentorAssignment.query.filter_by(project_id=project.id).first()
    if assignment:
        if assignment.mentor_id == mentor.id:
            return jsonify({'message': f'Mentor {mentor.name} is already assigned', 'assignment': assignment.to_dict()}), 200
        assignment.mentor_id = mentor.id
    else:
        assignment = MentorAssignment(
            project_id=project.id,
            mentor_id=mentor.id,
            student_id=project.student_id,
            status='active'
        )
        db.session.add(assignment)

    # Notify the new mentor.
    db.session.add(Notification(
        user_id=mentor.id,
        project_id=project.id,
        title=f"New Project Assigned: {project.title}",
        message=f"You have been assigned as mentor for '{project.title}' (Student: {project.student.name}).",
        type='system'
    ))
    db.session.commit()

    return jsonify({'message': f'Mentor {mentor.name} successfully assigned', 'assignment': assignment.to_dict()}), 200
