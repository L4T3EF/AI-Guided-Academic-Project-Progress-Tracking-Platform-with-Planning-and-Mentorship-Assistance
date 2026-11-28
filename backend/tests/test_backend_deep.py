import pytest
from datetime import date, timedelta
from backend.app import create_app
from backend.models import db, User, Project, Milestone, MentorAssignment, Feedback, Notification, ActivityLog
from backend.seed_data import seed_database
from backend.services.risk_engine import calculate_project_progress, evaluate_project_risk, recalculate_project_health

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


@pytest.fixture(scope="module")
def app_client():
    app = create_app(TestConfig)
    with app.app_context():
        seed_database(app, reset=True)
        with app.test_client() as client:
            yield client


def test_auth_full_lifecycle(app_client):
    # 1. Register a new student
    reg_student = app_client.post("/api/auth/register", json={
        "name": "David Miller",
        "email": "david.miller@university.edu",
        "password": "securepassword123",
        "role": "student",
        "department": "Robotics Engineering"
    })
    assert reg_student.status_code == 201
    student_token = reg_student.get_json()["token"]
    assert student_token is not None

    # 2. Duplicate registration fails
    dup_reg = app_client.post("/api/auth/register", json={
        "name": "David Duplicate",
        "email": "david.miller@university.edu",
        "password": "anotherpassword",
        "role": "student"
    })
    assert dup_reg.status_code == 400
    assert "already exists" in dup_reg.get_json()["error"]

    # 3. Register a new mentor
    reg_mentor = app_client.post("/api/auth/register", json={
        "name": "Dr. Angela Merkel",
        "email": "angela.mentor@university.edu",
        "password": "mentorpassword123",
        "role": "mentor",
        "department": "Autonomous Systems"
    })
    assert reg_mentor.status_code == 201

    # 4. Login with correct password
    login_res = app_client.post("/api/auth/login", json={
        "email": "david.miller@university.edu",
        "password": "securepassword123"
    })
    assert login_res.status_code == 200
    assert login_res.get_json()["user"]["role"] == "student"

    # 5. Login with invalid password
    bad_login = app_client.post("/api/auth/login", json={
        "email": "david.miller@university.edu",
        "password": "wrongpassword"
    })
    assert bad_login.status_code == 401

    # 6. Profile update
    headers = {"Authorization": f"Bearer {student_token}"}
    prof_update = app_client.put("/api/auth/profile", headers=headers, json={
        "name": "David M. Miller",
        "department": "Robotics & Automation",
        "bio": "Researching quadruped balance algorithms."
    })
    assert prof_update.status_code == 200
    assert prof_update.get_json()["user"]["name"] == "David M. Miller"

    # 7. Password change
    pw_change = app_client.put("/api/auth/change-password", headers=headers, json={
        "old_password": "securepassword123",
        "new_password": "newsecurepassword456"
    })
    assert pw_change.status_code == 200

    # 8. Verify old password no longer works
    old_pw_login = app_client.post("/api/auth/login", json={
        "email": "david.miller@university.edu",
        "password": "securepassword123"
    })
    assert old_pw_login.status_code == 401

    # 9. Verify new password works
    new_pw_login = app_client.post("/api/auth/login", json={
        "email": "david.miller@university.edu",
        "password": "newsecurepassword456"
    })
    assert new_pw_login.status_code == 200

    # 10. List mentors endpoint
    mentors_res = app_client.get("/api/auth/mentors", headers=headers)
    assert mentors_res.status_code == 200
    mentors = mentors_res.get_json()["mentors"]
    assert len(mentors) >= 2


