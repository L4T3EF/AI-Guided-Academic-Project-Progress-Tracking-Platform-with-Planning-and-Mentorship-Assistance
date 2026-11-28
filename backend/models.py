from datetime import datetime, timezone, date
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

def utc_now():
    return datetime.now(timezone.utc)

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='student')  # 'student' | 'mentor'
    department = db.Column(db.String(120), nullable=True)
    avatar_url = db.Column(db.String(255), nullable=True)
    bio = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now)

    # Relationships
    projects = db.relationship('Project', backref='student', lazy='select', cascade='all, delete-orphan')
    assigned_mentorships = db.relationship('MentorAssignment', foreign_keys='MentorAssignment.mentor_id', backref='mentor', lazy='select')
    feedbacks_given = db.relationship('Feedback', foreign_keys='Feedback.mentor_id', backref='mentor', lazy='select')
    notifications = db.relationship('Notification', backref='user', lazy='select', cascade='all, delete-orphan')
    activity_logs = db.relationship('ActivityLog', backref='user', lazy='select', cascade='all, delete-orphan')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'department': self.department,
            'avatar_url': self.avatar_url,
            'bio': self.bio,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Project(db.Model):
    __tablename__ = 'projects'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    domain = db.Column(db.String(100), nullable=True)  # e.g. AI/ML, Web, Cloud, IoT, Cybersecurity
    start_date = db.Column(db.Date, nullable=False)
    deadline = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(50), default='Not Started')  # Not Started, In Progress, Completed, Delayed
    progress = db.Column(db.Float, default=0.0)  # 0.0 to 100.0
    risk_level = db.Column(db.String(20), default='LOW')  # LOW, MEDIUM, HIGH
    risk_reasons = db.Column(db.Text, nullable=True)  # JSON-encoded array or structured details
    student_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    created_at = db.Column(db.DateTime, default=utc_now)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now)

    # Relationships
    milestones = db.relationship('Milestone', backref='project', lazy='select', cascade='all, delete-orphan', order_by='Milestone.order_index')
    mentor_assignment = db.relationship('MentorAssignment', backref='project', uselist=False, cascade='all, delete-orphan')
    feedbacks = db.relationship('Feedback', backref='project', lazy='select', cascade='all, delete-orphan', order_by='Feedback.created_at.desc()')
    activity_logs = db.relationship('ActivityLog', backref='project', lazy='select', cascade='all, delete-orphan', order_by='ActivityLog.created_at.desc()')

    def to_dict(self, include_milestones=False, include_mentor=True):
        data = {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'domain': self.domain,
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'deadline': self.deadline.isoformat() if self.deadline else None,
            'status': self.status,
            'progress': round(self.progress, 1),
            'risk_level': self.risk_level,
            'risk_reasons': self.risk_reasons,
            'student_id': self.student_id,
            'student_name': self.student.name if self.student else None,
            'student_email': self.student.email if self.student else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'milestone_count': len(self.milestones) if self.milestones else 0,
            'completed_milestones': sum(1 for m in self.milestones if m.status == 'Completed') if self.milestones else 0
        }
        
        if include_mentor and self.mentor_assignment and self.mentor_assignment.mentor:
            data['mentor'] = {
                'id': self.mentor_assignment.mentor.id,
                'name': self.mentor_assignment.mentor.name,
                'email': self.mentor_assignment.mentor.email,
                'department': self.mentor_assignment.mentor.department
            }
        else:
            data['mentor'] = None

        if include_milestones:
            data['milestones'] = [m.to_dict() for m in self.milestones]
            data['feedbacks'] = [f.to_dict() for f in self.feedbacks]

        return data


class Milestone(db.Model):
    __tablename__ = 'milestones'

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id', ondelete='CASCADE'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    deadline = db.Column(db.Date, nullable=False)
    priority = db.Column(db.String(20), default='Medium')  # Low, Medium, High, Urgent
    weight = db.Column(db.Float, default=1.0)
    completion_percentage = db.Column(db.Float, default=0.0)  # 0.0 to 100.0
    status = db.Column(db.String(50), default='Not Started')  # Not Started, In Progress, Completed, Delayed
    order_index = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=utc_now)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now)

    feedbacks = db.relationship('Feedback', backref='milestone', lazy='select')

    def to_dict(self):
        return {
            'id': self.id,
            'project_id': self.project_id,
            'title': self.title,
            'description': self.description,
            'deadline': self.deadline.isoformat() if self.deadline else None,
            'priority': self.priority,
            'weight': self.weight,
            'completion_percentage': round(self.completion_percentage, 1),
            'status': self.status,
            'order_index': self.order_index,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class MentorAssignment(db.Model):
    __tablename__ = 'mentor_assignments'

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id', ondelete='CASCADE'), nullable=False, unique=True)
    mentor_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    status = db.Column(db.String(20), default='active')  # assigned, active, completed
    assigned_at = db.Column(db.DateTime, default=utc_now)

    def to_dict(self):
        return {
            'id': self.id,
            'project_id': self.project_id,
            'mentor_id': self.mentor_id,
            'student_id': self.student_id,
            'status': self.status,
            'assigned_at': self.assigned_at.isoformat() if self.assigned_at else None
        }


class Feedback(db.Model):
    __tablename__ = 'feedback'

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id', ondelete='CASCADE'), nullable=False)
    milestone_id = db.Column(db.Integer, db.ForeignKey('milestones.id', ondelete='SET NULL'), nullable=True)
    mentor_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    comment = db.Column(db.Text, nullable=False)
    rating = db.Column(db.Integer, nullable=True)  # Optional rating 1-5
    created_at = db.Column(db.DateTime, default=utc_now)

    def to_dict(self):
        return {
            'id': self.id,
            'project_id': self.project_id,
            'milestone_id': self.milestone_id,
            'mentor_id': self.mentor_id,
            'mentor_name': self.mentor.name if self.mentor else 'Mentor',
            'student_id': self.student_id,
            'comment': self.comment,
            'rating': self.rating,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Notification(db.Model):
    __tablename__ = 'notifications'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id', ondelete='CASCADE'), nullable=True)
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    type = db.Column(db.String(50), default='system')  # deadline, overdue, risk, feedback, system
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=utc_now)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'project_id': self.project_id,
            'title': self.title,
            'message': self.message,
            'type': self.type,
            'is_read': self.is_read,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class ActivityLog(db.Model):
    __tablename__ = 'activity_logs'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id', ondelete='CASCADE'), nullable=True)
    action = db.Column(db.String(100), nullable=False)
    details = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'user_name': self.user.name if self.user else None,
            'project_id': self.project_id,
            'action': self.action,
            'details': self.details,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
