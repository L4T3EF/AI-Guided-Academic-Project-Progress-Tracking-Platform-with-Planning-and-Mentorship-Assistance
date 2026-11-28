import os
import sys
import time
from playwright.sync_api import sync_playwright

def capture_all():
    assets_dir = r"c:\Users\HP\OneDrive\Documents\AI-Academic-Project-Tracker\report_assets"
    os.makedirs(assets_dir, exist_ok=True)
    print("Capturing live high-resolution screenshots of the running platform...")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1280, "height": 800})
        page = context.new_page()

        # 1. Login Screen
        print("1. Capturing Login Page...")
        page.goto("http://localhost:5173/login")
        page.wait_for_selector("text=Sign in to AI-Track", timeout=10000)
        time.sleep(1)
        page.screenshot(path=os.path.join(assets_dir, "fig_login.png"))

        # 2. Login as Demo Student
        print("2. Logging in as Student...")
        page.fill('input[type="email"]', 'student@university.edu')
        page.fill('input[type="password"]', 'password123')
        page.click('button[type="submit"]')
        page.wait_for_url("**/dashboard", timeout=10000)
        time.sleep(2.5) # Allow Recharts animations to complete
        page.screenshot(path=os.path.join(assets_dir, "fig_student_dashboard.png"))
        print("   ✓ Saved fig_student_dashboard.png")

        # 3. Milestones Page
        print("3. Capturing Milestones Management Page...")
        page.goto("http://localhost:5173/milestones")
        page.wait_for_selector("text=Milestone Management", timeout=10000)
        time.sleep(2)
        page.screenshot(path=os.path.join(assets_dir, "fig_milestones.png"))
        print("   ✓ Saved fig_milestones.png")

        # 4. Project Detail View
        print("4. Capturing Project Detail View...")
        page.goto("http://localhost:5173/projects/1")
        page.wait_for_selector("text=Autonomous Drone Navigation", timeout=10000)
        time.sleep(2)
        page.screenshot(path=os.path.join(assets_dir, "fig_project_detail.png"))
        print("   ✓ Saved fig_project_detail.png")

        # 5. AI Mentor Hub
        print("5. Capturing AI Mentor Hub...")
        page.goto("http://localhost:5173/ai-mentor?mode=diagnosis")
        page.wait_for_selector("text=AI Academic Project Mentor", timeout=10000)
        time.sleep(2)
        page.screenshot(path=os.path.join(assets_dir, "fig_ai_mentor.png"))
        print("   ✓ Saved fig_ai_mentor.png")

        # 6. Mentor Portal in clean context
        print("6. Logging in as Faculty Mentor in new context...")
        context2 = browser.new_context(viewport={"width": 1280, "height": 800})
        page2 = context2.new_page()
        page2.goto("http://localhost:5173/login")
        page2.fill('input[type="email"]', 'mentor@university.edu')
        page2.fill('input[type="password"]', 'password123')
        page2.click('button[type="submit"]')
        page2.wait_for_url("**/mentor-dashboard", timeout=10000)
        time.sleep(2.5)
        page2.screenshot(path=os.path.join(assets_dir, "fig_mentor_dashboard.png"))
        print("   ✓ Saved fig_mentor_dashboard.png")

        browser.close()
        print("\n>> All 6 authentic project screenshots captured successfully in report_assets!")

if __name__ == "__main__":
    capture_all()
