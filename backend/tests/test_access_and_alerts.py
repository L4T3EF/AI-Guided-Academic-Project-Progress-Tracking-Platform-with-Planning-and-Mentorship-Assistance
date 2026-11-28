from datetime import date, timedelta
import json
from types import SimpleNamespace

import pytest

from backend.app import create_app
from backend.models import db, User, Project, Milestone, MentorAssignment, Notification
from backend.services import ai_mentor
from backend.services.ai_mentor import build_project_context


class TestConfig:
    TESTING = True
    SECRET_KEY = 'test-secret-key'
    JWT_SECRET_KEY = 'test-jwt-secret-key'
    JWT_ACCESS_TOKEN_EXPIRES_DAYS = 7
    SQLALCHEMY_DATABASE_URI = 'sqlite://'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    CORS_ORIGINS = []
    GEMINI_API_KEY = ''
    GEMINI_MODEL = 'gemini-3.8-flash'


@pytest.fixture
def app_client():
    app = create_app(TestConfig)
    with app.app_context():
        student = User(name='Owner Student', email='owner@example.edu', role='student')
        student.set_password('student-password')
        other_student = User(name='Other Student', email='other@example.edu', role='student')
        other_student.set_password('student-password')
        mentor = User(name='Assigned Mentor', email='mentor@example.edu', role='mentor')
        mentor.set_password('mentor-password')
        other_mentor = User(name='Other Mentor', email='other-mentor@example.edu', role='mentor')
        other_mentor.set_password('mentor-password')
        db.session.add_all([student, other_student, mentor, other_mentor])
        db.session.flush()

        project = Project(
            title='Database-backed Test Project',
            description='Uses persisted SQLite records for access and schedule checks.',
            domain='Software Engineering',
            start_date=date.today(),
            deadline=date.today() + timedelta(days=90),
            student_id=student.id
        )
        db.session.add(project)
        db.session.flush()
        db.session.add(MentorAssignment(
            project_id=project.id,
            mentor_id=mentor.id,
            student_id=student.id,
            status='active'
        ))
        db.session.add_all([
            Milestone(
                project_id=project.id,
                title='Due Soon',
                deadline=date.today() + timedelta(days=1),
                priority='Low',
                weight=1,
                completion_percentage=50,
                order_index=1
            ),
            Milestone(
                project_id=project.id,
                title='Overdue',
                deadline=date.today() - timedelta(days=1),
                priority='Low',
                weight=1,
                completion_percentage=0,
                order_index=2
            )
        ])
        db.session.commit()
        project_id = project.id

        with app.test_client() as client:
            yield app, client, {
                'student': student.id,
                'other_student': other_student.id,
                'mentor': mentor.id,
                'other_mentor': other_mentor.id,
                'project': project_id
            }


def _token(client, email, password):
    response = client.post('/api/auth/login', json={'email': email, 'password': password})
    assert response.status_code == 200
    return {'Authorization': f"Bearer {response.get_json()['token']}"}


def test_project_and_ai_context_are_limited_to_owner_and_assigned_mentor(app_client):
    _, client, ids = app_client
    owner_headers = _token(client, 'owner@example.edu', 'student-password')
    other_student_headers = _token(client, 'other@example.edu', 'student-password')
    assigned_mentor_headers = _token(client, 'mentor@example.edu', 'mentor-password')
    other_mentor_headers = _token(client, 'other-mentor@example.edu', 'mentor-password')
    project_url = f"/api/projects/{ids['project']}"

    assert client.get(project_url, headers=owner_headers).status_code == 200
    assert client.get(project_url, headers=assigned_mentor_headers).status_code == 200
    assert client.get(project_url, headers=other_student_headers).status_code == 403
    assert client.get(project_url, headers=other_mentor_headers).status_code == 403

    denied_ai = client.post(
        '/api/ai/analyze-progress',
        headers=other_student_headers,
        json={'project_id': ids['project']}
    )
    assert denied_ai.status_code == 403
    missing_key = client.post(
        '/api/ai/analyze-progress',
        headers=owner_headers,
        json={'project_id': ids['project']}
    )
    assert missing_key.status_code == 503
    assert missing_key.get_json()['api_key_required'] is True
    assert client.get(project_url).status_code == 401


def test_ai_context_uses_persisted_project_and_milestone_data(app_client):
    app, _, ids = app_client
    with app.app_context():
        context = build_project_context(ids['project'])
        assert context['title'] == 'Database-backed Test Project'
        assert context['domain'] == 'Software Engineering'
        assert [milestone['title'] for milestone in context['milestones']] == ['Due Soon', 'Overdue']
        assert context['milestones'][1]['overdue'] is True
        assert context['milestones'][1]['days_to_deadline'] == -1


