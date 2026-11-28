import json
import urllib.request
import urllib.error

BASE_URL = "http://127.0.0.1:5000/api"

def make_request(method, endpoint, data=None, token=None):
    url = f"{BASE_URL}{endpoint}"
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
        
    req_data = json.dumps(data).encode("utf-8") if data else None
    req = urllib.request.Request(url, data=req_data, headers=headers, method=method)
    
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            res_body = response.read().decode("utf-8")
            return response.status, json.loads(res_body) if res_body else {}
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8")
        try:
            return e.code, json.loads(err_body)
        except Exception:
            return e.code, {"raw_error": err_body}

def run_e2e_tests():
    print("=" * 60)
    print("RUNNING END-TO-END SYSTEM INTEGRATION TESTS")
    print("=" * 60)
    
    # 1. Health check
    status, res = make_request("GET", "/health")
    assert status == 200 and res.get("status") == "healthy", f"Health check failed: {res}"
    print("[1] Backend Health Check: OK")

    # 2. Student Authentication
    status, auth_res = make_request("POST", "/auth/login", {
        "email": "student@university.edu",
        "password": "password123"
    })
    token_key = "token" if "token" in auth_res else "access_token"
    assert status == 200 and token_key in auth_res, f"Student login failed: {auth_res}"
    student_token = auth_res[token_key]
    student_name = auth_res["user"]["name"]
    print(f"[2] Student Login Successful: Welcome {student_name}")

    # 3. Student Dashboard Stats
    status, stats = make_request("GET", "/projects/dashboard-stats", token=student_token)
    assert status == 200, f"Dashboard stats failed: {stats}"
    print(f"[3] Student Dashboard Stats: {stats['total_projects']} projects, {stats['overall_progress']}% overall progress")

    # 4. Projects and Milestones List
    status, proj_list = make_request("GET", "/projects", token=student_token)
    assert status == 200 and len(proj_list.get("projects", [])) > 0, "No projects returned"
    first_project = proj_list["projects"][0]
    proj_id = first_project["id"]
    print(f"[4] Retrieved Project #{proj_id}: '{first_project['title']}' (Risk: {first_project['risk_level']})")

    # 5. Milestone Progress Patch & Automatic Risk Recalculation
    status, p_detail = make_request("GET", f"/projects/{proj_id}", token=student_token)
    assert status == 200 and len(p_detail["project"]["milestones"]) > 0, "No milestones in project"
    target_ms = p_detail["project"]["milestones"][0]
    current_ms_prog = target_ms["completion_percentage"]
    new_ms_prog = 100.0 if current_ms_prog < 100 else 75.0
    
    status, patch_res = make_request("PATCH", f"/milestones/{target_ms['id']}/progress", {
        "completion_percentage": new_ms_prog
    }, token=student_token)
    assert status == 200, f"Milestone progress patch failed: {patch_res}"
    print(f"[5] Milestone #{target_ms['id']} updated to {new_ms_prog}% -> Recalculated Project Progress: {patch_res['project_progress']}%, Risk: {patch_res['project_risk']}")

    # 6. AI Mentor Status Check
    status, ai_status = make_request("GET", "/ai/status", token=student_token)
    assert status == 200, f"AI Status check failed: {ai_status}"
    print(f"[6] AI Mentor Status: Configured={ai_status.get('configured')}, Model={ai_status.get('model')}")

    # 7. Mentor Authentication
    status, mentor_auth = make_request("POST", "/auth/login", {
        "email": "mentor@university.edu",
        "password": "password123"
    })
    m_token_key = "token" if "token" in mentor_auth else "access_token"
    assert status == 200 and m_token_key in mentor_auth, f"Mentor login failed: {mentor_auth}"
    mentor_token = mentor_auth[m_token_key]
    print(f"[7] Mentor Login Successful: {mentor_auth['user']['name']} (Role: {mentor_auth['user']['role']})")

    # 8. Mentor Supervised Projects & Students
    status, m_proj = make_request("GET", "/mentor/projects", token=mentor_token)
    assert status == 200, f"Mentor projects failed: {m_proj}"
    status, m_stud = make_request("GET", "/mentor/students", token=mentor_token)
    assert status == 200, f"Mentor students failed: {m_stud}"
    print(f"[8] Mentor Supervision: {len(m_proj['projects'])} active projects across {len(m_stud['students'])} students")

    # 9. Mentor Feedback Submission (triggers student notification)
    status, fb_res = make_request("POST", "/mentor/feedback", {
        "project_id": proj_id,
        "comment": "Impressive milestone execution and code architecture. Keep up the high velocity!",
        "rating": 5
    }, token=mentor_token)
    assert status == 201, f"Feedback submission failed: {fb_res}"
    print(f"[9] Mentor Feedback submitted for Project #{proj_id}")

    # 10. Notifications and Schedule Alerts Check
    status, notifs = make_request("GET", "/notifications", token=student_token)
    assert status == 200, f"Notifications failed: {notifs}"
    unread = notifs.get("unread_count", 0)
    print(f"[10] Student Notifications: {len(notifs.get('notifications', []))} alerts received ({unread} unread)")

    # 11. Schedule Alerts Scanner
    status, scan_res = make_request("POST", "/notifications/check-alerts", token=student_token)
    assert status == 200, f"Alert scanner failed: {scan_res}"
    print(f"[11] Automated Schedule Risk & Deadline Scanner: {scan_res.get('message')}")

    print("\n" + "=" * 60)
    print("ALL 11 END-TO-END VERIFICATION CHECKS PASSED SUCCESSFULLY!")
    print("=" * 60)

if __name__ == "__main__":
    run_e2e_tests()
