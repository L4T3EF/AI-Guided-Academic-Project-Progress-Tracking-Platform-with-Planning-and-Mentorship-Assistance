from datetime import datetime, date
from flask import Blueprint, request, jsonify, g
from backend.models import db, Project, Milestone, MentorAssignment, ActivityLog, Notification, User
from backend.routes.auth_helpers import can_access_project, jwt_required
from backend.services.risk_engine import recalculate_project_health

projects_bp = Blueprint('projects', __name__, url_prefix='/api/projects')

@projects_bp.route('', methods=['GET'])
@jwt_required
def get_projects():
    user = g.current_user
    status = request.args.get('status')
    risk_level = request.args.get('risk_level')
    search = request.args.get('search', '').strip().lower()

    if user.role == 'student':
        query = Project.query.filter_by(student_id=user.id)
    else:
        # Mentor: projects where assigned
        query = Project.query.join(MentorAssignment, MentorAssignment.project_id == Project.id).filter(
            MentorAssignment.mentor_id == user.id
        )

    if status:
        query = query.filter(Project.status == status)
    if risk_level:
        query = query.filter(Project.risk_level == risk_level)
    if search:
        query = query.filter(Project.title.ilike(f'%{search}%') | Project.description.ilike(f'%{search}%'))

    projects = query.order_by(Project.created_at.desc()).all()
    return jsonify({'projects': [p.to_dict(include_milestones=False) for p in projects]}), 200


@projects_bp.route('/<int:project_id>', methods=['GET'])
@jwt_required
def get_project_detail(project_id):
    project = Project.query.get_or_404(project_id)
    user = g.current_user

    if not can_access_project(user, project):
        return jsonify({'error': 'Unauthorized to view this project'}), 403

    # Ensure fresh risk and progress calculation
    recalculate_project_health(project.id, create_notifications=False)

    data = project.to_dict(include_milestones=True)
    data['activity_logs'] = [log.to_dict() for log in project.activity_logs[:15]]
    return jsonify({'project': data}), 200


@projects_bp.route('', methods=['POST'])
@jwt_required
def create_project():
    user = g.current_user
    if user.role != 'student':
        return jsonify({'error': 'Only students can create projects'}), 403
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'A JSON object is required'}), 400

    title = data.get('title', '')
    description = data.get('description', '')
    domain = data.get('domain', '')
    start_date_str = data.get('start_date')
    deadline_str = data.get('deadline')
    mentor_id = data.get('mentor_id')

    if not all(isinstance(value, str) for value in (title, description, domain)):
        return jsonify({'error': 'Title, description, and domain must be text'}), 400
    title = title.strip()
    description = description.strip()
    domain = domain.strip()
    if not title or not start_date_str or not deadline_str:
        return jsonify({'error': 'Title, start date, and deadline are required'}), 400

    try:
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
        deadline = datetime.strptime(deadline_str, '%Y-%m-%d').date()
    except (TypeError, ValueError):
        return jsonify({'error': 'Invalid date format. Use YYYY-MM-DD'}), 400

    if deadline < start_date:
        return jsonify({'error': 'Project deadline cannot be earlier than start date'}), 400

    if mentor_id in ('', None):
        mentor_id = None
    else:
        if isinstance(mentor_id, bool):
            return jsonify({'error': 'mentor_id must identify a mentor'}), 400
        try:
            parsed_mentor_id = int(mentor_id)
        except (TypeError, ValueError):
            return jsonify({'error': 'mentor_id must identify a mentor'}), 400
        if parsed_mentor_id <= 0 or str(parsed_mentor_id) != str(mentor_id).strip():
            return jsonify({'error': 'mentor_id must identify a mentor'}), 400
        mentor_id = parsed_mentor_id

    project = Project(
        title=title,
        description=description,
        domain=domain or 'General Computer Science',
        start_date=start_date,
        deadline=deadline,
        student_id=user.id,
        status='Not Started',
        progress=0.0,
        risk_level='LOW'
    )
    db.session.add(project)
    db.session.flush()

    # Assign mentor if selected
    if mentor_id:
        mentor = User.query.filter_by(id=mentor_id, role='mentor').first()
        if not mentor:
            db.session.rollback()
            return jsonify({'error': 'Selected mentor was not found'}), 400
        assignment = MentorAssignment(
            project_id=project.id,
            mentor_id=mentor.id,
            student_id=user.id,
            status='active'
        )
        db.session.add(assignment)
        db.session.add(Notification(
            user_id=mentor.id,
            project_id=project.id,
            title=f"New Project Assigned: {project.title}",
            message=f"You have been assigned as mentor for '{project.title}' (Student: {user.name}).",
            type='system'
        ))

    # Log activity
    log = ActivityLog(
        user_id=user.id,
        project_id=project.id,
        action='Created Project',
        details=f"Project '{title}' was created with target deadline {deadline_str}."
    )
    db.session.add(log)
    db.session.commit()

    recalculate_project_health(project.id)

    return jsonify({'message': 'Project created successfully', 'project': project.to_dict(include_milestones=True)}), 201