def test_ai_analysis_uses_configured_sdk_and_real_project_context(app_client, monkeypatch):
    app, client, ids = app_client
    app.config.update(
        GEMINI_API_KEY='test-api-key',
        GEMINI_MODEL='gemini-3.8-flash'
    )
    calls = {}

    class FakeModels:
        def generate_content(self, *, model, contents):
            calls['model'] = model
            calls['prompt'] = contents
            return SimpleNamespace(text=json.dumps({
                'overall_assessment': 'The project is making progress.',
                'identified_delays_and_bottlenecks': ['Overdue milestone'],
                'suggested_next_task': 'Finish the overdue milestone.',
                'planning_advice': ['Review the next deadline.'],
                'mentor_talking_points': ['Discuss the current blocker.']
            }))

    class FakeClient:
        def __init__(self, *, api_key):
            calls['api_key'] = api_key
            self.models = FakeModels()

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    monkeypatch.setattr(ai_mentor.genai, 'Client', FakeClient)
    headers = _token(client, 'owner@example.edu', 'student-password')
    response = client.post(
        '/api/ai/analyze-progress',
        headers=headers,
        json={'project_id': ids['project']}
    )

    assert response.status_code == 200
    assert response.get_json()['suggested_next_task'] == 'Finish the overdue milestone.'
    assert calls['api_key'] == 'test-api-key'
    assert calls['model'] == 'gemini-3.8-flash'
    assert 'Database-backed Test Project' in calls['prompt']
    assert 'Overdue' in calls['prompt']


def test_student_schedule_scan_persists_and_deduplicates_alerts(app_client):
    app, client, ids = app_client
    student_headers = _token(client, 'owner@example.edu', 'student-password')

    first_scan = client.post('/api/notifications/check-alerts', headers=student_headers)
    assert first_scan.status_code == 200
    assert '2 new notifications' in first_scan.get_json()['message']

    second_scan = client.post('/api/notifications/check-alerts', headers=student_headers)
    assert second_scan.status_code == 200
    assert '0 new notifications' in second_scan.get_json()['message']

    with app.app_context():
        alerts = Notification.query.filter_by(
            user_id=ids['student'],
            project_id=ids['project']
        ).all()
        assert {alert.type for alert in alerts} == {'deadline', 'overdue'}
        assert len(alerts) == 2


def test_schedule_scan_recalculates_risk_and_alerts_owner_and_mentor(app_client):
    app, client, ids = app_client
    with app.app_context():
        overdue_project = Project(
            title='Missed Project Deadline',
            start_date=date.today() - timedelta(days=100),
            deadline=date.today() - timedelta(days=1),
            student_id=ids['student'],
            progress=0
        )
        db.session.add(overdue_project)
        db.session.flush()
        db.session.add(MentorAssignment(
            project_id=overdue_project.id,
            mentor_id=ids['mentor'],
            student_id=ids['student'],
            status='active'
        ))
        db.session.commit()
        overdue_project_id = overdue_project.id

    student_headers = _token(client, 'owner@example.edu', 'student-password')
    scan = client.post('/api/notifications/check-alerts', headers=student_headers)
    assert scan.status_code == 200

    with app.app_context():
        risk = Notification.query.filter_by(
            project_id=overdue_project_id,
            type='risk'
        ).all()
        assert {notice.user_id for notice in risk} == {ids['student'], ids['mentor']}
        assert len(risk) == 2


def test_only_student_owner_can_assign_and_assigned_mentor_can_feedback(app_client):
    _, client, ids = app_client
    owner_headers = _token(client, 'owner@example.edu', 'student-password')
    other_student_headers = _token(client, 'other@example.edu', 'student-password')
    assigned_mentor_headers = _token(client, 'mentor@example.edu', 'mentor-password')
    other_mentor_headers = _token(client, 'other-mentor@example.edu', 'mentor-password')

    assign_as_mentor = client.post('/api/mentor/assign', headers=assigned_mentor_headers, json={
        'project_id': ids['project'],
        'mentor_id': ids['mentor']
    })
    assert assign_as_mentor.status_code == 403

    assign_as_other_student = client.post('/api/mentor/assign', headers=other_student_headers, json={
        'project_id': ids['project'],
        'mentor_id': ids['other_mentor']
    })
    assert assign_as_other_student.status_code == 403

    invalid_feedback = client.post('/api/mentor/feedback', headers=assigned_mentor_headers, json={
        'project_id': ids['project'],
        'milestone_id': 999999,
        'comment': 'Feedback for a nonexistent milestone',
        'rating': 5
    })
    assert invalid_feedback.status_code == 400

    unauthorized_feedback = client.post('/api/mentor/feedback', headers=other_mentor_headers, json={
        'project_id': ids['project'],
        'comment': 'Not assigned to this project',
        'rating': 5
    })
    assert unauthorized_feedback.status_code == 403

    feedback = client.post('/api/mentor/feedback', headers=assigned_mentor_headers, json={
        'project_id': ids['project'],
        'comment': 'Review the persisted milestone schedule.',
        'rating': 4
    })
    assert feedback.status_code == 201
    with app_client[0].app_context():
        alerts = Notification.query.filter_by(
            user_id=ids['student'],
            project_id=ids['project'],
            type='feedback'
        ).all()
        assert len(alerts) == 1


def test_registration_rejects_short_passwords(app_client):
    _, client, _ = app_client
    response = client.post('/api/auth/register', json={
        'name': 'New Student',
        'email': 'new-student@example.edu',
        'password': 'short12',
        'role': 'student'
    })
    assert response.status_code == 400
