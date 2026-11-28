from datetime import datetime, timezone, date, timedelta
from flask import Blueprint, request, jsonify, g
from backend.models import db, Notification, Project, Milestone
from backend.routes.auth_helpers import jwt_required
from backend.services.risk_engine import recalculate_project_health

notifications_bp = Blueprint('notifications', __name__, url_prefix='/api/notifications')

@notifications_bp.route('', methods=['GET'])
@jwt_required
def get_notifications():
    user = g.current_user
    unread_only = request.args.get('unread_only', '').lower() == 'true'

    query = Notification.query.filter_by(user_id=user.id)
    if unread_only:
        query = query.filter_by(is_read=False)

    notifs = query.order_by(Notification.created_at.desc()).limit(50).all()
    unread_count = Notification.query.filter_by(user_id=user.id, is_read=False).count()

    return jsonify({
        'notifications': [n.to_dict() for n in notifs],
        'unread_count': unread_count
    }), 200


@notifications_bp.route('/unread-count', methods=['GET'])
@jwt_required
def get_unread_count():
    user = g.current_user
    count = Notification.query.filter_by(user_id=user.id, is_read=False).count()
    return jsonify({'unread_count': count}), 200


@notifications_bp.route('/<int:notif_id>/read', methods=['PUT'])
@jwt_required
def mark_as_read(notif_id):
    notif = Notification.query.filter_by(id=notif_id, user_id=g.current_user.id).first_or_404()
    notif.is_read = True
    db.session.commit()
    return jsonify({'message': 'Marked as read', 'notification': notif.to_dict()}), 200


@notifications_bp.route('/read-all', methods=['PUT'])
@jwt_required
def mark_all_read():
    Notification.query.filter_by(user_id=g.current_user.id, is_read=False).update({'is_read': True})
    db.session.commit()
    return jsonify({'message': 'All notifications marked as read'}), 200


@notifications_bp.route('/check-alerts', methods=['POST'])
@jwt_required
def check_alerts():
    """
    Scans student's projects and milestones for upcoming deadlines (<= 3 days)
    and overdue milestones, creating notifications if not already notified.
    """
    user = g.current_user
    if user.role != 'student':
        return jsonify({'error': 'Schedule scans are available to students'}), 403
    today = date.today()
    created_count = 0

    projects = Project.query.filter_by(student_id=user.id).all()
    for p in projects:
        recalculate_project_health(p.id)
        for m in p.milestones:
            if m.completion_percentage >= 100.0:
                continue

            m_deadline = m.deadline
            if isinstance(m_deadline, datetime):
                m_deadline = m_deadline.date()

            days_diff = (m_deadline - today).days

            # 1. Upcoming deadline alert (within 3 days)
            if 0 <= days_diff <= 3:
                exists = Notification.query.filter(
                    Notification.user_id == user.id,
                    Notification.project_id == p.id,
                    Notification.title == f"Upcoming Deadline: {m.title}",
                    Notification.type == 'deadline',
                    Notification.created_at >= (datetime.now(timezone.utc) - timedelta(days=1))
                ).first()

                if not exists:
                    n = Notification(
                        user_id=user.id,
                        project_id=p.id,
                        title=f"Upcoming Deadline: {m.title}",
                        message=f"Milestone '{m.title}' in '{p.title}' is due in {days_diff} day(s) on {m_deadline.isoformat()}.",
                        type='deadline'
                    )
                    db.session.add(n)
                    created_count += 1

            # 2. Overdue alert
            elif days_diff < 0:
                exists = Notification.query.filter(
                    Notification.user_id == user.id,
                    Notification.project_id == p.id,
                    Notification.title == f"Overdue: {m.title}",
                    Notification.type == 'overdue',
                    Notification.created_at >= (datetime.now(timezone.utc) - timedelta(days=2))
                ).first()

                if not exists:
                    n = Notification(
                        user_id=user.id,
                        project_id=p.id,
                        title=f"Overdue: {m.title}",
                        message=f"Milestone '{m.title}' is {abs(days_diff)} days overdue! Update progress or adjust deadline.",
                        type='overdue'
                    )
                    db.session.add(n)
                    created_count += 1

    db.session.commit()
    return jsonify({'message': f'Alerts checked, {created_count} new notifications created'}), 200