def test_project_crud_and_validations(app_client):
    # Log in as David Miller
    login_res = app_client.post("/api/auth/login", json={
        "email": "david.miller@university.edu",
        "password": "newsecurepassword456"
    })
    token = login_res.get_json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Invalid date validation (deadline < start_date)
    bad_date_res = app_client.post("/api/projects", headers=headers, json={
        "title": "Invalid Date Project",
        "start_date": "2026-10-01",
        "deadline": "2026-05-01"
    })
    assert bad_date_res.status_code == 400
    assert "earlier than start date" in bad_date_res.get_json()["error"]

    # 2. Valid project creation
    create_res = app_client.post("/api/projects", headers=headers, json={
        "title": "Quadruped Robot Dynamic Locomotion",
        "description": "Reinforcement learning for quadruped robot traversal over rough terrain.",
        "domain": "Robotics & RL",
        "start_date": date.today().isoformat(),
        "deadline": (date.today() + timedelta(days=180)).isoformat()
    })
    assert create_res.status_code == 201
    project_id = create_res.get_json()["project"]["id"]

    # 3. Get project details
    detail_res = app_client.get(f"/api/projects/{project_id}", headers=headers)
    assert detail_res.status_code == 200
    p_data = detail_res.get_json()["project"]
    assert p_data["title"] == "Quadruped Robot Dynamic Locomotion"
    assert p_data["progress"] == 0.0
    assert p_data["risk_level"] == "LOW"

    # 4. Update project
    update_res = app_client.put(f"/api/projects/{project_id}", headers=headers, json={
        "title": "Quadruped Robot Dynamic Locomotion (Updated)",
        "domain": "Advanced Robotics"
    })
    assert update_res.status_code == 200
    assert update_res.get_json()["project"]["title"] == "Quadruped Robot Dynamic Locomotion (Updated)"

    # 5. Dashboard stats for this user
    stats_res = app_client.get("/api/projects/dashboard-stats", headers=headers)
    assert stats_res.status_code == 200
    stats = stats_res.get_json()
    assert stats["total_projects"] == 1
    assert stats["active_projects"] == 1


def test_milestone_weighted_progress_and_completion(app_client):
    # Log in as David Miller
    login_res = app_client.post("/api/auth/login", json={
        "email": "david.miller@university.edu",
        "password": "newsecurepassword456"
    })
    token = login_res.get_json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Fetch user's project
    projects_res = app_client.get("/api/projects", headers=headers)
    project_id = projects_res.get_json()["projects"][0]["id"]

    # 1. Add Milestone 1: Weight 2.0, Completion 50%
    m1_res = app_client.post("/api/milestones", headers=headers, json={
        "project_id": project_id,
        "title": "Kinematics & Dynamics Derivation",
        "deadline": (date.today() + timedelta(days=60)).isoformat(),
        "priority": "High",
        "weight": 2.0,
        "completion_percentage": 50.0
    })
    assert m1_res.status_code == 201
    m1_id = m1_res.get_json()["milestone"]["id"]
    # Total progress: (2.0 * 50) / 2.0 = 50.0%
    assert m1_res.get_json()["project_progress"] == 50.0

    # 2. Add Milestone 2: Weight 3.0, Completion 0%
    # Overall progress: (2.0*50 + 3.0*0) / (2.0 + 3.0) = 100 / 5.0 = 20.0%
    m2_res = app_client.post("/api/milestones", headers=headers, json={
        "project_id": project_id,
        "title": "MuJoCo Simulation Environment",
        "deadline": (date.today() + timedelta(days=90)).isoformat(),
        "priority": "Urgent",
        "weight": 3.0,
        "completion_percentage": 0.0
    })
    assert m2_res.status_code == 201
    m2_id = m2_res.get_json()["milestone"]["id"]
    assert m2_res.get_json()["project_progress"] == 20.0

    # 3. Patch Milestone 2 Progress to 100%
    # Overall progress: (2.0*50 + 3.0*100) / 5.0 = 400 / 5.0 = 80.0%
    patch_res = app_client.patch(f"/api/milestones/{m2_id}/progress", headers=headers, json={
        "completion_percentage": 100.0
    })
    assert patch_res.status_code == 200
    assert patch_res.get_json()["project_progress"] == 80.0
    assert patch_res.get_json()["milestone"]["status"] == "Completed"

    # 4. Patch Milestone 1 to 100% -> Project should become 100% and Completed!
    patch1_res = app_client.patch(f"/api/milestones/{m1_id}/progress", headers=headers, json={
        "completion_percentage": 100.0
    })
    assert patch1_res.status_code == 200
    assert patch1_res.get_json()["project_progress"] == 100.0
    assert patch1_res.get_json()["project_status"] == "Completed"
    assert patch1_res.get_json()["project_risk"] == "LOW"

    # 5. Delete milestone
    del_res = app_client.delete(f"/api/milestones/{m2_id}", headers=headers)
    assert del_res.status_code == 200
    # Remaining: m1 (weight 2.0, 100%) -> project progress remains 100.0%
    assert del_res.get_json()["project_progress"] == 100.0


