import pytest
import json
from backend.app import create_app
from backend.models import db, User, Project, Milestone
from backend.seed_data import seed_database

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


@pytest.fixture(scope='module')
def client():
    app = create_app(TestConfig)
    with app.app_context():
        seed_database(app, reset=True)
        with app.test_client() as client:
            yield client


def test_health_check(client):
    res = client.get('/api/health')
    assert res.status_code == 200
    data = res.get_json()
    assert data['status'] == 'healthy'


def test_backend_root_shows_running_status(client):
    res = client.get('/')
    assert res.status_code == 200
    data = res.get_json()
    assert data['status'] == 'running'
    assert data['health_url'] == '/api/health'


def test_student_login(client):
    res = client.post('/api/auth/login', json={
        'email': 'student@university.edu',
        'password': 'password123'
    })
    assert res.status_code == 200
    data = res.get_json()
    assert 'token' in data
    assert data['user']['role'] == 'student'


def test_mentor_login(client):
    res = client.post('/api/auth/login', json={
        'email': 'mentor@university.edu',
        'password': 'password123'
    })
    assert res.status_code == 200
    data = res.get_json()
    assert 'token' in data
    assert data['user']['role'] == 'mentor'


def test_invalid_login(client):
    res = client.post('/api/auth/login', json={
        'email': 'student@university.edu',
        'password': 'wrongpassword'
    })
    assert res.status_code == 401


def test_get_projects_and_risk(client):
    # Log in as student
    login_res = client.post('/api/auth/login', json={
        'email': 'student@university.edu',
        'password': 'password123'
    })
    token = login_res.get_json()['token']
    headers = {'Authorization': f'Bearer {token}'}

    res = client.get('/api/projects', headers=headers)
    assert res.status_code == 200
    projects = res.get_json()['projects']
    assert len(projects) >= 3

    # Check high risk project exists
    high_risk_projects = [p for p in projects if p['risk_level'] == 'HIGH']
    assert len(high_risk_projects) >= 1
    p_high = high_risk_projects[0]
    assert 'Decentralized' in p_high['title']


def test_milestone_progress_auto_calculation(client):
    login_res = client.post('/api/auth/login', json={
        'email': 'student@university.edu',
        'password': 'password123'
    })
    token = login_res.get_json()['token']
    headers = {'Authorization': f'Bearer {token}'}

    # Create a new test project
    p_res = client.post('/api/projects', headers=headers, json={
        'title': 'Test Realtime Progress Project',
        'description': 'Testing progress calculation formulas',
        'domain': 'Software Engineering',
        'start_date': '2026-01-01',
        'deadline': '2026-12-31'
    })
    assert p_res.status_code == 201
    project_id = p_res.get_json()['project']['id']

    # Add milestone 1 (weight 2.0, completion 50%)
    m1_res = client.post('/api/milestones', headers=headers, json={
        'project_id': project_id,
        'title': 'Milestone Alpha',
        'deadline': '2026-06-01',
        'weight': 2.0,
        'completion_percentage': 50.0
    })
    assert m1_res.status_code == 201
    assert m1_res.get_json()['project_progress'] == 50.0

    # Add milestone 2 (weight 2.0, completion 100%)
    # Overall should be (2*50 + 2*100) / 4 = 75.0%
    m2_res = client.post('/api/milestones', headers=headers, json={
        'project_id': project_id,
        'title': 'Milestone Beta',
        'deadline': '2026-08-01',
        'weight': 2.0,
        'completion_percentage': 100.0
    })
    assert m2_res.status_code == 201
    assert m2_res.get_json()['project_progress'] == 75.0


def test_mentor_feedback_and_notifications(client):
    # Mentor logs in
    m_login = client.post('/api/auth/login', json={
        'email': 'mentor@university.edu',
        'password': 'password123'
    })
    m_token = m_login.get_json()['token']
    m_headers = {'Authorization': f'Bearer {m_token}'}

    # Mentor gets assigned students
    students_res = client.get('/api/mentor/students', headers=m_headers)
    assert students_res.status_code == 200
    students = students_res.get_json()['students']
    assert len(students) >= 1

    # Mentor submits feedback
    fb_res = client.post('/api/mentor/feedback', headers=m_headers, json={
        'project_id': 1,
        'comment': 'Outstanding work on hardware integration. Keep it up!',
        'rating': 5
    })
    assert fb_res.status_code == 201

    # Student logs in and checks notifications
    s_login = client.post('/api/auth/login', json={
        'email': 'student@university.edu',
        'password': 'password123'
    })
    s_token = s_login.get_json()['token']
    s_headers = {'Authorization': f'Bearer {s_token}'}

    notif_res = client.get('/api/notifications', headers=s_headers)
    assert notif_res.status_code == 200
    notifs = notif_res.get_json()['notifications']
    # Check that feedback notification exists
    feedback_notifs = [n for n in notifs if n['type'] == 'feedback']
    assert len(feedback_notifs) >= 1
