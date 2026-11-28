import json
import math
from datetime import date, datetime
from flask import current_app

try:
    import truststore
    truststore.inject_into_ssl()
except Exception:
    pass

from google import genai
from google.genai import errors

from backend.models import db, Project, Milestone, Feedback


class GeminiConfigurationError(ValueError):
    pass


class GeminiResponseError(ValueError):
    pass


class GeminiProviderError(RuntimeError):
    pass


def get_gemini_client():
    """Initializes the Google Gen AI client or raises a configuration error."""
    api_key = (current_app.config.get('GEMINI_API_KEY') or '').strip()
    if not api_key or api_key == 'your_gemini_api_key_here':
        raise GeminiConfigurationError('GEMINI_API_KEY is not configured.')
    try:
        import certifi
        return genai.Client(api_key=api_key, http_options={'client_args': {'verify': certifi.where()}})
    except Exception:
        return genai.Client(api_key=api_key)


def _generate(prompt):
    configured_model = current_app.config.get('GEMINI_MODEL', 'gemini-3.5-flash')
    if not isinstance(configured_model, str) or not configured_model.strip():
        raise GeminiConfigurationError('GEMINI_MODEL is not configured.')

    # Model candidates with automatic fallback in case of capacity/503 spikes
    candidates = [configured_model.strip(), 'gemini-3.5-flash', 'gemini-3.5-flash-lite', 'gemini-3.1-flash-lite']
    seen = set()
    model_list = [m for m in candidates if not (m in seen or seen.add(m))]

    last_error = None
    with get_gemini_client() as client:
        for model_name in model_list:
            try:
                return client.models.generate_content(
                    model=model_name,
                    contents=prompt
                )
            except errors.APIError as error:
                last_error = error
                current_app.logger.warning(
                    'Gemini request with model %s failed (%s), attempting fallback...',
                    model_name,
                    error
                )
                continue

    raise GeminiProviderError('Gemini request failed across all candidate models.') from last_error


def _response_text(response):
    try:
        text = getattr(response, 'text', None)
    except ValueError as error:
        raise GeminiResponseError('Gemini returned no usable text.') from error
    if not isinstance(text, str) or not text.strip():
        raise GeminiResponseError('Gemini returned an empty response.')
    return text.strip()


def _parse_json_response(response, expected_type):
    raw_text = _response_text(response)
    if raw_text.startswith('```'):
        lines = raw_text.splitlines()
        if lines[0].startswith('```'):
            lines = lines[1:]
        if lines and lines[-1].startswith('```'):
            lines = lines[:-1]
        raw_text = '\n'.join(lines).strip()

    try:
        parsed = json.loads(raw_text)
    except json.JSONDecodeError as error:
        raise GeminiResponseError('Gemini returned invalid JSON.') from error
    if not isinstance(parsed, expected_type):
        raise GeminiResponseError('Gemini returned an unexpected response structure.')
    return parsed


def build_project_context(project_id):
    """Gathers real SQLite data for the given project into a structured summary."""
    project = db.session.get(Project, project_id)
    if not project:
        return None

    today = date.today()
    milestones = Milestone.query.filter_by(project_id=project_id).order_by(Milestone.order_index).all()
    feedbacks = Feedback.query.filter_by(project_id=project_id).order_by(Feedback.created_at.desc()).limit(5).all()

    ms_list = []
    for m in milestones:
        m_deadline = m.deadline.isoformat() if hasattr(m.deadline, 'isoformat') else str(m.deadline)
        deadline = m.deadline.date() if isinstance(m.deadline, datetime) else m.deadline
        days_to_deadline = (deadline - today).days
        ms_list.append({
            'title': m.title,
            'description': m.description or 'None',
            'deadline': m_deadline,
            'days_to_deadline': days_to_deadline,
            'overdue': m.completion_percentage < 100 and days_to_deadline < 0,
            'priority': m.priority,
            'weight': m.weight,
            'completion_percentage': m.completion_percentage,
            'status': m.status
        })

    fb_list = []
    for f in feedbacks:
        fb_list.append({
            'mentor': f.mentor.name if f.mentor else 'Mentor',
            'comment': f.comment,
            'rating': f.rating,
            'date': f.created_at.strftime('%Y-%m-%d') if f.created_at else ''
        })

    p_deadline = project.deadline.isoformat() if hasattr(project.deadline, 'isoformat') else str(project.deadline)
    p_start = project.start_date.isoformat() if hasattr(project.start_date, 'isoformat') else str(project.start_date)
    try:
        risk_details = json.loads(project.risk_reasons) if project.risk_reasons else {}
    except json.JSONDecodeError:
        risk_details = {}

    return {
        'title': project.title,
        'domain': project.domain or 'Computer Science / Engineering',
        'description': project.description or 'No description provided',
        'start_date': p_start,
        'deadline': p_deadline,
        'status': project.status,
        'progress': project.progress,
        'risk_level': project.risk_level,
        'risk_details': risk_details,
        'student_name': project.student.name if project.student else 'Student',
        'mentor_name': project.mentor_assignment.mentor.name if project.mentor_assignment and project.mentor_assignment.mentor else 'Unassigned',
        'milestones': ms_list,
        'feedbacks': fb_list,
        'analysis_date': today.isoformat()
    }