def test_batch_milestone_import(app_client):
    login_res = app_client.post("/api/auth/login", json={
        "email": "david.miller@university.edu",
        "password": "newsecurepassword456"
    })
    token = login_res.get_json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    projects_res = app_client.get("/api/projects", headers=headers)
    project_id = projects_res.get_json()["projects"][0]["id"]

    batch_res = app_client.post("/api/milestones/batch", headers=headers, json={
        "project_id": project_id,
        "milestones": [
            {
                "title": "Batch Deliverable 1",
                "description": "First imported task",
                "deadline": (date.today() + timedelta(days=90)).isoformat(),
                "priority": "Medium",
                "weight": 1.0,
                "completion_percentage": 0.0
            },
            {
                "title": "Batch Deliverable 2",
                "description": "Second imported task",
                "deadline": (date.today() + timedelta(days=120)).isoformat(),
                "priority": "High",
                "weight": 2.0,
                "completion_percentage": 0.0
            }
        ]
    })
    assert batch_res.status_code == 201
    assert len(batch_res.get_json()["milestones"]) == 2


def test_risk_detection_algorithm_direct():
    """Directly test the mathematical risk engine with edge cases."""
    today = date.today()

    # Create dummy project object
    class MockProject:
        def __init__(self, start_date, deadline, progress):
            self.start_date = start_date
            self.deadline = deadline
            self.progress = progress

    class MockMilestone:
        def __init__(self, title, deadline, priority, weight, completion):
            self.title = title
            self.deadline = deadline
            self.priority = priority
            self.weight = weight
            self.completion_percentage = completion

    # Case 1: Overdue project deadline -> HIGH RISK
    p_overdue = MockProject(today - timedelta(days=60), today - timedelta(days=5), 40.0)
    m_overdue = [MockMilestone("M1", today - timedelta(days=10), "High", 1.0, 50.0)]
    risk1 = evaluate_project_risk(p_overdue, m_overdue, today)
    assert risk1["risk_level"] == "HIGH"
    assert any("passed" in r for r in risk1["reasons"])

    # Case 2: Project deadline in 5 days, progress 20% -> HIGH RISK
    p_imminent = MockProject(today - timedelta(days=50), today + timedelta(days=5), 20.0)
    m_imminent = [MockMilestone("M2", today + timedelta(days=5), "Urgent", 2.0, 20.0)]
    risk2 = evaluate_project_risk(p_imminent, m_imminent, today)
    assert risk2["risk_level"] == "HIGH"

    # Case 3: Project on track, progress ahead of linear schedule -> LOW RISK
    p_healthy = MockProject(today - timedelta(days=20), today + timedelta(days=80), 35.0)
    m_healthy = [MockMilestone("M3", today + timedelta(days=20), "Medium", 1.0, 70.0)]
    risk3 = evaluate_project_risk(p_healthy, m_healthy, today)
    assert risk3["risk_level"] == "LOW"

    # Case 4: 100% complete project -> LOW RISK
    p_done = MockProject(today - timedelta(days=50), today - timedelta(days=5), 100.0)
    risk4 = evaluate_project_risk(p_done, [], today)
    assert risk4["risk_level"] == "LOW"
    assert risk4["overdue_count"] == 0


