import json
from datetime import date, datetime, timezone, timedelta
from backend.models import db, Project, Milestone, Notification

def evaluate_milestone_status(milestone, today=None):
    """Update milestone status based on completion percentage and deadline."""
    if today is None:
        today = date.today()
        
    deadline = milestone.deadline
    if isinstance(deadline, datetime):
        deadline = deadline.date()
        
    if milestone.completion_percentage >= 100.0:
        return 'Completed'
    elif milestone.completion_percentage > 0.0:
        if deadline < today:
            return 'Delayed'
        return 'In Progress'
    else:
        if deadline < today:
            return 'Delayed'
        return 'Not Started'


def calculate_project_progress(milestones):
    """
    Calculate weighted project progress.
    Formula: sum(weight * completion) / sum(weight)
    """
    if not milestones:
        return 0.0
        
    total_weight = sum(max(0.1, m.weight or 1.0) for m in milestones)
    if total_weight <= 0:
        total_weight = float(len(milestones))
        
    weighted_progress = sum(
        (max(0.1, m.weight or 1.0) * min(100.0, max(0.0, m.completion_percentage)))
        for m in milestones
    )
    
    return round(weighted_progress / total_weight, 2)


def evaluate_project_risk(project, milestones, today=None):
    """
    Comprehensive risk analysis engine.
    Calculates risk level ('LOW', 'MEDIUM', 'HIGH'), reasons, and recommended actions.
    """
    if today is None:
        today = date.today()

    start_date = project.start_date
    if isinstance(start_date, datetime):
        start_date = start_date.date()

    deadline = project.deadline
    if isinstance(deadline, datetime):
        deadline = deadline.date()

    progress = project.progress
    reasons = []
    recommendations = []

    # If project is 100% complete
    if progress >= 100.0:
        return {
            'risk_level': 'LOW',
            'reasons': ['Project has reached 100% completion.'],
            'recommendations': ['Conduct final review with mentor and prepare project presentation.'],
            'expected_progress': 100.0,
            'progress_lag': 0.0,
            'days_remaining': max(0, (deadline - today).days),
            'overdue_count': 0
        }

    # Timeline calculations
    total_duration = max(1, (deadline - start_date).days)
    elapsed_days = (today - start_date).days
    days_remaining = (deadline - today).days

    if elapsed_days <= 0:
        elapsed_ratio = 0.0
    else:
        elapsed_ratio = min(1.5, elapsed_days / total_duration)

    expected_progress = round(min(100.0, max(0.0, elapsed_ratio * 100.0)), 1)
    progress_lag = round(expected_progress - progress, 1)

    # Overdue milestone analysis
    overdue_milestones = []
    urgent_overdue = []

    for m in milestones:
        m_deadline = m.deadline
        if isinstance(m_deadline, datetime):
            m_deadline = m_deadline.date()

        if m.completion_percentage < 100.0 and m_deadline < today:
            overdue_days = (today - m_deadline).days
            overdue_milestones.append({
                'title': m.title,
                'priority': m.priority,
                'overdue_days': overdue_days,
                'completion': m.completion_percentage
            })
            if m.priority in ['High', 'Urgent']:
                urgent_overdue.append(m.title)

    risk_score = 0  # 0-3: LOW, 4-6: MEDIUM, 7+: HIGH

    # Factor 1: Overdue project deadline
    if days_remaining < 0:
        risk_score += 8
        reasons.append(f"Project deadline passed {abs(days_remaining)} days ago with {round(100 - progress, 1)}% work unfinished.")
        recommendations.append("Request an emergency extension or prioritize minimum viable submission deliverables immediately.")
    elif days_remaining <= 7 and progress < 70.0:
        risk_score += 5
        reasons.append(f"Only {days_remaining} days left before submission with {round(100 - progress, 1)}% remaining.")
        recommendations.append("Consult mentor to adjust non-critical scopes and fast-track submission.")
    elif days_remaining <= 14 and progress < 50.0:
        risk_score += 4
        reasons.append(f"Approaching deadline ({days_remaining} days remaining) with less than half project completed.")
        recommendations.append("Increase daily sprint allocation and defer auxiliary features.")

    # Factor 2: Progress velocity vs expected
    if progress_lag >= 30.0:
        risk_score += 5
        reasons.append(f"Actual progress ({progress}%) is severely lagging behind scheduled pace ({expected_progress}%).")
        recommendations.append("Re-evaluate milestone workload distribution and schedule a mentor check-in.")
    elif progress_lag >= 15.0:
        risk_score += 3
        reasons.append(f"Progress is moderately lagging behind schedule by {progress_lag}%.")
        recommendations.append("Focus on high-weight milestones currently in progress.")

    # Factor 3: Overdue milestones
    if urgent_overdue:
        risk_score += 4
        reasons.append(f"High-priority milestone(s) overdue: {', '.join(urgent_overdue[:2])}.")
        recommendations.append("Resolve blocker for urgent overdue milestones as immediate top priority.")

    if len(overdue_milestones) >= 2:
        risk_score += 3
        reasons.append(f"{len(overdue_milestones)} milestones have missed their individual target deadlines.")
        recommendations.append("Update milestone schedule and re-align milestone target dates.")
    elif len(overdue_milestones) == 1 and not urgent_overdue:
        risk_score += 2
        reasons.append(f"Milestone '{overdue_milestones[0]['title']}' is {overdue_milestones[0]['overdue_days']} day(s) overdue.")
        recommendations.append("Complete outstanding tasks for the overdue milestone.")

    # Determine final level
    if risk_score >= 6:
        risk_level = 'HIGH'
    elif risk_score >= 3:
        risk_level = 'MEDIUM'
    else:
        risk_level = 'LOW'

    if not reasons:
        reasons.append("Project progress is healthy and tracking well against target milestones.")
    if not recommendations:
        recommendations.append("Keep up current velocity and continue regular milestone updates.")

    return {
        'risk_level': risk_level,
        'reasons': reasons,
        'recommendations': recommendations,
        'expected_progress': expected_progress,
        'progress_lag': max(0.0, progress_lag),
        'days_remaining': days_remaining,
        'overdue_count': len(overdue_milestones)
    }


