from datetime import date, timedelta
import argparse
from backend.app import create_app
from backend.models import db, User, Project, Milestone, MentorAssignment, Feedback, Notification, ActivityLog
from backend.services.risk_engine import recalculate_project_health

def seed_database(app=None, reset=False):
    app = app or create_app()
    with app.app_context():
        db.create_all()
        if reset:
            print("Clearing existing database tables...")
            db.drop_all()
            db.create_all()
        elif User.query.first():
            raise RuntimeError(
                'Refusing to seed a non-empty database. Use reset=True only for a disposable database.'
            )

        today = date.today()

        print("Creating users...")
        # Mentors
        mentor1 = User(
            name="Prof. Sarah Jenkins",
            email="mentor@university.edu",
            role="mentor",
            department="Computer Science & Artificial Intelligence",
            bio="Associate Professor specializing in Computer Vision, Deep Learning, and Autonomous Robotics. 12+ years academic research experience."
        )
        mentor1.set_password("password123")

        mentor2 = User(
            name="Dr. Robert Vance",
            email="robert@university.edu",
            role="mentor",
            department="Information Systems & Cybersecurity",
            bio="Senior Lecturer in Distributed Systems, Blockchain Architecture, and Cloud Security."
        )
        mentor2.set_password("password123")

        # Students
        student1 = User(
            name="Alex Chen",
            email="student@university.edu",
            role="student",
            department="Computer Science & Engineering",
            bio="Final-year B.Tech undergraduate focusing on applied Machine Learning and Embedded Edge Systems."
        )
        student1.set_password("password123")

        student2 = User(
            name="Maya Patel",
            email="maya@university.edu",
            role="student",
            department="Data Science & Engineering",
            bio="Final-year student specializing in Natural Language Processing and Medical Health Informatics."
        )
        student2.set_password("password123")

        db.session.add_all([mentor1, mentor2, student1, student2])
        db.session.commit()

        print("Creating projects & milestones...")

        # -------------------------------------------------------------
        # PROJECT 1: Drone Navigation (LOW RISK - On Track)
        # -------------------------------------------------------------
        p1 = Project(
            title="Autonomous Drone Navigation using Computer Vision & Edge AI",
            description="Developing an autonomous indoor navigation system for quadcopters using real-time monocular SLAM and YOLOv8-nano deployed on an NVIDIA Jetson Orin Nano edge board.",
            domain="Computer Vision & Robotics",
            start_date=today - timedelta(days=45),
            deadline=today + timedelta(days=45),
            student_id=student1.id,
            status="In Progress",
            progress=0.0,
            risk_level="LOW"
        )
        db.session.add(p1)
        db.session.flush()

        # Mentor assignment
        a1 = MentorAssignment(project_id=p1.id, mentor_id=mentor1.id, student_id=student1.id)
        db.session.add(a1)

        m1_1 = Milestone(
            project_id=p1.id,
            title="Hardware Setup & Camera Calibration",
            description="Assemble quadcopter frame, configure Jetson Orin board, and calibrate wide-angle camera matrix.",
            deadline=today - timedelta(days=30),
            priority="High",
            weight=1.5,
            completion_percentage=100.0,
            status="Completed",
            order_index=1
        )
        m1_2 = Milestone(
            project_id=p1.id,
            title="Dataset Collection & Edge AI Model Training",
            description="Collect 3,000 indoor obstacle images, label bounding boxes, and train quantized YOLOv8n model.",
            deadline=today - timedelta(days=10),
            priority="Urgent",
            weight=2.5,
            completion_percentage=100.0,
            status="Completed",
            order_index=2
        )
        m1_3 = Milestone(
            project_id=p1.id,
            title="PX4 Autopilot & MAVLink Controller Integration",
            description="Implement ROS2 node bridging visual detections with PX4 autopilot velocity setpoints.",
            deadline=today + timedelta(days=15),
            priority="High",
            weight=3.0,
            completion_percentage=60.0,
            status="In Progress",
            order_index=3
        )
        m1_4 = Milestone(
            project_id=p1.id,
            title="Field Trials & Academic Paper Submission",
            description="Conduct corridor obstacle avoidance experiments, measure FPS and latency, and author final IEEE paper.",
            deadline=today + timedelta(days=45),
            priority="Medium",
            weight=2.0,
            completion_percentage=0.0,
            status="Not Started",
            order_index=4
        )
        db.session.add_all([m1_1, m1_2, m1_3, m1_4])

        # -------------------------------------------------------------
        # PROJECT 2: Academic Credential Verification (HIGH RISK - Overdue)
        # -------------------------------------------------------------
        p2 = Project(
            title="Decentralized Academic Credential Verification on Ethereum",
            description="A tamper-proof credential verification system leveraging Ethereum smart contracts, IPFS distributed storage, and cryptographic zero-knowledge proofs to verify degrees instantly.",
            domain="Blockchain & Web3",
            start_date=today - timedelta(days=50),
            deadline=today + timedelta(days=7),
            student_id=student1.id,
            status="In Progress",
            progress=0.0,
            risk_level="HIGH"
        )
        db.session.add(p2)
        db.session.flush()

        a2 = MentorAssignment(project_id=p2.id, mentor_id=mentor2.id, student_id=student1.id)
        db.session.add(a2)

        m2_1 = Milestone(
            project_id=p2.id,
            title="Solidity Smart Contract Architecture & IPFS Uploads",
            description="Write ERC-721 credential minting logic with metadata pins on IPFS Pinata gateway.",
            deadline=today - timedelta(days=25),
            priority="High",
            weight=2.0,
            completion_percentage=100.0,
            status="Completed",
            order_index=1
        )
        m2_2 = Milestone(
            project_id=p2.id,
            title="Zero-Knowledge Proof Circuit (Circom & SnarkJS)",
            description="Generate zk-SNARK proof circuits allowing employers to verify degree authenticity without exposing student grades.",
            deadline=today - timedelta(days=5),  # OVERDUE!
            priority="Urgent",
            weight=3.5,
            completion_percentage=30.0,
            status="Delayed",
            order_index=2
        )
        m2_3 = Milestone(
            project_id=p2.id,
            title="Web3 University & Employer Portal",
            description="React frontend for wallet login via MetaMask and instant QR code verification.",
            deadline=today - timedelta(days=1),  # OVERDUE!
            priority="High",
            weight=2.5,
            completion_percentage=40.0,
            status="Delayed",
            order_index=3
        )
        m2_4 = Milestone(
            project_id=p2.id,
            title="Gas Optimization & Security Audit",
            description="Slither static analysis, Hardhat unit tests covering reentrancy, and final deployment.",
            deadline=today + timedelta(days=7),
            priority="High",
            weight=2.0,
            completion_percentage=0.0,
            status="Not Started",
            order_index=4
        )
        db.session.add_all([m2_1, m2_2, m2_3, m2_4])

        # -------------------------------------------------------------
        # PROJECT 3: Smart Campus Energy Monitoring (MEDIUM RISK)
        # -------------------------------------------------------------
        p3 = Project(
            title="Real-time Smart Campus Energy Monitoring with IoT Sensors",
            description="A distributed IoT architecture monitoring real-time power consumption of university laboratory equipment with predictive anomaly detection.",
            domain="IoT & Cloud Computing",
            start_date=today - timedelta(days=30),
            deadline=today + timedelta(days=25),
            student_id=student1.id,
            status="In Progress",
            progress=0.0,
            risk_level="MEDIUM"
        )
        db.session.add(p3)
        db.session.flush()

        a3 = MentorAssignment(project_id=p3.id, mentor_id=mentor1.id, student_id=student1.id)
        db.session.add(a3)

        m3_1 = Milestone(
            project_id=p3.id,
            title="Sensor Node Hardware Assembly & ESP32 Firmware",
            description="Wire CT current sensors with ESP32 microcontrollers and flash FreeRTOS telemetry firmware.",
            deadline=today - timedelta(days=15),
            priority="Medium",
            weight=1.5,
            completion_percentage=100.0,
            status="Completed",
            order_index=1
        )
        m3_2 = Milestone(
            project_id=p3.id,
            title="MQTT Ingestion Pipeline & InfluxDB Setup",
            description="Establish TLS-secured Mosquitto broker and stream telemetry into InfluxDB timeseries store.",
            deadline=today + timedelta(days=5),
            priority="High",
            weight=2.5,
            completion_percentage=55.0,
            status="In Progress",
            order_index=2
        )
        m3_3 = Milestone(
            project_id=p3.id,
            title="Predictive Anomaly Detection Dashboard",
            description="Train isolation forest model on power telemetry and display Grafana analytics.",
            deadline=today + timedelta(days=25),
            priority="Medium",
            weight=2.0,
            completion_percentage=0.0,
            status="Not Started",
            order_index=3
        )
        db.session.add_all([m3_1, m3_2, m3_3])

        # -------------------------------------------------------------
        # PROJECT 4: Clinical NLP (COMPLETED - 100%)
        # -------------------------------------------------------------
        p4 = Project(
            title="Clinical NLP for Automated EHR Medical Summarization",
            description="Fine-tuned BioBERT transformer pipeline to extract ICD-10 diagnostic codes and synthesize clinical discharge summaries from raw physician notes.",
            domain="Healthcare & NLP",
            start_date=today - timedelta(days=90),
            deadline=today - timedelta(days=5),
            student_id=student2.id,
            status="Completed",
            progress=100.0,
            risk_level="LOW"
        )
        db.session.add(p4)
        db.session.flush()

        a4 = MentorAssignment(project_id=p4.id, mentor_id=mentor1.id, student_id=student2.id)
        db.session.add(a4)

        m4_1 = Milestone(
            project_id=p4.id,
            title="MIMIC-III Dataset Preprocessing & De-identification",
            description="Scrub HIPAA protected health identifiers from 10k unstructured doctor notes.",
            deadline=today - timedelta(days=70),
            priority="High",
            weight=2.0,
            completion_percentage=100.0,
            status="Completed",
            order_index=1
        )
        m4_2 = Milestone(
            project_id=p4.id,
            title="BioBERT Model Fine-Tuning & Evaluation",
            description="Fine-tune PubMedBERT and achieve 92.4% F1-score on clinical entity recognition.",
            deadline=today - timedelta(days=30),
            priority="Urgent",
            weight=3.0,
            completion_percentage=100.0,
            status="Completed",
            order_index=2
        )
        m4_3 = Milestone(
            project_id=p4.id,
            title="Final Viva Defense & Thesis Archival",
            description="Successfully defended project before department committee and submitted archival code repository.",
            deadline=today - timedelta(days=5),
            priority="High",
            weight=2.0,
            completion_percentage=100.0,
            status="Completed",
            order_index=3
        )
        db.session.add_all([m4_1, m4_2, m4_3])

        # -------------------------------------------------------------
        # Mentor Feedback & Activity Logs & Notifications
        # -------------------------------------------------------------
        fb1 = Feedback(
            project_id=p1.id,
            milestone_id=m1_2.id,
            mentor_id=mentor1.id,
            student_id=student1.id,
            comment="Excellent model quantization! Frame rate on the Jetson Orin Nano meets our 30 FPS target. Proceed immediately with ROS2 node integration.",
            rating=5
        )
        fb2 = Feedback(
            project_id=p2.id,
            milestone_id=m2_2.id,
            mentor_id=mentor2.id,
            student_id=student1.id,
            comment="Alex, the Zero-Knowledge circuit is overdue. You only have 7 days left before submission. We must simplify the Circom circuit proof verification immediately.",
            rating=2
        )
        db.session.add_all([fb1, fb2])

        # Notifications
        n1 = Notification(
            user_id=student1.id,
            project_id=p2.id,
            title="High Risk Alert: Decentralized Academic Credential Verification",
            message="Your project deadline is in 7 days and milestone 'Zero-Knowledge Proof Circuit' is 5 days overdue. Please consult your mentor immediately.",
            type="risk",
            is_read=False
        )
        n2 = Notification(
            user_id=student1.id,
            project_id=p1.id,
            title="Mentor Feedback Received",
            message="Prof. Sarah Jenkins reviewed 'Dataset Collection & Edge AI Model Training' and gave 5 stars.",
            type="feedback",
            is_read=True
        )
        n3 = Notification(
            user_id=mentor2.id,
            project_id=p2.id,
            title="Student Project Alert: Decentralized Academic Credential Verification",
            message="Student project 'Decentralized Academic Credential Verification' has 2 overdue milestones and entered HIGH RISK.",
            type="risk",
            is_read=False
        )
        db.session.add_all([n1, n2, n3])

        db.session.commit()

        # Recalculate health for all projects
        for p in [p1, p2, p3, p4]:
            recalculate_project_health(p.id, create_notifications=False)

        print("Database successfully seeded with realistic academic tracker data!")

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Seed a disposable development database.')
    parser.add_argument(
        '--reset',
        action='store_true',
        help='Drop all tables before seeding (destroys existing data).'
    )
    arguments = parser.parse_args()
    seed_database(create_app(), reset=arguments.reset)