def test_mentor_supervision_and_assignment(app_client):
    # 1. Mentor login
    mentor_login = app_client.post("/api/auth/login", json={
        "email": "mentor@university.edu",
        "password": "password123"
    })
    m_token = mentor_login.get_json()["token"]
    m_headers = {"Authorization": f"Bearer {m_token}"}

    # 2. Assign mentor to David Miller's project
    # First get student's project id
    s_login = app_client.post("/api/auth/login", json={
        "email": "david.miller@university.edu",
        "password": "newsecurepassword456"
    })
    s_token = s_login.get_json()["token"]
    s_headers = {"Authorization": f"Bearer {s_token}"}
    p_id = app_client.get("/api/projects", headers=s_headers).get_json()["projects"][0]["id"]

    assign_res = app_client.post("/api/mentor/assign", headers=s_headers, json={
        "project_id": p_id,
        "mentor_id": mentor_login.get_json()["user"]["id"]
    })
    assert assign_res.status_code == 200

    # 3. Post formal feedback
    fb_res = app_client.post("/api/mentor/feedback", headers=m_headers, json={
        "project_id": p_id,
        "comment": "Impressive dynamic simulation in MuJoCo. Ready for hardware in the loop.",
        "rating": 5
    })
    assert fb_res.status_code == 201
    assert fb_res.get_json()["feedback"]["rating"] == 5

    # 4. Student checks notifications
    notifs_res = app_client.get("/api/notifications", headers=s_headers)
    assert notifs_res.status_code == 200
    notifs = notifs_res.get_json()["notifications"]
    fb_notifs = [n for n in notifs if n["type"] == "feedback"]
    assert len(fb_notifs) >= 1
    assert "Impressive dynamic simulation" in fb_notifs[0]["message"]


def test_notifications_and_alert_scanner(app_client):
    s_login = app_client.post("/api/auth/login", json={
        "email": "david.miller@university.edu",
        "password": "newsecurepassword456"
    })
    s_token = s_login.get_json()["token"]
    s_headers = {"Authorization": f"Bearer {s_token}"}

    # Check alert scan
    scan_res = app_client.post("/api/notifications/check-alerts", headers=s_headers)
    assert scan_res.status_code == 200

    # Read unread count
    unread_res = app_client.get("/api/notifications/unread-count", headers=s_headers)
    assert unread_res.status_code == 200

    # Mark all read
    read_all = app_client.put("/api/notifications/read-all", headers=s_headers)
    assert read_all.status_code == 200
    assert read_all.get_json()["message"] == "All notifications marked as read"


def test_ai_endpoints_validation_and_status(app_client):
    s_login = app_client.post("/api/auth/login", json={
        "email": "student@university.edu",
        "password": "password123"
    })
    token = s_login.get_json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Status check
    status_res = app_client.get("/api/ai/status", headers=headers)
    assert status_res.status_code == 200
    assert "model" in status_res.get_json()

    # 2. Missing project_id validation in analyze-progress
    no_proj = app_client.post("/api/ai/analyze-progress", headers=headers, json={})
    assert no_proj.status_code == 400

    # 3. Missing title validation in recommend-milestones
    no_title = app_client.post("/api/ai/recommend-milestones", headers=headers, json={})
    assert no_title.status_code == 400

    # 4. Missing message validation in chat
    no_msg = app_client.post("/api/ai/chat", headers=headers, json={})
    assert no_msg.status_code == 400

    # 5. Missing project_id validation in weekly-report
    no_rep = app_client.post("/api/ai/weekly-report", headers=headers, json={})
    assert no_rep.status_code == 400