def recalculate_project_health(project_id, create_notifications=True):
    """
    Main entry point called on any milestone create/update/delete.
    Recalculates milestone statuses, project progress, project status, and risk level.
    """
    project = db.session.get(Project, project_id)
    if not project:
        return None

    today = date.today()
    milestones = Milestone.query.filter_by(project_id=project_id).order_by(Milestone.order_index).all()

    # 1. Update each milestone status
    for m in milestones:
        m.status = evaluate_milestone_status(m, today)

    # 2. Calculate overall progress
    new_progress = calculate_project_progress(milestones)
    project.progress = new_progress

    # 3. Update project status
    p_deadline = project.deadline
    if isinstance(p_deadline, datetime):
        p_deadline = p_deadline.date()

    if new_progress >= 100.0:
        project.status = 'Completed'
    elif new_progress > 0.0:
        if p_deadline < today:
            project.status = 'Delayed'
        else:
            project.status = 'In Progress'
    else:
        if p_deadline < today:
            project.status = 'Delayed'
        else:
            project.status = 'Not Started'

    # 4. Evaluate risk
    risk_data = evaluate_project_risk(project, milestones, today)
    old_risk = project.risk_level
    project.risk_level = risk_data['risk_level']
    project.risk_reasons = json.dumps({
        'reasons': risk_data['reasons'],
        'recommendations': risk_data['recommendations'],
        'expected_progress': risk_data['expected_progress'],
        'progress_lag': risk_data['progress_lag'],
        'days_remaining': risk_data['days_remaining'],
        'overdue_count': risk_data['overdue_count']
    })
    project.updated_at = datetime.now(timezone.utc)

    # 5. Notifications generation if high risk or milestone overdue
    if create_notifications:
        # If changed to HIGH risk, notify student
        if project.risk_level == 'HIGH' and old_risk != 'HIGH':
            notif = Notification(
                user_id=project.student_id,
                project_id=project.id,
                title=f"High Risk Alert: {project.title}",
                message=f"Project '{project.title}' is flagged as HIGH RISK. {risk_data['reasons'][0]}",
                type='risk'
            )
            db.session.add(notif)
            
            # Also notify mentor if assigned
            if project.mentor_assignment:
                mentor_notif = Notification(
                    user_id=project.mentor_assignment.mentor_id,
                    project_id=project.id,
                    title=f"Student Project Alert: {project.title}",
                    message=f"Student project '{project.title}' has entered HIGH RISK. Review required.",
                    type='risk'
                )
                db.session.add(mentor_notif)

    db.session.commit()
    return project