def analyze_progress_and_suggest_next(project_id):
    """
    Analyzes actual project progress, identifies delays, and suggests the next actionable task.
    """
    ctx = build_project_context(project_id)
    if not ctx:
        return {'error': 'Project not found'}, 404

    prompt = f"""
You are an expert Senior Academic Project Mentor and Engineering Advisor.
Analyze the following real student academic project data and provide guidance:

PROJECT DATA:
{json.dumps(ctx, indent=2)}

Please provide a detailed, structured academic assessment in valid JSON format with EXACTLY the following keys:
1. "overall_assessment": A concise summary (2-3 sentences) evaluating the current state, progress velocity, and momentum.
2. "identified_delays_and_bottlenecks": A list of specific milestones or risk factors causing delay, explaining why each is concerning.
3. "suggested_next_task": A specific, immediately actionable task for the student to execute today to unblock progress or advance the highest-priority milestone.
4. "planning_advice": 2-3 strategic tips for scheduling, scope adjustment, or preparation for mentor review.
5. "mentor_talking_points": 2 questions the student should discuss with their mentor at the next check-in.

Format your response strictly as valid JSON without extra markdown formatting outside the JSON block.
"""

    response = _generate(prompt)
    parsed = _parse_json_response(response, dict)
    required = (
        'overall_assessment',
        'identified_delays_and_bottlenecks',
        'suggested_next_task',
        'planning_advice',
        'mentor_talking_points'
    )
    if any(key not in parsed for key in required):
        raise GeminiResponseError('Gemini omitted required diagnosis fields.')
    if (
        not isinstance(parsed['overall_assessment'], str)
        or not isinstance(parsed['suggested_next_task'], str)
        or not isinstance(parsed['identified_delays_and_bottlenecks'], list)
        or not isinstance(parsed['planning_advice'], list)
        or not isinstance(parsed['mentor_talking_points'], list)
    ):
        raise GeminiResponseError('Gemini returned invalid diagnosis field types.')
    if any(
        not isinstance(item, str)
        for key in ('identified_delays_and_bottlenecks', 'planning_advice', 'mentor_talking_points')
        for item in parsed[key]
    ):
        raise GeminiResponseError('Gemini returned invalid diagnosis list items.')
    return parsed, 200