@projects_bp.route('/<int:project_id>', methods=['PUT'])
@jwt_required
def update_project(project_id):
    project = Project.query.get_or_404(project_id)
    user = g.current_user

    if user.role != 'student' or project.student_id != user.id:
        return jsonify({'error': 'Only the student project owner can update this project'}), 403

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'A JSON object is required'}), 400
    for field in ('title', 'description', 'domain'):
        if field in data and not isinstance(data[field], str):
            return jsonify({'error': f'{field} must be text'}), 400
    if 'title' in data:
        if not data['title'].strip():
            return jsonify({'error': 'Title cannot be empty'}), 400
        project.title = data['title'].strip()
    if 'description' in data:
        project.description = data['description'].strip()
    if 'domain' in data:
        project.domain = data['domain'].strip()
    if 'start_date' in data and data['start_date']:
        try:
            project.start_date = datetime.strptime(data['start_date'], '%Y-%m-%d').date()
        except (TypeError, ValueError):
            return jsonify({'error': 'Invalid start_date format'}), 400
    if 'deadline' in data and data['deadline']:
        try:
            project.deadline = datetime.strptime(data['deadline'], '%Y-%m-%d').date()
        except (TypeError, ValueError):
            return jsonify({'error': 'Invalid deadline format'}), 400

    if project.deadline < project.start_date:
        return jsonify({'error': 'Project deadline cannot be earlier than start date'}), 400

    if 'mentor_id' in data:
        mentor_id = data['mentor_id']
        existing_assignment = MentorAssignment.query.filter_by(project_id=project.id).first()
        if mentor_id not in ('', None):
            if isinstance(mentor_id, bool):
                return jsonify({'error': 'mentor_id must identify a mentor'}), 400
            try:
                parsed_mentor_id = int(mentor_id)
            except (TypeError, ValueError):
                return jsonify({'error': 'mentor_id must identify a mentor'}), 400
            if parsed_mentor_id <= 0 or str(parsed_mentor_id) != str(mentor_id).strip():
                return jsonify({'error': 'mentor_id must identify a mentor'}), 400
            mentor_id = parsed_mentor_id
            mentor = User.query.filter_by(id=mentor_id, role='mentor').first()
            if not mentor:
                return jsonify({'error': 'Selected mentor was not found'}), 400
            assignment_changed = existing_assignment is None or existing_assignment.mentor_id != mentor.id
            if existing_assignment:
                existing_assignment.mentor_id = mentor.id
            else:
                new_assignment = MentorAssignment(
                    project_id=project.id,
                    mentor_id=mentor.id,
                    student_id=project.student_id,
                    status='active'
                )
                db.session.add(new_assignment)
            if assignment_changed:
                db.session.add(Notification(
                    user_id=mentor.id,
                    project_id=project.id,
                    title=f"New Project Assigned: {project.title}",
                    message=f"You have been assigned as mentor for '{project.title}' (Student: {user.name}).",
                    type='system'
                ))
        elif existing_assignment:
            db.session.delete(existing_assignment)

    log = ActivityLog(
        user_id=user.id,
        project_id=project.id,
        action='Updated Project',
        details=f"Project details updated by {user.name}."
    )
    db.session.add(log)
    db.session.commit()

    recalculate_project_health(project.id)
    return jsonify({'message': 'Project updated successfully', 'project': project.to_dict(include_milestones=True)}), 200


