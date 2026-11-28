import os
from PIL import Image, ImageDraw, ImageFont

def generate_architecture_diagram():
    assets_dir = r"c:\Users\HP\OneDrive\Documents\AI-Academic-Project-Tracker\report_assets"
    os.makedirs(assets_dir, exist_ok=True)
    img_path = os.path.join(assets_dir, "fig_architecture.png")

    w, h = 1200, 680
    img = Image.new("RGB", (w, h), "#0F172A") # Dark slate background
    draw = ImageDraw.Draw(img)

    # Title Banner
    draw.rectangle([0, 0, w, 70], fill="#1E293B")
    draw.text((30, 22), "AI-TRACK PLATFORM: THREE-TIER SYSTEM ARCHITECTURE & INTEGRATION FLOW", fill="#FFFFFF")

    # 1. Presentation Layer (Top)
    draw.rounded_rectangle([40, 100, 1160, 240], radius=16, fill="#1E293B", outline="#3B82F6", width=2)
    draw.rectangle([60, 115, 360, 145], fill="#2563EB")
    draw.text((70, 122), "TIER 1: PRESENTATION LAYER (React 18 + Vite + Tailwind CSS)", fill="#FFFFFF")
    
    # Sub-boxes in Presentation Layer
    boxes_tier1 = [
        ("Student Dashboard", "Recharts Progress Bars & Risk Pie Charts", 60),
        ("Milestone Manager", "Interactive 0-100% Sliders & Status Evaluator", 340),
        ("AI Mentor Hub", "Gemini Diagnosis, Next Task & Weekly Reports", 620),
        ("Faculty Portal", "Supervised Candidates, Feedback & Star Ratings", 900),
    ]
    for title, desc, x in boxes_tier1:
        draw.rounded_rectangle([x, 155, x + 250, 220], radius=10, fill="#0F172A", outline="#475569", width=1)
        draw.text((x + 12, 168), title, fill="#60A5FA")
        draw.text((x + 12, 192), desc, fill="#94A3B8")

    # Down Arrows
    draw.line([300, 240, 300, 290], fill="#38BDF8", width=3)
    draw.polygon([(295, 285), (305, 285), (300, 295)], fill="#38BDF8")
    draw.text((315, 255), "REST APIs (JSON / JWT Bearer Tokens)", fill="#38BDF8")

    draw.line([900, 240, 900, 290], fill="#818CF8", width=3)
    draw.polygon([(895, 285), (905, 285), (900, 295)], fill="#818CF8")
    draw.text((720, 255), "Asynchronous Axios Interceptors", fill="#818CF8")

    # 2. Application Logic Layer (Middle)
    draw.rounded_rectangle([40, 300, 1160, 470], radius=16, fill="#1E293B", outline="#6366F1", width=2)
    draw.rectangle([60, 315, 380, 345], fill="#4F46E5")
    draw.text((70, 322), "TIER 2: APPLICATION & LOGIC TIER (Python 3.12 Flask REST API)", fill="#FFFFFF")

    boxes_tier2 = [
        ("Auth & Security", "PBKDF2 Password Hash / PyJWT Bearer Auth", 60),
        ("Weighted Progress Engine", "Sum(Weight * Completion) / Sum(Weights)", 340),
        ("Predictive Risk Engine", "Velocity Lag & Overdue Schedule Auditing", 620),
        ("Notification Scanner", "Deadline & High-Risk Alert Dispatcher", 900),
    ]
    for title, desc, x in boxes_tier2:
        draw.rounded_rectangle([x, 360, x + 250, 445], radius=10, fill="#0F172A", outline="#475569", width=1)
        draw.text((x + 12, 375), title, fill="#A5B4FC")
        draw.text((x + 12, 402), desc, fill="#94A3B8")

    # Down Arrows to Tier 3
    draw.line([300, 470, 300, 520], fill="#10B981", width=3)
    draw.polygon([(295, 515), (305, 515), (300, 525)], fill="#10B981")
    draw.text((150, 485), "SQLAlchemy 2.0 ORM", fill="#10B981")

    draw.line([900, 470, 900, 520], fill="#F59E0B", width=3)
    draw.polygon([(895, 515), (905, 515), (900, 525)], fill="#F59E0B")
    draw.text((730, 485), "Google GenAI Interactions API", fill="#F59E0B")

    # 3. Persistence & AI Services Layer (Bottom)
    # 3A. SQLite DB
    draw.rounded_rectangle([40, 530, 570, 650], radius=16, fill="#1E293B", outline="#10B981", width=2)
    draw.text((60, 545), "TIER 3A: PERSISTENCE (SQLite - tracker.db)", fill="#34D399")
    draw.text((60, 575), "• 7 Related Tables: users, projects, milestones, feedback,", fill="#CBD5E1")
    draw.text((60, 600), "  mentor_assignments, notifications, activity_logs", fill="#CBD5E1")
    draw.text((60, 625), "• Full ACID Reliability & Normalized Foreign Keys", fill="#94A3B8")

    # 3B. Google Gemini Cloud
    draw.rounded_rectangle([630, 530, 1160, 650], radius=16, fill="#1E293B", outline="#F59E0B", width=2)
    draw.text((650, 545), "TIER 3B: AI CLOUD (Google Gemini 3.5-Flash)", fill="#FBBF24")
    draw.text((650, 575), "• Real-Time SQLite Project Context Injection", fill="#CBD5E1")
    draw.text((650, 600), "• Velocity Diagnosis, Next Task & 5-Stage Roadmap", fill="#CBD5E1")
    draw.text((650, 625), "• Windows Native Truststore SSL Integration", fill="#94A3B8")

    img.save(img_path, "PNG")
    print(f"Generated clean system architecture diagram: {img_path}")

if __name__ == "__main__":
    generate_architecture_diagram()