def recommend_project_milestones(title, description, domain, start_date, deadline):
    """
    Recommends 4 to 6 industry-standard academic milestones with weights and priorities.
    """
    prompt = f"""
You are an expert Academic Project Coordinator.
Recommend a structured breakdown of 4 to 6 realistic, sequential academic milestones for this student project:

Title: {title}
Domain: {domain}
Description: {description}
Start Date: {start_date}
Target Deadline: {deadline}

Generate a JSON array of milestones where each item has:
- "title": (string) Short clear milestone name
- "description": (string) 1-2 sentence description of deliverables
- "priority": (string) One of ["Low", "Medium", "High", "Urgent"]
- "weight": (float) Relative milestone weight, e.g. 1.0 to 3.0
- "suggested_day_offset": (int) Number of days from start date when this milestone should ideally be finished.

Return strictly a valid JSON array of objects without surrounding explanations.
"""
    response = _generate(prompt)
    milestones = _parse_json_response(response, list)
    if not 4 <= len(milestones) <= 6:
        raise GeminiResponseError('Gemini returned an invalid milestone count.')
    valid_priorities = {'Low', 'Medium', 'High', 'Urgent'}
    for milestone in milestones:
        if not isinstance(milestone, dict):
            raise GeminiResponseError('Gemini returned a malformed milestone.')
        if not isinstance(milestone.get('title'), str) or not milestone['title'].strip():
            raise GeminiResponseError('Gemini returned a milestone without a title.')
        if not isinstance(milestone.get('description'), str):
            raise GeminiResponseError('Gemini returned a milestone without a description.')
        if not isinstance(milestone.get('priority'), str) or milestone['priority'] not in valid_priorities:
            raise GeminiResponseError('Gemini returned an invalid milestone priority.')
        raw_weight = milestone.get('weight')
        day_offset = milestone.get('suggested_day_offset')
        if (
            isinstance(raw_weight, bool)
            or not isinstance(raw_weight, (int, float))
            or isinstance(day_offset, bool)
            or not isinstance(day_offset, int)
        ):
            raise GeminiResponseError('Gemini returned invalid milestone scheduling values.')
        weight = float(raw_weight)
        if not math.isfinite(weight) or not 0.1 <= weight <= 10 or day_offset < 0:
            raise GeminiResponseError('Gemini returned out-of-range milestone scheduling values.')
        milestone['weight'] = weight
        milestone['suggested_day_offset'] = day_offset
    return milestones, 200


def chat_with_mentor(project_id, user_message, chat_history=None):
    """
    Conversational project assistant grounded in project context from SQLite.
    """
    ctx = build_project_context(project_id) if project_id else None
    system_instruction = f"""
You are the AI Academic Project Mentor, assisting college students and faculty mentors.
You provide encouraging, technically sound, academically rigorous, and practical guidance.

CURRENT PROJECT CONTEXT (from SQLite Database):
{json.dumps(ctx, indent=2) if ctx else 'No specific project selected.'}

Guidelines:
- Reference specific milestones, progress percentages, and deadlines from the context when relevant.
- Keep responses clear, helpful, and formatted with clean markdown bullets and code snippets if asked.
- If a project is at HIGH risk or has overdue milestones, proactively remind the student.
"""

    chat_prompt = f"{system_instruction}\n\n"
    if chat_history and isinstance(chat_history, list):
        for msg in chat_history[-6:]:
            if not isinstance(msg, dict) or msg.get('role') not in ('user', 'ai'):
                continue
            text = msg.get('text')
            if isinstance(text, str) and text.strip():
                role = 'Student' if msg['role'] == 'user' else 'AI Mentor'
                chat_prompt += f'{role}: {text.strip()[:2000]}\n'

    chat_prompt += f"Student: {user_message}\nAI Mentor:"

    response = _generate(chat_prompt)
    return {'reply': _response_text(response)}, 200


def generate_weekly_report(project_id):
    """
    Generates an executive weekly academic project progress report in Markdown format.
    """
    ctx = build_project_context(project_id)
    if not ctx:
        return {'error': 'Project not found'}, 404

    prompt = f"""
Generate an official academic "Weekly Project Progress Report" formatted in clean GitHub Markdown based on the real project data below:

PROJECT DATA:
{json.dumps(ctx, indent=2)}

Include the following sections:
# Academic Project Weekly Progress Report
- **Project Title:**
- **Student Name:**
- **Faculty Mentor:**
- **Report Date:** {date.today().strftime('%B %d, %Y')}
- **Current Project Status & Risk Level:**

## 1. Executive Summary
Brief paragraph on overall progress velocity and status.

## 2. Key Accomplishments This Period
List completed or significantly progressed milestones.

## 3. Roadblocks, Delays & Risk Diagnosis
Explicitly cite any overdue or delayed milestones, lag percentage, and reasons.

## 4. Planned Milestones & Next Sprint Goals
Action items for the upcoming week with target dates.

## 5. Faculty Mentor Notes & Feedback Integration
Summary of mentor comments and how they are addressed.

---
Produce only the markdown report text.
"""

    response = _generate(prompt)
    return {'report_markdown': _response_text(response)}, 200
