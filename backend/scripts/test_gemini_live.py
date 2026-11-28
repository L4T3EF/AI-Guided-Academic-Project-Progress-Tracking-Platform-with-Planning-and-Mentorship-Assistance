import json
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from backend.app import create_app
from backend.models import db, Project, Milestone
from backend.services.ai_mentor import (
    build_project_context,
    analyze_progress_and_suggest_next,
    recommend_project_milestones,
    chat_with_mentor,
    generate_weekly_report
)

def run_gemini_tests():
    print("=" * 60)
    print("TESTING GEMINI AI MENTOR WITH REAL SQLITE DATA")
    print("=" * 60)
    
    app = create_app()
    with app.app_context():
        projects = Project.query.all()
        print(f"Loaded {len(projects)} projects from SQLite tracker.db:")
        for p in projects:
            ms = Milestone.query.filter_by(project_id=p.id).all()
            print(f"  - [{p.id}] {p.title} (Progress: {p.progress}%, Risk: {p.risk_level}, Milestones: {len(ms)})")
            
        if not projects:
            print("ERROR: No projects found in SQLite database!")
            return False

        # Pick Project 1 (or the first project with milestones)
        target_project = projects[0]
        for p in projects:
            if p.milestones:
                target_project = p
                break

        project_id = target_project.id
        print(f"\nTarget Project selected: ID {project_id} - '{target_project.title}'")

        # 1. Context extraction test
        print("\n--- 1. Testing build_project_context ---")
        ctx = build_project_context(project_id)
        assert ctx is not None, "Context should not be None"
        print(f"Context extracted successfully:")
        print(f"  Title: {ctx['title']}")
        print(f"  Domain: {ctx['domain']}")
        print(f"  Current Progress: {ctx['progress']}%")
        print(f"  Current Risk Level: {ctx['risk_level']}")
        print(f"  Milestones count: {len(ctx['milestones'])}")
        print(f"  Feedbacks count: {len(ctx['feedbacks'])}")
        
        # 2. Progress Analysis (identifying delays, velocity, next tasks)
        print("\n--- 2. Testing analyze_progress_and_suggest_next with Gemini ---")
        try:
            analysis, code = analyze_progress_and_suggest_next(project_id)
            print(f"Status Code: {code}")
            print(f"Overall Assessment: {analysis.get('overall_assessment')}")
            print(f"Identified Delays: {analysis.get('identified_delays_and_bottlenecks')}")
            print(f"Suggested Next Task: {analysis.get('suggested_next_task')}")
            print(f"Planning Advice: {analysis.get('planning_advice')}")
            print(f"Mentor Talking Points: {analysis.get('mentor_talking_points')}")
            assert 'suggested_next_task' in analysis, "Analysis missing suggested_next_task"
            assert 'identified_delays_and_bottlenecks' in analysis, "Analysis missing identified_delays_and_bottlenecks"
            assert 'overall_assessment' in analysis, "Analysis missing overall_assessment"
            print(">> SUCCESS: analyze_progress_and_suggest_next returned structured, context-aware diagnosis!")
        except Exception as e:
            print(f"FAILED analyze_progress_and_suggest_next: {e}")
            raise

        # 3. Milestone Recommendation
        print("\n--- 3. Testing recommend_project_milestones with Gemini ---")
        try:
            milestones, code = recommend_project_milestones(
                target_project.title,
                target_project.description or "Academic project",
                target_project.domain or "Computer Science",
                str(target_project.start_date),
                str(target_project.deadline)
            )
            print(f"Status Code: {code}")
            print(f"Recommended {len(milestones)} milestones:")
            for m in milestones:
                print(f"  - {m.get('title')} (Priority: {m.get('priority')}, Weight: {m.get('weight')}, Offset: {m.get('suggested_day_offset')}d)")
            assert len(milestones) >= 3, "Expected at least 3 recommended milestones"
            print(">> SUCCESS: recommend_project_milestones returned valid structured milestones!")
        except Exception as e:
            print(f"FAILED recommend_project_milestones: {e}")
            raise

        # 4. Chat with AI Mentor (grounded in project context)
        print("\n--- 4. Testing chat_with_mentor with Gemini ---")
        try:
            question = "What should I focus on next to reduce my project risk?"
            chat_res, code = chat_with_mentor(project_id, question, chat_history=[])
            print(f"Status Code: {code}")
            reply = chat_res.get('reply', '')
            print(f"AI Mentor Reply (first 300 chars):\n{reply[:300]}...")
            assert len(reply) > 20, "Expected non-empty reply"
            print(">> SUCCESS: chat_with_mentor provided context-aware guidance!")
        except Exception as e:
            print(f"FAILED chat_with_mentor: {e}")
            raise

        # 5. Weekly Progress Report Generation
        print("\n--- 5. Testing generate_weekly_report with Gemini ---")
        try:
            report_res, code = generate_weekly_report(project_id)
            print(f"Status Code: {code}")
            report = report_res.get('report_markdown', '')
            print(f"Report Markdown (first 350 chars):\n{report[:350]}...")
            assert "# Academic Project Weekly Progress Report" in report or "# Weekly Project Progress Report" in report or "Progress Report" in report, "Report header missing"
            print(">> SUCCESS: generate_weekly_report generated comprehensive markdown report!")
        except Exception as e:
            print(f"FAILED generate_weekly_report: {e}")
            raise

        print("\n" + "=" * 60)
        print("ALL GEMINI AI MENTOR TESTS PASSED WITH REAL SQLITE DATA!")
        print("=" * 60)
        return True

if __name__ == '__main__':
    run_gemini_tests()