@projects_bp.route('/<int:project_id>', methods=['DELETE'])
@jwt_required
def delete_project(project_id):
    project = Project.query.get_or_404(project_id)
    user = g.current_user

    if project.student_id != user.id:
        return jsonify({'error': 'Only the student project owner can delete this project'}), 403

    db.session.delete(project)
    db.session.commit()
    return jsonify({'message': 'Project deleted successfully'}), 200


@projects_bp.route('/dashboard-stats', methods=['GET'])
@jwt_required
def dashboard_stats():
    """Aggregates dashboard metrics for the student or mentor."""
    user = g.current_user
    today = date.today()

    if user.role == 'student':
        projects = Project.query.filter_by(student_id=user.id).all()
        project_ids = [p.id for p in projects]
        milestones = Milestone.query.filter(Milestone.project_id.in_(project_ids)).all() if project_ids else []
    else:
        assigned_project_ids = [
            a.project_id for a in MentorAssignment.query.filter_by(mentor_id=user.id).all()
        ]
        projects = Project.query.filter(Project.id.in_(assigned_project_ids)).all() if assigned_project_ids else []
        milestones = Milestone.query.filter(Milestone.project_id.in_(assigned_project_ids)).all() if assigned_project_ids else []

    total_projects = len(projects)
    active_projects = sum(1 for p in projects if p.status in ['In Progress', 'Not Started'])
    completed_projects = sum(1 for p in projects if p.status == 'Completed')
    delayed_projects = sum(1 for p in projects if p.status == 'Delayed')

    avg_progress = round(sum(p.progress for p in projects) / total_projects, 1) if total_projects > 0 else 0.0

    pending_milestones = sum(1 for m in milestones if m.completion_percentage < 100.0)
    completed_milestones = sum(1 for m in milestones if m.completion_percentage >= 100.0)

    # Upcoming deadlines within next 7 days
    upcoming_deadlines = []
    for m in milestones:
        m_deadline = m.deadline
        if isinstance(m_deadline, datetime):
            m_deadline = m_deadline.date()
        days_left = (m_deadline - today).days
        if 0 <= days_left <= 7 and m.completion_percentage < 100.0:
            upcoming_deadlines.append({
                'id': m.id,
                'title': m.title,
                'project_id': m.project_id,
                'project_title': m.project.title if m.project else '',
                'deadline': m_deadline.isoformat(),
                'days_left': days_left,
                'priority': m.priority,
                'completion': m.completion_percentage
            })
    upcoming_deadlines.sort(key=lambda x: x['days_left'])

    # Overdue milestones
    overdue_milestones = []
    for m in milestones:
        m_deadline = m.deadline
        if isinstance(m_deadline, datetime):
            m_deadline = m_deadline.date()
        if m_deadline < today and m.completion_percentage < 100.0:
            overdue_milestones.append({
                'id': m.id,
                'title': m.title,
                'project_id': m.project_id,
                'project_title': m.project.title if m.project else '',
                'deadline': m_deadline.isoformat(),
                'days_overdue': (today - m_deadline).days,
                'priority': m.priority,
                'completion': m.completion_percentage
            })
    overdue_milestones.sort(key=lambda x: -x['days_overdue'])

    # Risk distribution
    risk_distribution = {
        'LOW': sum(1 for p in projects if p.risk_level == 'LOW'),
        'MEDIUM': sum(1 for p in projects if p.risk_level == 'MEDIUM'),
        'HIGH': sum(1 for p in projects if p.risk_level == 'HIGH')
    }

    # Projects summary list for charts
    project_progress_chart = [
        {
            'id': p.id,
            'title': p.title[:20] + ('...' if len(p.title) > 20 else ''),
            'progress': p.progress,
            'risk_level': p.risk_level,
            'status': p.status
        }
        for p in projects
    ]

    return jsonify({
        'total_projects': total_projects,
        'active_projects': active_projects,
        'completed_projects': completed_projects,
        'delayed_projects': delayed_projects,
        'overall_progress': avg_progress,
        'pending_milestones': pending_milestones,
        'completed_milestones': completed_milestones,
        'upcoming_deadlines': upcoming_deadlines[:6],
        'overdue_milestones': overdue_milestones[:6],
        'risk_distribution': risk_distribution,
        'project_progress_chart': project_progress_chart
    }), 200
